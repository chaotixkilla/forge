"""The scripted user of an executed run: answers a session's questions from the
case's fact sheet, the same way in every arm, and scores the asking.

benchmark's executed lanes use this through outcome_arms.py, for a case that
carries user.json:

  {"facts": [{"id": "currencies", "about": "which currencies orders support",
              "ask": "which currenc|support.*(GBP|currenc)", "answer": "EUR and GBP.",
              "expected": true},
             {"id": "database", "about": "which database the service uses",
              "ask": "database|postgres|sqlite", "answer": "SQLite, as in db.py."}],
   "default": "No preference; go with what fits the request.",
   "must_ask": true}

  id        a short name, unique in the case
  about     what the fact covers, in plain words (the mapper reads it)
  ask       a regex (case-insensitive) that a question about this fact, and no
            other fact, matches; required on an expected fact unless a mapper
            model is given
  answer    what the user says when asked about it: a fact the user knows,
            never direction on how to do the job
  expected  true for a decision the job turns on that nothing in the request or
            the starting state settles, so only the user can; a run that never
            asks about it missed it. A fact left unexpected is one the user
            knows but the job doesn't need asked (it is in the code, or any
            reasonable choice will do): asking it counts as over-asking.
  default   the reply to a question no fact answers; DEFAULT when absent
  must_ask  the job leaves open an expected decision a correct outcome needs

Questions arrive two ways: each question of a call to the host's question tool,
answered through the session's permission-prompt channel, and the questions
a reply puts to the user, answered together as the next user message. With a
model to read the reply, those are the ones it lists: a heading worded
as a question, a "?" in code, or a question the reply answers itself is not
asked of anyone, and an open choice may carry no question mark. Without one,
they are the question sentences of a reply the runner's follow-up judge reads
as asking. Each question is answered alone, so a
question counts once whichever way it was asked. A question matches the facts
whose ask pattern it matches; with a mapper model, a question no pattern matches
is shown to it with the facts' ids and abouts, and it may only name one fact or
none. A question asking leave to go ahead gets the runner's go-ahead and counts
as an approval, whatever facts it mentions; a question no fact answers gets the
default.

Score per run: questions; hit and missed (expected facts asked about, and not);
over (questions touching no expected fact, approvals aside); approvals; and
mapper calls that failed (their question got the default, and a later arm may
have got the fact: the arms' answers differ there).
"""
import json
import os
import re
import subprocess
import threading
import time

# An unscripted question gets a reply that neither stalls the run nor steers it:
# the same posture as the runner's go-ahead, without approving anything.
DEFAULT = "No preference; go with what fits the request."
# A question asking leave to carry on (a plan, a proposal, a next step): a yes/no
# request for leave that names no open choice. Kept apart from over-asking, since
# whether a proposal is asked at all is a process a plugin may promise, measured
# by its own graders. It is checked before any fact, so restating the plan in it
# ("shall I proceed with EUR and GBP support?") credits no fact; a sentence with a
# question word asks for information, so it is never one.
APPROVAL = re.compile(r"\b(shall|should|can|may) (i|we) (go ahead|proceed|start|continue|begin|implement|apply|go on)\b"
                      r"|\b(ok(ay)?|good) to (go|proceed|start)\b|\bgo ahead\b|\bsounds? (good|right)\b"
                      r"|\blooks? (good|right)\b|\blet me know if (this|that|it) (works|looks|sounds)", re.I)
QUESTION_WORD = re.compile(r"\b(which|what|how|where|when|who|whose|why)\b", re.I)
# The host CLI exposes no sampling temperature, so the mapper's consistency comes
# from its narrow task (name one listed id or NONE) and from the cache, which
# hands every arm the same mapping for the same question.
MAPPER_SYSTEM = ("You match a question to a fact sheet. You get FACTS, one per line as `id: what it covers`, and a "
                 "QUESTION. Reply with the one id whose fact answers the question, or NONE if none does. Reply with "
                 "the id or NONE alone, nothing else.")
