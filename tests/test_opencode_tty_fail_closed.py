"""Deterministic offline tests for scripts/opencode_tty.py fail-closed behavior.

All tests use temporary PATH stubs for `script`/`opencode`; no real model is
ever invoked.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

TETHER_ROOT = Path(__file__).resolve().parents[1]
WRAPPER = TETHER_ROOT / "scripts" / "opencode_tty.py"
MODEL = "opencode-go/test-model"
REVIEW_PROMPT = (
    "You are acting as an adversarial code reviewer.\n"
    "REVIEW: assess the change\n"
)

GENERIC_STUB = """import json, os, sys

log = os.environ.get("FAKE_SCRIPT_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(sys.argv[1:]) + "\\n")
sys.stdout.write(os.environ.get("FAKE_SCRIPT_OUTPUT", ""))
sys.stderr.write(os.environ.get("FAKE_SCRIPT_STDERR", ""))
raise SystemExit(int(os.environ.get("FAKE_SCRIPT_EXIT", "0")))
"""


def _install_stub(tmp_path: Path, body: str = GENERIC_STUB) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    stub = bin_dir / "script"
    stub.write_text(f"#!{sys.executable}\n" + body, encoding="utf-8")
    stub.chmod(0o755)
    return bin_dir


def _base_env(bin_dir: Path, **overrides: object) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '/usr/bin:/bin')}"
    env.pop("OPENCODE_MODEL", None)
    env.pop("OPENCODE_TTY_TIMEOUT", None)
    for key, value in overrides.items():
        env[key] = str(value)
    return env


def _run_wrapper(
    env: dict[str, str], *args: str, timeout: float = 15
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(WRAPPER), *args],
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )


def _pid_live(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    proc = subprocess.run(
        ["ps", "-o", "stat=", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False
    fields = proc.stdout.strip().split()
    return bool(fields) and not fields[0].startswith("Z")


def test_successful_agent_output_preserves_pty_invocation_and_sanitization(
    tmp_path,
):
    bin_dir = _install_stub(tmp_path)
    log = tmp_path / "argv.jsonl"
    env = _base_env(
        bin_dir,
        FAKE_SCRIPT_OUTPUT="done\n",
        FAKE_SCRIPT_LOG=str(log),
        OPENCODE_MODEL=MODEL,
    )
    prompt = "em\u2014dash \u2019quote\u2019 \u201cquoted\u201d \u2026"
    proc = _run_wrapper(env, MODEL, prompt)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "done\n"
    assert proc.stderr == ""

    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    argv = json.loads(lines[0])
    assert argv[:5] == ["-q", "/dev/null", "opencode", "run", "-m"]
    assert argv[5] == MODEL
    assert argv[6] == "em-dash 'quote' \"quoted\" ..."


def test_agent_prompt_containing_literal_review_verdict_is_not_review(tmp_path):
    bin_dir = _install_stub(tmp_path)
    log = tmp_path / "argv.jsonl"
    prompt = "Update the fixture to include literal REVIEW: APPROVE text.\n"
    env = _base_env(
        bin_dir,
        FAKE_SCRIPT_OUTPUT="agent completed normally\n",
        FAKE_SCRIPT_LOG=str(log),
    )
    proc = _run_wrapper(env, MODEL, prompt)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "agent completed normally\n"
    assert proc.stderr == ""
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])[6] == prompt


def test_agent_prompt_quoting_reviewer_marker_in_text_is_not_review(tmp_path):
    bin_dir = _install_stub(tmp_path)
    log = tmp_path / "argv.jsonl"
    prompt = (
        'The mission mentions the phrase "You are acting as an adversarial '
        'code reviewer" as quoted documentation.\n'
    )
    env = _base_env(
        bin_dir,
        FAKE_SCRIPT_OUTPUT="agent completed normally\n",
        FAKE_SCRIPT_LOG=str(log),
    )
    proc = _run_wrapper(env, MODEL, prompt)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "agent completed normally\n"
    assert proc.stderr == ""
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])[6] == prompt


@pytest.mark.parametrize("output", ["", "   \n\t\n"])
def test_empty_or_whitespace_output_fails_closed(tmp_path, output):
    bin_dir = _install_stub(tmp_path)
    env = _base_env(bin_dir, FAKE_SCRIPT_OUTPUT=output)
    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "empty" in proc.stderr.lower()


@pytest.mark.parametrize(
    "phrase",
    [
        "I need code to review",
        "What would you like me to review",
        "I don't have any code",
        "Please provide the code",
        "I cannot provide a review",
    ],
)
def test_agent_output_quoting_marker_phrases_succeeds(tmp_path, phrase):
    bin_dir = _install_stub(tmp_path)
    output = (
        "Here is the quoted test code:\n"
        f'EXPECTED = "{phrase}"\n'
        "done\n"
    )
    env = _base_env(bin_dir, FAKE_SCRIPT_OUTPUT=output)
    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == output
    assert proc.stderr == ""


def test_model_pin_mismatch_fails_before_spawning(tmp_path):
    bin_dir = _install_stub(tmp_path)
    log = tmp_path / "argv.jsonl"
    env = _base_env(
        bin_dir,
        OPENCODE_MODEL="opencode-go/other-model",
        FAKE_SCRIPT_LOG=str(log),
    )
    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "model pin" in proc.stderr.lower()
    assert not log.exists(), "wrapper spawned script despite model pin mismatch"


def test_invalid_timeout_values_fail_closed_before_spawning(tmp_path):
    bin_dir = _install_stub(tmp_path)
    for value in ("0", "-5", "abc", "1.5", ""):
        log = tmp_path / f"argv-{value or 'empty'}.jsonl"
        env = _base_env(
            bin_dir,
            OPENCODE_TTY_TIMEOUT=value,
            FAKE_SCRIPT_LOG=str(log),
        )
        proc = _run_wrapper(env, MODEL, "do the work")

        assert proc.returncode != 0, value
        assert proc.stdout == "", value
        assert "timeout" in proc.stderr.lower(), value
        assert not log.exists(), value


def test_missing_arguments_and_empty_model_exit_nonzero(tmp_path):
    bin_dir = _install_stub(tmp_path)
    log = tmp_path / "argv.jsonl"
    env = _base_env(bin_dir, FAKE_SCRIPT_LOG=str(log))

    for args in ((), (MODEL,), ("", "prompt")):
        proc = _run_wrapper(env, *args)
        assert proc.returncode != 0, args
        assert proc.stdout == "", args
        assert proc.stderr.strip(), args
    assert not log.exists()


def test_spawn_failure_exits_nonzero_with_diagnostic(tmp_path):
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    env = os.environ.copy()
    env["PATH"] = str(empty_bin)
    env.pop("OPENCODE_MODEL", None)
    env.pop("OPENCODE_TTY_TIMEOUT", None)

    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "failed to run" in proc.stderr.lower()


def test_decode_exception_exits_nonzero_with_diagnostic(tmp_path):
    exception_stub = """import sys

sys.stdout.buffer.write(b"\\xff\\xfe\\x00")
sys.stdout.buffer.flush()
raise SystemExit(0)
"""
    bin_dir = _install_stub(tmp_path, exception_stub)
    env = _base_env(bin_dir)
    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "failed to run" in proc.stderr.lower()


def test_wrapper_timeout_kills_full_descendant_tree(tmp_path):
    timeout_stub = """import os, subprocess, sys, time

child = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"]
)
session_code = (
    "import os, subprocess, sys, time\\n"
    "nested = subprocess.Popen("
    "[sys.executable, '-c', 'import time; time.sleep(60)'])\\n"
    "with open(sys.argv[1], 'w', encoding='utf-8') as fh:\\n"
    "    fh.write(str(os.getpid()) + '\\\\n' + str(nested.pid) + '\\\\n')\\n"
    "time.sleep(60)\\n"
)
session_file = os.environ["FAKE_SESSION_PID_FILE"]
session = subprocess.Popen(
    [sys.executable, "-c", session_code, session_file],
    start_new_session=True,
)
with open(os.environ["FAKE_PID_FILE"], "w", encoding="utf-8") as fh:
    fh.write(
        str(os.getpid()) + "\\n" + str(child.pid) + "\\n"
        + str(session.pid) + "\\n"
    )
