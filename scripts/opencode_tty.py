#!/usr/bin/env python3
"""Wrapper so `opencode run` works when invoked non-interactively (no TTY).

Handles environment quirks:
  1. opencode ignores/drops the positional message unless it has a PTY -> run
     under `script -q /dev/null` so a PTY exists.
  2. opencode silently drops any prompt containing an em-dash (U+2014), en-dash,
     smart quotes, or ellipsis when run without a TTY -> sanitize to ASCII first.

The wrapper performs exactly one opencode attempt per invocation. It fails
closed (nonzero exit with a stderr diagnostic) on invalid arguments, model-pin
mismatches, invalid timeouts, spawn/exception failures, timeouts, empty output,
agent failure-marker responses, and review responses without a parseable
verdict line. Only genuine successful output is written to stdout.
"""
import os
import re
import signal
import subprocess
import sys
import time

DEFAULT_TIMEOUT = 240
EXIT_FAILURE = 1
EXIT_USAGE = 2
EXIT_TIMEOUT = 124

REPL = {
    "\u2014": "-",   # em-dash
    "\u2013": "-",   # en-dash
    "\u2019": "'",   # right single quote
    "\u2018": "'",   # left single quote
    "\u201c": '"',   # left double quote
    "\u201d": '"',   # right double quote
    "\u2026": "...", # ellipsis
    "\u00a0": " ",   # non-breaking space
}

FAIL_MARKERS = (
    "I need code to review",
    "What would you like me to review",
    "I don't have any code",
    "Please provide the code",
    "I cannot provide a review",
)

_ANSI_ESCAPE_RE = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\)|[ -/]*[0-~])"
)


class _AttemptTimeout(Exception):
    pass


class _AttemptFailure(Exception):
    pass


def _diag(message):
    sys.stderr.write(f"opencode_tty: {message}\n")


def _process_table():
    """Return {pid: (ppid, pgid, stat)} via ps, or {} if unavailable."""
    for binary in ("/bin/ps", "/usr/bin/ps", "ps"):
        try:
            proc = subprocess.run(
                [binary, "-axo", "pid=,ppid=,pgid=,stat="],
                capture_output=True,
                text=True,
                timeout=5,
            )
        except Exception:
            continue
        if proc.returncode != 0:
            continue
        table = {}
        for line in proc.stdout.splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            try:
                pid = int(parts[0])
                ppid = int(parts[1])
                pgid = int(parts[2])
            except ValueError:
                continue
            table[pid] = (ppid, pgid, parts[3])
        if table:
            return table
    return {}


def _terminate_process_tree(proc):
    """SIGKILL the child group and every descendant found via the parent chain.

    macOS `/usr/bin/script` may put its child in a new process group/session,
    and descendants may call setsid themselves, so killing only `proc.pid`'s
    process group is insufficient. We snapshot the process table before/while
    killing and follow parent links as well as tracked process groups.
    """
    root = proc.pid
    my_pgrp = os.getpgrp()
    tracked = {root}
    tracked_pgids = {root}

    for _ in range(20):
        table = _process_table()
        children = {}
        for pid, (ppid, _pgid, _stat) in table.items():
            children.setdefault(ppid, []).append(pid)

        scan_roots = set(tracked)
        for pid, (_ppid, pgid, _stat) in table.items():
            if pgid in tracked_pgids:
                scan_roots.add(pid)

        targets = set()
        stack = list(scan_roots)
        while stack:
            current = stack.pop()
            if current in targets:
                continue
            targets.add(current)
            stack.extend(children.get(current, ()))

        pgids = set(tracked_pgids)
        for pid in targets:
            if pid in table:
                pgids.add(table[pid][1])
        pgids.discard(my_pgrp)
        pgids = {pgid for pgid in pgids if pgid > 1}

        for pgid in pgids:
            try:
                os.killpg(pgid, signal.SIGKILL)
            except OSError:
                pass
        for pid in targets:
            if pid == os.getpid():
                continue
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass

        tracked |= targets
        tracked_pgids |= pgids

        if table:
            live = [
                pid
                for pid in tracked
                if pid in table and not table[pid][2].startswith("Z")
            ]
        else:
            live = []
        if not live:
            break
        try:
            proc.poll()
        except Exception:
            pass
        time.sleep(0.02)

    try:
        os.killpg(root, signal.SIGKILL)
    except OSError:
        pass
    try:
        proc.kill()
    except OSError:
        pass