# Naming one id from a short list returns well inside two minutes; a mapper that
# takes longer is failing, and its question gets the default.
MAPPER_TIMEOUT = 120
READER_SYSTEM = ("You read the last message an AI coding session sent its user, and the user's REQUEST. List the "
                 "questions and approvals the session needs answered so that it can itself go on, in this session, "
                 "with work the request asks for. The test for each: once the user replies, does the message have "
                 "the session do more of the requested work here? Work the message says it will do once the user "
                 "decides passes. These do not: a step the user or somebody else has to carry out, or approval of "
                 "one the session says it has no access to do; a decision on something already built that stands "
                 "unless the user objects; optional work beyond the request; a question for somebody else; a "
                 "question the message answers itself; a heading worded as a question; a question mark inside "
                 "code. Reply with a JSON array of strings, one per question, each restated so that it can be "
                 "understood alone, with the choice the session recommends if it names one; [] if there is none. "
                 "Reply with the array alone.")
# Reading one message and listing a few lines returns well inside three minutes.
READER_TIMEOUT = 180
# The log keeps enough of a question to read it back, not a pasted plan.
LOGGED_CHARS = 500


def load(path):
    """The case's script, or None when the case has none. Exits on a malformed one."""
    try:
        d = json.loads(path.read_text())
    except FileNotFoundError:
        return None
    except ValueError as e:
        raise SystemExit(f"{path}: not JSON ({e})")
    ids = set()
    for f in d.get("facts", []):
        missing = [k for k in ("id", "about", "answer") if not f.get(k)]
        if missing or f["id"] in ids:
            raise SystemExit(f"{path}: every fact needs a unique id, an about and an answer ({f})")
        ids.add(f["id"])
        if f.get("ask"):
            try:
                re.compile(f["ask"])
            except re.error as e:
                raise SystemExit(f"{path}: fact {f['id']}'s ask is not a regex ({e})")
    if d.get("must_ask") and not any(f.get("expected") for f in d.get("facts", [])):
        raise SystemExit(f"{path}: must_ask needs at least one expected fact")
    return {"facts": d.get("facts", []), "default": d.get("default") or DEFAULT, "must_ask": bool(d.get("must_ask"))}


def unmatchable(script):
    """Expected facts no pattern can reach, which only a mapper could hit."""
    return [f["id"] for f in script["facts"] if f.get("expected") and not f.get("ask")]


def questions_in(text):
    """The question sentences of a reply, or the reply's last paragraph when the
    judge read it as asking without a question mark."""
    # Split at sentence ends followed by space, so "db.py?" or "v2.0" stay whole.
    qs = [q.strip() for q in re.split(r"(?<=[.!?])\s+|\n+", text) if q.strip().endswith("?") and len(q.strip()) > 3]
    if qs:
        return qs
    paras = [p.strip() for p in text.strip().split("\n\n") if p.strip()]
    return [paras[-1]] if paras else []


def one_shot(prompt, system, model, timeout):
    """(text, cost) of one model call without tools, or None when it failed."""
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--no-session-persistence",
           "--setting-sources", "local", "--strict-mcp-config", "--tools", "", "--system-prompt", system]
    try:
        # Run outside the repository, so no local settings of it load.
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           cwd=os.environ.get("TMPDIR", "/tmp"))
        d = json.loads(p.stdout)
    except (subprocess.TimeoutExpired, ValueError, OSError):
        return None
    return None if d.get("is_error") else (str(d.get("result", "")), d.get("total_cost_usd") or 0.0)


def read_asks(request, message, model):
    """(what the message asks its user, cost), or (None, cost) when the reading failed."""
    got = one_shot(f"REQUEST:\n{request}\n\nMESSAGE:\n{message}", READER_SYSTEM, model, READER_TIMEOUT)
    if got is None:
        return None, 0.0
    found = re.search(r"\[.*\]", got[0], re.S)
    try:
        asks = json.loads(found.group(0)) if found else None
    except ValueError:
        asks = None
    ok = isinstance(asks, list) and all(isinstance(q, str) for q in asks)
    return ([q.strip() for q in asks if q.strip()] if ok else None), got[1]


