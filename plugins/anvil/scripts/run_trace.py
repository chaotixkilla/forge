"""Build one run's trace from outside the sessions it ran.

benchmark's executed lanes use this through outcome_arms.py. A run's sessions
export the host CLI's OpenTelemetry events to a receiver this module starts on
the loopback interface; every session the run launches, and every session those
launch in turn, inherits the run's id as a resource attribute, so events from
background workers land in the same run. The headless session stream adds what
the events lack (compactions). The result is trace.jsonl, one normalised event
per line, and a summary of the run's efficiency.

Kept from each event: only the attributes listed in KEEP. The host stamps
account identity (email, account and organisation ids) on every event, and a
trace is written into run directories that may be committed, so everything
else is dropped as it arrives, before anything reaches disk.

Event kinds in trace.jsonl, each with t (ISO time), session and agent (the
subagent's id, or "main"):
  api        one model request: model, costUsd, context (input, cache read and
             cache creation tokens: what the model read), output, ms, source
  tool       one finished tool call: name, input (cut to INPUT_CHARS), ok, ms
  skill      a Skill tool call: name (the skill, as called)
  question   a call to the host's question tool; a question asked in a reply's
             text is not one (the runner counts those as follow-ups sent)
  subagent   a finished subagent: type (as the host lists the agent; a plugin's
             own carry its plugin and folder, e.g. <plugin>:critics:<name>),
             tokens, tools, ms, async; agent is the subagent itself
  hook       a hook run: event, name, blocking (how many blocked)
  compact    a context compaction (from the session stream)
  state      a watched file changed: path (relative to the workspace) and
             content (cut to STATE_CHARS; null when the file was deleted).
             A case names the files with `watch`; the runner polls them every
             WATCH_SECONDS while the run lasts, so two writes closer than that
             show as the last of them. Step boundaries come from here: the
             files a plugin keeps its own progress in, read from outside.
"""
import glob
import json
import os
import threading
import time
from datetime import datetime, timezone
from urllib.parse import quote, unquote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEEP = {"event.name", "event.timestamp", "session.id", "agent_id", "anvil.run_id", "model",
        "cost_usd", "input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens", "duration_ms",
        "query_source", "tool_name", "tool_input", "success", "agent_type", "total_tokens", "total_tool_uses",
        "is_async", "hook_event", "hook_name", "num_blocking"}
# A tool's input can hold a whole file written; the trace needs what was called,
# not the file, and graders that need the file read the workspace. 2,000
# characters hold a shell command, a skill's arguments or a subagent's brief
# whole; a trace grader's match sees only this much of an input.
INPUT_CHARS = 2000
# Sessions export every second, so a run's last events arrive within a second or
# two of its end (outcome_arms waits three intervals of quiet).
EXPORT_MS = "1000"
# A plugin's progress file (a marker, a brief) is a few kilobytes; the cut keeps a
# runaway file from filling the trace while holding such a file whole.
STATE_CHARS = 20000
# Twice a second resolves steps that take seconds or more; a faster poll would
# only add reads.
WATCH_SECONDS = 0.5
# Requests the host makes for itself (a session's title), not the agent's work:
# they cost, but are not context the agent read.
HOUSEKEEPING = ("generate_session_title",)


def _value(v):
    for k in ("stringValue", "intValue", "doubleValue", "boolValue"):
        if k in v:
            return v[k]
    return None