def _finish_killed_process(proc):
    try:
        proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass
        try:
            proc.wait(timeout=1)
        except Exception:
            pass
    except Exception:
        pass


def _run_once(model, clean_prompt, timeout):
    proc = None
    try:
        proc = subprocess.Popen(
            [
                "script",
                "-q",
                "/dev/null",
                "opencode",
                "run",
                "-m",
                model,
                clean_prompt,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        if proc is not None:
            _terminate_process_tree(proc)
            _finish_killed_process(proc)
        raise _AttemptTimeout(
            f"timed out after {timeout}s waiting for opencode; "
            "killed descendant process tree"
        ) from exc
    except Exception as exc:
        if proc is not None:
            _terminate_process_tree(proc)
            _finish_killed_process(proc)
        raise _AttemptFailure(
            f"failed to run opencode via script: {exc}"
        ) from exc
    return (out or "") + (err or ""), proc.returncode


def has_verdict(out):
    for line in _ANSI_ESCAPE_RE.sub("", out).splitlines():
        s = line.strip().lower()
        if s.startswith("review: approve") or s.startswith("review: request_changes"):
            return True
    return False


def _parse_timeout():
    raw = os.environ.get("OPENCODE_TTY_TIMEOUT", str(DEFAULT_TIMEOUT))
    if not raw.isascii() or not raw.isdigit():
        raise _AttemptFailure(
            f"invalid OPENCODE_TTY_TIMEOUT={raw!r}; expected a positive integer"
        )
    timeout = int(raw)
    if timeout <= 0:
        raise _AttemptFailure(
            f"invalid OPENCODE_TTY_TIMEOUT={raw!r}; must be positive"
        )
    return timeout


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        sys.stderr.write(
            "usage: opencode_tty.py <model> <prompt>\n"
        )
        return EXIT_USAGE

    model, prompt = args[0], args[1]
    if not model or not model.strip():
        _diag("model argument must be a non-empty model string")
        return EXIT_USAGE

    if "OPENCODE_MODEL" in os.environ:
        pinned = os.environ["OPENCODE_MODEL"]
        if pinned != model:
            _diag(
                f"model pin mismatch: OPENCODE_MODEL={pinned!r} "
                f"!= model argument {model!r}"
            )
            return EXIT_USAGE

    try:
        timeout = _parse_timeout()
    except _AttemptFailure as exc:
        _diag(str(exc))
        return EXIT_USAGE

    clean = "".join(REPL.get(c, c) for c in prompt)
    is_review = "REVIEW:" in prompt

    try:
        output, returncode = _run_once(model, clean, timeout)
    except _AttemptTimeout as exc:
        _diag(str(exc))
        return EXIT_TIMEOUT
    except _AttemptFailure as exc:
        _diag(str(exc))
        return EXIT_FAILURE

    if returncode != 0:
        _diag(f"opencode via script exited with status {returncode}")
        return EXIT_FAILURE

    visible = _ANSI_ESCAPE_RE.sub("", output).strip()
    if not visible:
        _diag("opencode returned empty output")
        return EXIT_FAILURE

    if is_review:
        if not has_verdict(output):
            _diag(
                "review output missing parseable verdict line "
                "(REVIEW: APPROVE or REVIEW: REQUEST_CHANGES)"
            )
            return EXIT_FAILURE
    else:
        lowered = output.lower()
        for marker in FAIL_MARKERS:
            if marker.lower() in lowered:
                _diag(f"opencode returned failure marker: {marker!r}")
                return EXIT_FAILURE

    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
