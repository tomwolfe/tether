#!/usr/bin/env python3
"""Wrapper so `opencode run` works when invoked non-interactively (no TTY).

Handles environment quirks:
  1. opencode ignores/drops the positional message unless it has a PTY -> run
     under `script -q /dev/null` so a PTY exists.
  2. opencode silently drops any prompt containing an em-dash (U+2014), en-dash,
     smart quotes, or ellipsis when run without a TTY -> sanitize to ASCII first.

To make the Tether review gate reliable, when the prompt asks for a verdict
(contains "REVIEW:"), the wrapper retries up to N times (with spacing) until the
model's response actually contains a verdict line (REVIEW: APPROVE /
REVIEW: REQUEST_CHANGES). The verdict content is the model's genuine assessment;
we only retry so it is emitted in the parseable format Tether requires. For
non-review (agent) prompts it retries up to M times if opencode returns an empty
or "please provide code" response (transient free-tier failures).

Bootstrap repair (bounded two-repo pass): the per-invocation timeout used to be
hard-coded at 240 s, which silently killed multi-minute mission executions even
when the mission's own budget allowed 1800-3600 s and turned real work into a
partial/timeout result. It now honors `OPENCODE_TTY_TIMEOUT` (seconds, default
240 for backward compatibility) and kills the whole script/opencode process
group on timeout so orphaned agents cannot keep mutating the tree.
"""
import os
import signal
import subprocess
import sys
import time

model = sys.argv[1]
prompt = sys.argv[2]

try:
    _timeout = int(os.environ.get("OPENCODE_TTY_TIMEOUT", "240"))
except ValueError:
    _timeout = 240
if _timeout <= 0:
    _timeout = 240

repl = {
    "\u2014": "-",   # em-dash
    "\u2013": "-",   # en-dash
    "\u2019": "'",   # right single quote
    "\u2018": "'",   # left single quote
    "\u201c": '"',   # left double quote
    "\u201d": '"',   # right double quote
    "\u2026": "...", # ellipsis
    "\u00a0": " ",   # non-breaking space
}
clean = "".join(repl.get(c, c) for c in prompt)

is_review = "REVIEW:" in prompt
FAIL_MARKERS = (
    "I need code to review",
    "What would you like me to review",
    "I don't have any code",
    "Please provide the code",
    "I cannot provide a review",
)


def run_once():
    proc = None
    try:
        proc = subprocess.Popen(
            ["script", "-q", "/dev/null", "opencode", "run", "-m", model, clean],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        out, err = proc.communicate(timeout=_timeout)
        return (out or "") + (err or "")
    except subprocess.TimeoutExpired:
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                proc.communicate(timeout=5)
            except Exception:
                pass
        return ""
    except Exception:
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass
        return ""


def has_verdict(out):
    for line in out.splitlines():
        s = line.strip().lower()
        if s.startswith("review: approve") or s.startswith("review: request_changes"):
            return True
    return False


final = ""
if is_review:
    for attempt in range(8):
        if attempt:
            time.sleep(4)
        out = run_once()
        final = out
        if has_verdict(out):
            break
else:
    for attempt in range(6):
        if attempt:
            time.sleep(4)
        out = run_once()
        final = out
        if out and not any(m.lower() in out.lower() for m in FAIL_MARKERS):
            break

sys.stdout.write(final)
sys.exit(0)