class Receiver:
    """An OTLP/HTTP JSON log receiver on 127.0.0.1, keeping each record's kept
    attributes in memory, keyed by run id."""

    def __init__(self):
        self.records, self.closed, self.lost, self.lock = {}, set(), {}, threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path.endswith("/v1/logs"):
                    outer._take(body)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *a):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def _take(self, body):
        try:
            doc = json.loads(body)
        except ValueError:
            return
        for rl in doc.get("resourceLogs", []):
            res = {a["key"]: _value(a["value"]) for a in rl.get("resource", {}).get("attributes", [])}
            run = res.get("anvil.run_id")
            if not run:
                continue
            run = unquote(run)
            for sl in rl.get("scopeLogs", []):
                for lr in sl.get("logRecords", []):
                    at = {a["key"]: _value(a["value"]) for a in lr.get("attributes", []) if a["key"] in KEEP}
                    with self.lock:
                        if run in self.closed:
                            self.lost[run] = self.lost.get(run, 0) + 1
                        else:
                            self.records.setdefault(run, []).append(at)

    def env(self, run_id):
        """Environment for a session of run_id; a session it starts inherits it."""
        return {"CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_LOGS_EXPORTER": "otlp", "OTEL_METRICS_EXPORTER": "none",
                "OTEL_EXPORTER_OTLP_PROTOCOL": "http/json",
                "OTEL_EXPORTER_OTLP_ENDPOINT": f"http://127.0.0.1:{self.server.server_address[1]}",
                "OTEL_LOGS_EXPORT_INTERVAL": EXPORT_MS, "OTEL_LOG_TOOL_DETAILS": "1",
                # The attribute list is comma- and equals-separated, so the id is encoded.
                "OTEL_RESOURCE_ATTRIBUTES": f"anvil.run_id={quote(run_id, safe='/-_.')}"}

    def count(self, run_id):
        with self.lock:
            return len(self.records.get(run_id, []))

    def take(self, run_id, close=True):
        """Hand over a run's records and close it: a later event for it is only counted.
        close=False hands them over and keeps collecting, for a run whose next session follows."""
        with self.lock:
            if close:
                self.closed.add(run_id)
            return self.records.pop(run_id, [])

    def late(self):
        """Events that arrived after their run was taken, counted per run."""
        with self.lock:
            return dict(self.lost)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Watcher:
    """Polls a workspace's watched files on a thread and records each change as a
    state event."""

    def __init__(self, ws, globs):
        self.ws, self.globs, self.events, self.seen = str(ws), list(globs), [], {}
        self.done = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _poll(self):
        now = {}
        for g in self.globs:
            for p in glob.glob(os.path.join(self.ws, g), recursive=True):
                if os.path.isfile(p):
                    try:
                        with open(p, errors="replace") as f:
                            now[os.path.relpath(p, self.ws)] = f.read(STATE_CHARS)
                    except OSError:
                        pass
        t = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        for path in sorted(set(now) | set(self.seen)):
            if now.get(path) != self.seen.get(path):
                self.events.append({"t": t, "session": None, "agent": "main", "kind": "state", "path": path,
                                    "content": now.get(path)})
        self.seen = now

    def _loop(self):
        while not self.done.is_set():
            self._poll()
            time.sleep(WATCH_SECONDS)

    def stop(self):
        """Stop polling, after one last read, and return the state events."""
        self.done.set()
        self.thread.join()
        self._poll()
        return self.events


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def build(records, stream_events):
    """The normalised trace of one run, ordered by time."""
    out = []
    for r in records:
        n, base = r.get("event.name"), {"t": r.get("event.timestamp"), "session": r.get("session.id"),
                                         "agent": r.get("agent_id") or "main"}
        if n == "api_request":
            out.append({**base, "kind": "api", "model": r.get("model"), "costUsd": _num(r.get("cost_usd")),
                        "context": int(_num(r.get("input_tokens")) + _num(r.get("cache_read_tokens"))
                                       + _num(r.get("cache_creation_tokens"))),
                        "output": int(_num(r.get("output_tokens"))), "ms": int(_num(r.get("duration_ms"))),
                        "source": r.get("query_source")})
        elif n == "tool_result":
            name, raw = r.get("tool_name"), r.get("tool_input") or ""
            out.append({**base, "kind": "tool", "name": name, "input": raw[:INPUT_CHARS],
                        "ok": str(r.get("success")).lower() == "true", "ms": int(_num(r.get("duration_ms")))})
            if name == "Skill":
                try:
                    skill = json.loads(raw).get("skill")
                except ValueError:
                    skill = None
                out.append({**base, "kind": "skill", "name": skill})
            elif name == "AskUserQuestion":
                out.append({**base, "kind": "question"})
        elif n == "subagent_completed":
            out.append({**base, "kind": "subagent", "type": r.get("agent_type"), "tokens": int(_num(r.get("total_tokens"))),
                        "tools": int(_num(r.get("total_tool_uses"))), "ms": int(_num(r.get("duration_ms"))),
                        "async": str(r.get("is_async")).lower() == "true"})
        elif n == "hook_execution_complete":
            out.append({**base, "kind": "hook", "event": r.get("hook_event"), "name": r.get("hook_name"),
                        "blocking": int(_num(r.get("num_blocking")))})
    for e in stream_events:
        if e.get("type") == "system" and e.get("subtype") == "compact_boundary":
            out.append({"t": e.get("timestamp"), "session": e.get("session_id"), "agent": "main", "kind": "compact"})
    return sorted(out, key=lambda e: e.get("t") or "")


def summary(trace):
    """The run's efficiency: cost, tokens, the largest context any one main-agent
    request read, sessions, subagents, skills, questions and tool calls."""
    api = [e for e in trace if e["kind"] == "api"]
    work = [e for e in api if e.get("source") not in HOUSEKEEPING]
    main = [e["context"] for e in work if e["agent"] == "main"]
    return {
        "costUsd": round(sum(e["costUsd"] for e in api), 4),
        "contextTokens": sum(e["context"] for e in work),
        "outputTokens": sum(e["output"] for e in work),
        "peakContext": max(main) if main else 0,
        "requests": len(work),
        "sessions": len({e["session"] for e in trace if e.get("session")}),
        "subagents": sum(1 for e in trace if e["kind"] == "subagent"),
        "skills": [e["name"] for e in trace if e["kind"] == "skill"],
        "questions": sum(1 for e in trace if e["kind"] == "question"),
        "toolCalls": sum(1 for e in trace if e["kind"] == "tool"),
        "compactions": sum(1 for e in trace if e["kind"] == "compact"),
        "states": sum(1 for e in trace if e["kind"] == "state"),
    }