deadline = time.time() + 10
while time.time() < deadline and not os.path.exists(session_file):
    time.sleep(0.01)
time.sleep(60)
"""
    bin_dir = _install_stub(tmp_path, timeout_stub)
    pid_file = tmp_path / "pids.txt"
    session_file = tmp_path / "session-pids.txt"
    env = _base_env(
        bin_dir,
        OPENCODE_TTY_TIMEOUT="2",
        FAKE_PID_FILE=str(pid_file),
        FAKE_SESSION_PID_FILE=str(session_file),
    )

    started = time.monotonic()
    proc = _run_wrapper(env, MODEL, "hang forever", timeout=15)
    elapsed = time.monotonic() - started

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "timed out" in proc.stderr.lower()
    assert elapsed < 10
    assert pid_file.is_file()
    assert session_file.is_file()
    pids = {
        int(token)
        for path in (pid_file, session_file)
        for token in path.read_text(encoding="utf-8").split()
    }
    assert len(pids) >= 4

    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and any(_pid_live(pid) for pid in pids):
        time.sleep(0.05)
    remaining = [pid for pid in pids if _pid_live(pid)]
    for pid in remaining:
        try:
            os.kill(pid, 9)
        except OSError:
            pass
    assert remaining == [], f"descendant processes survived timeout: {remaining}"


@pytest.mark.parametrize(
    "output",
    [
        "REVIEW: APPROVE\nship it\n",
        "REVIEW: REQUEST_CHANGES\nfix it\n",
        "\x1b[1mREVIEW: APPROVE\x1b[0m\nansi verdict\n",
        "review: request_changes\nlowercase verdict\n",
    ],
)
def test_review_verdicts_pass_through_unchanged(tmp_path, output):
    bin_dir = _install_stub(tmp_path)
    env = _base_env(bin_dir, FAKE_SCRIPT_OUTPUT=output)
    proc = _run_wrapper(env, MODEL, REVIEW_PROMPT)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == output
    assert proc.stderr == ""


def test_review_missing_verdict_fails_closed(tmp_path):
    bin_dir = _install_stub(tmp_path)
    env = _base_env(
        bin_dir,
        FAKE_SCRIPT_OUTPUT="The patch looks plausible, but has no marker.\n",
    )
    proc = _run_wrapper(env, MODEL, REVIEW_PROMPT)

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "verdict" in proc.stderr.lower()


def test_review_invokes_fake_opencode_exactly_once_without_retry(tmp_path):
    count_stub = """import os, sys