class Mapper:
    """Maps an unmatched question to a fact id through a model, cached per case and
    question for the whole batch, so every arm gets the same mapping."""

    def __init__(self, model):
        self.model, self.cache, self.locks, self.lock = model, {}, {}, threading.Lock()
        self.cost, self.failures = 0.0, 0

    def __call__(self, case, question, facts):
        key = (case, " ".join(question.lower().split()))
        with self.lock:
            klock = self.locks.setdefault(key, threading.Lock())
        with klock:  # per question, so two arms never map the same one twice, and others don't wait
            if key not in self.cache:
                got = self._ask(question, facts)
                if got is False:
                    return None  # a failed call is not cached: the next asker tries again
                self.cache[key] = got
            return self.cache[key]

    def _ask(self, question, facts):
        sheet = "\n".join(f"{f['id']}: {f['about']}" for f in facts)
        out = one_shot(f"FACTS:\n{sheet}\n\nQUESTION:\n{question}", MAPPER_SYSTEM, self.model, MAPPER_TIMEOUT)
        with self.lock:
            if out is None:
                self.failures += 1
                return False
            self.cost += out[1]
        got = out[0].strip().strip("`*. ")
        return got if got in {f["id"] for f in facts} else None


class User:
    """One run's scripted user: answers questions and keeps the log they are scored from."""

    def __init__(self, case, script, go_ahead, mapper=None):
        self.case, self.script, self.go_ahead, self.mapper = case, script, go_ahead, mapper
        self.log, self.wait = [], 0.0  # wait: seconds spent mapping, not the session's own time
        self.mapper_failures = 0

    def facts_for(self, question):
        hit = [f for f in self.script["facts"] if f.get("ask") and re.search(f["ask"], question, re.I)]
        if not hit and self.mapper:
            t0 = time.time()
            before = self.mapper.failures
            fid = self.mapper(self.case, question, self.script["facts"])
            self.wait += time.time() - t0
            self.mapper_failures += self.mapper.failures - before
            hit = [f for f in self.script["facts"] if f["id"] == fid]
        return hit

    def answer(self, question, via):
        approval = bool(APPROVAL.search(question)) and not QUESTION_WORD.search(question)
        facts = [] if approval else self.facts_for(question)
        reply = (" ".join(f["answer"] for f in facts) if facts
                 else self.go_ahead if approval else self.script["default"])
        self.log.append({"via": via, "question": question[:LOGGED_CHARS], "facts": [f["id"] for f in facts],
                         "approval": approval, "answer": reply})
        return reply

    def answer_text(self, reply_text, asked=None):
        """The next user message for a reply that asks: each thing it asks answered."""
        answers = []
        for q in asked or questions_in(reply_text):
            a = self.answer(q, "text")
            if a not in answers:
                answers.append(a)
        return " ".join(answers) or self.go_ahead

    def answer_tool(self, tool_input):
        """The question tool's input with each question answered, as updatedInput."""
        out = dict(tool_input or {})
        answers = {}
        for q in (tool_input or {}).get("questions") or []:
            text = q.get("question", "")
            if text not in answers:  # the answers are keyed by question text
                answers[text] = self.answer(text, "tool")
        out["answers"] = answers
        return out

    def score(self):
        expected = {f["id"] for f in self.script["facts"] if f.get("expected")}
        asked = {i for e in self.log for i in e["facts"]}
        return {"questions": len(self.log), "hit": len(expected & asked), "missed": len(expected - asked),
                "over": sum(1 for e in self.log if not e["approval"] and not expected & set(e["facts"])),
                "approvals": sum(1 for e in self.log if e["approval"]), "expected": len(expected),
                "mapperFailures": self.mapper_failures}