path = os.environ["FAKE_COUNT_FILE"]
try:
    count = int(open(path, encoding="utf-8").read() or "0")
except Exception:
    count = 0
count += 1
with open(path, "w", encoding="utf-8") as fh:
    fh.write(str(count))
if count == 1:
    sys.stdout.write("not a verdict yet\\n")
else:
    sys.stdout.write("REVIEW: APPROVE\\nretried\\n")
"""
    bin_dir = _install_stub(tmp_path, count_stub)
    count_file = tmp_path / "count.txt"
    env = _base_env(bin_dir, FAKE_COUNT_FILE=str(count_file))
    proc = _run_wrapper(env, MODEL, REVIEW_PROMPT)

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert count_file.read_text(encoding="utf-8") == "1"


def test_agent_invokes_fake_opencode_exactly_once_without_retry(tmp_path):
    count_stub = """import os, sys

path = os.environ["FAKE_COUNT_FILE"]
try:
    count = int(open(path, encoding="utf-8").read() or "0")
except Exception:
    count = 0
count += 1
with open(path, "w", encoding="utf-8") as fh:
    fh.write(str(count))
if count == 1:
    sys.stdout.write("")
else:
    sys.stdout.write("done\\n")
"""
    bin_dir = _install_stub(tmp_path, count_stub)
    count_file = tmp_path / "count.txt"
    env = _base_env(bin_dir, FAKE_COUNT_FILE=str(count_file))
    proc = _run_wrapper(env, MODEL, "do the work")

    assert proc.returncode != 0
    assert proc.stdout == ""
    assert count_file.read_text(encoding="utf-8") == "1"
