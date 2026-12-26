"""Tests for tools/enumerate_mutations.py."""
from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import enumerate_mutations as EM  # noqa: E402
from tether import verification  # noqa: E402
from tether.models import MutantResult, MutationSummary  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert proc.returncode == 0, f"git {args}: {proc.stderr}\n{proc.stdout}"
    return proc.stdout.strip()


def _init_repo(repo: Path, files: dict[str, str | bytes]) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "enumerate-test@example.invalid")
    _git(repo, "config", "user.name", "Enumerate Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    return _git(repo, "rev-parse", "HEAD")


def _assert_report_shape(payload: dict[str, Any]) -> None:
    assert set(payload) == {
        "schema",
        "repo",
        "module",
        "head",
        "required_model",
        "module_sha256",
        "generated",
        "killed",
        "survived",
        "timeout",
        "kill_rate",
        "survivors",
        "per_operator",
        "suites",
        "workers",
        "timeout_seconds",
        "line_count",
    }
    assert payload["schema"] == "mutation-measurement/v1"
    assert payload["required_model"] == "opencode-go/deepseek-v4.1-flash"
    assert len(payload["module_sha256"]) == 64
    assert all(ch in "0123456789abcdef" for ch in payload["module_sha256"])


def test_report_path_mapping_is_deterministic(tmp_path: Path):
    out_dir = tmp_path / "reports"
    first = EM.report_path(out_dir, "tether", "src/tether/core.py")
    second = EM.report_path(out_dir, "tether", "src/tether/core.py")
    assert first == second == out_dir / "tether_src_tether_core_py.json"
    assert EM.report_path(out_dir, "QED", "parser.py") == (
        out_dir / "QED_parser_py.json"
    )
    assert EM.report_path(out_dir, "QED", "pkg/sub/mod.py") == (
        out_dir / "QED_pkg_sub_mod_py.json"
    )


def test_build_report_shape_counts_and_timeout_survivors():
    results = [
        MutantResult(
            file="pkg/mod.py",
            operator="negate_compare",
            site="1:4",
            status="killed",
        ),
        MutantResult(
            file="pkg/mod.py",
            operator="flip_bool",
            site="2:4",
            status="survived",
        ),
        MutantResult(
            file="pkg/mod.py",
            operator="break_return",
            site="3:4",
            status="timeout",
        ),
    ]
    summary = MutationSummary(
        total=3,
        killed=1,
        survived=1,
        timeout=1,
        skipped=0,
        kill_rate=0.5,
        per_operator={
            "negate_compare": {"killed": 1, "survived": 0, "timeout": 0},
            "flip_bool": {"killed": 0, "survived": 1, "timeout": 0},
            "break_return": {"killed": 0, "survived": 0, "timeout": 1},
        },
    )
    payload = EM.build_report(
        repo_label="QED",
        target="pkg/mod.py",
        head="a" * 40,
        module_sha256="b" * 64,
        line_count=3,
        suites=["tests/test_mod.py"],
        workers=8,
        timeout_seconds=30,
        summary=summary,
        results=results,
    )
    _assert_report_shape(payload)
    assert payload == {
        "schema": "mutation-measurement/v1",
        "repo": "QED",
        "module": "pkg/mod.py",
        "head": "a" * 40,
        "required_model": "opencode-go/deepseek-v4.1-flash",
        "module_sha256": "b" * 64,
        "generated": 3,
        "killed": 1,
        "survived": 1,
        "timeout": 1,
        "kill_rate": 0.5,
        "survivors": [
            {
                "site": "2:4",
                "operator": "flip_bool",
                "status": "survived",
            },
            {
                "site": "3:4",
                "operator": "break_return",
                "status": "timeout",
            },
        ],
        "per_operator": {
            "negate_compare": {"killed": 1, "survived": 0, "timeout": 0},
            "flip_bool": {"killed": 0, "survived": 1, "timeout": 0},
            "break_return": {"killed": 0, "survived": 0, "timeout": 1},
        },
        "suites": ["tests/test_mod.py"],
        "workers": 8,
        "timeout_seconds": 30,
        "line_count": 3,
    }


def test_build_report_refuses_skipped_and_unaccounted_rows():
    summary = MutationSummary(per_operator={})
    skipped = [
        MutantResult(
            file="mod.py",
            operator="",
            site="",
            status="skipped",
            detail="unparseable",
        )
    ]
    with pytest.raises(EM.EnumerationError, match="skipped"):
        EM.build_report(
            repo_label="tether",
            target="mod.py",
            head="a" * 40,
            module_sha256="b" * 64,
            line_count=1,
            suites=["tests/test_mod.py"],
            workers=1,
            timeout_seconds=30,
            summary=summary,
            results=skipped,
        )
    unknown: list[Any] = [
        SimpleNamespace(
            site="1:0", operator="flip_bool", status="mystery"
        )
    ]
    with pytest.raises(EM.EnumerationError, match="inconsistent"):
        EM.build_report(
            repo_label="tether",
            target="mod.py",
            head="a" * 40,
            module_sha256="b" * 64,
            line_count=1,
            suites=["tests/test_mod.py"],
            workers=1,
            timeout_seconds=30,
            summary=summary,
            results=unknown,
        )


def test_suite_factory_uses_shell_free_command_timeout_and_pythonpath(
    monkeypatch, tmp_path: Path
):
    calls: list[dict[str, Any]] = []

    class FakePopen:
        def __init__(self, command: list[str], **kwargs: Any):
            self.command = command
            self.kwargs = kwargs
            self.pid = 4242
            self.stdout = None
            self.stderr = None
            self.returncode = 1
            self.communicate_timeout: Any = None
            calls.append({"command": command, **kwargs})

        def communicate(self, timeout: Any = None):
            self.communicate_timeout = timeout
            calls[-1]["communicate_timeout"] = timeout
            return "out", "err"

    monkeypatch.setattr(EM.subprocess, "Popen", FakePopen)
    worker_root = tmp_path / "worker"
    suite = EM.make_suite_factory("tether", ["tests/test_a.py"], 17)(
        worker_root
    )
    passed, detail = suite()
    assert passed is False
    assert detail == "outerr"
    assert len(calls) == 1
    call = calls[0]
    assert call["command"] == [
        sys.executable,
        "-m",
        "pytest",
        "-x",
        "-q",
        "-p",
        "no:cacheprovider",
        "tests/test_a.py",
    ]
    assert call["cwd"] == str(worker_root)
    assert call["communicate_timeout"] == 17
    assert call["shell"] is False
    assert call["stdout"] is subprocess.PIPE
    assert call["stderr"] is subprocess.PIPE
    assert call["text"] is True
    assert call["start_new_session"] is True
    assert call["env"]["PYTHONPATH"] == str(worker_root / "src")

    qed_calls: list[dict[str, Any]] = []

    class FakeQedPopen(FakePopen):
        def __init__(self, command: list[str], **kwargs: Any):
            super().__init__(command, **kwargs)
            self.returncode = 0
            qed_calls.append({"command": command, **kwargs})

        def communicate(self, timeout: Any = None):
            self.communicate_timeout = timeout
            qed_calls[-1]["communicate_timeout"] = timeout
            return "ok", ""

    monkeypatch.setattr(EM.subprocess, "Popen", FakeQedPopen)
    passed, detail = EM.make_suite_factory("QED", ["tests/test_q.py"], 5)(
        worker_root
    )()
    assert passed is True and detail == "ok"
    assert qed_calls[0]["command"][-1] == "tests/test_q.py"
    assert qed_calls[0]["cwd"] == str(worker_root)
    assert qed_calls[0]["shell"] is False
    assert qed_calls[0]["start_new_session"] is True
    assert qed_calls[0]["communicate_timeout"] == 5
    assert qed_calls[0]["env"].get("PYTHONPATH") != str(worker_root / "src")


def test_timeout_expired_propagates_from_suite_factory(
    monkeypatch, tmp_path: Path
):
    class CloseableStream:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class FakeProcess:
        def __init__(self):
            self.pid = 4321
            self.stdout = CloseableStream()
            self.stderr = CloseableStream()
            self.communicate_timeouts: list[Any] = []
            self.wait_timeouts: list[Any] = []
            self.killed = False

        def communicate(self, timeout: Any = None):
            self.communicate_timeouts.append(timeout)
            raise subprocess.TimeoutExpired(["pytest"], timeout)

        def kill(self):
            self.killed = True

        def wait(self, timeout: Any = None):
            self.wait_timeouts.append(timeout)
            return -signal.SIGKILL

    proc = FakeProcess()
    killpg_calls: list[tuple[int, int]] = []
    monkeypatch.setattr(
        EM.subprocess, "Popen", lambda *args, **kwargs: proc
    )
    monkeypatch.setattr(EM.os, "getpgid", lambda pid: 98765)
    monkeypatch.setattr(
        EM.os,
        "killpg",
        lambda pgid, sig: killpg_calls.append((pgid, sig)),
    )
    suite = EM.make_suite_factory("QED", ["tests/test_q.py"], 5)(tmp_path)
    with pytest.raises(subprocess.TimeoutExpired) as excinfo:
        suite()
    assert excinfo.value.timeout == 5
    assert killpg_calls == [(98765, signal.SIGKILL)]
    assert proc.killed is True
    assert proc.communicate_timeouts == [5, 1]
    assert proc.wait_timeouts == [1]
    assert proc.stdout.closed is True
    assert proc.stderr.closed is True


def test_kill_process_group_falls_back_to_proc_pid(monkeypatch):
    class CloseableStream:
        def close(self):
            pass

    class FakeProcess:
        pid = 2468
        stdout = CloseableStream()
        stderr = CloseableStream()

        def communicate(self, timeout: Any = None):
            return "", ""

        def kill(self):
            pass

        def wait(self, timeout: Any = None):
            return 0

    killpg_calls: list[tuple[int, int]] = []
    monkeypatch.setattr(
        EM.os, "getpgid", lambda pid: (_ for _ in ()).throw(OSError())
    )
    monkeypatch.setattr(
        EM.os,
        "killpg",
        lambda pgid, sig: killpg_calls.append((pgid, sig)),
    )
    EM._kill_process_group(FakeProcess())
    assert killpg_calls == [(2468, signal.SIGKILL)]


def test_suite_timeout_kills_hanging_grandchild_promptly(tmp_path: Path):
    worker_root = tmp_path / "worker"
    tests_dir = worker_root / "tests"
    tests_dir.mkdir(parents=True)
    pid_file = tmp_path / "grandchild.pid"
    (worker_root / "pytest.ini").write_text(
        "[pytest]\naddopts = -s\n", encoding="utf-8"
    )
    (tests_dir / "test_hang.py").write_text(
        "import subprocess\n"
        "import sys\n"
        "import time\n"
        "from pathlib import Path\n"
        "\n"
        "def test_spawns_hanging_grandchild():\n"
        "    child = subprocess.Popen(\n"
        "        [sys.executable, '-c', 'import time; time.sleep(60)']\n"
        "    )\n"
        f"    Path({str(pid_file)!r}).write_text(\n"
        "        str(child.pid), encoding='utf-8'\n"
        "    )\n"
        "    time.sleep(60)\n",
        encoding="utf-8",
    )
    suite = EM.make_suite_factory(
        "QED", ["tests/test_hang.py"], 1
    )(worker_root)
    started = time.monotonic()
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            suite()
        elapsed = time.monotonic() - started
        assert elapsed < 15
        assert pid_file.exists()
        pid = int(pid_file.read_text(encoding="utf-8"))
        deadline = time.monotonic() + 5
        while True:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            if time.monotonic() >= deadline:
                pytest.fail(f"grandchild {pid} survived suite timeout")
            time.sleep(0.05)
    finally:
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pid = None
            if pid is not None:
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass


def test_synthetic_target_run_writes_deterministic_report(tmp_path: Path):
    repo = tmp_path / "synthetic"
    target = "src/tether/sample.py"
    suite = "tests/test_sample.py"
    head = _init_repo(
        repo,
        {
            ".gitignore": ".venv/\n__pycache__/\n",
            "src/tether/__init__.py": "",
            target: (
                "def is_positive(value):\n"
                "    return value > 0\n"
            ),
            suite: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_positive():\n"
                "    assert is_positive(1) is True\n"
                "    assert is_positive(-1) is False\n"
            ),
        },
    )
    # Untracked heavy directory must not be needed by the temporary clone.
    (repo / ".venv").mkdir()
    (repo / ".venv" / "sentinel").write_text("heavy\n", encoding="utf-8")
    out_dir = tmp_path / "out"

    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "2",
        "--timeout-seconds", "15",
        "--out-dir", str(out_dir),
    ])
    assert rc == 0
    expected_path = out_dir / "tether_src_tether_sample_py.json"
    assert sorted(path.name for path in out_dir.iterdir()) == [
        expected_path.name
    ]
    payload = json.loads(expected_path.read_text(encoding="utf-8"))
    _assert_report_shape(payload)
    target_bytes = (repo / target).read_bytes()
    assert payload["repo"] == "tether"
    assert payload["module"] == target
    assert payload["head"] == head
    assert payload["module_sha256"] == hashlib.sha256(
        target_bytes
    ).hexdigest()
    assert payload["generated"] == 4
    assert payload["killed"] == 3
    assert payload["survived"] == 1
    assert payload["timeout"] == 0
    assert payload["kill_rate"] == 0.75
    assert payload["suites"] == [suite]
    assert payload["workers"] == 2
    assert payload["timeout_seconds"] == 15
    assert payload["line_count"] == 2
    assert len(payload["survivors"]) == 1
    assert payload["survivors"][0]["operator"] == "boundary_shift"
    assert payload["survivors"][0]["status"] == "survived"
    assert payload["survivors"][0]["site"].startswith("2:")
    assert set(payload["per_operator"]) == {
        "negate_compare",
        "constant_perturbation",
        "break_return",
        "boundary_shift",
    }
    assert payload["per_operator"]["boundary_shift"] == {
        "killed": 0,
        "survived": 1,
        "timeout": 0,
    }
    assert sum(
        counts["killed"] for counts in payload["per_operator"].values()
    ) == 3
    assert sum(
        counts["survived"] for counts in payload["per_operator"].values()
    ) == 1
    # The source target in the original repository is untouched.
    assert (repo / target).read_bytes() == target_bytes


def test_failing_baseline_suite_raises_and_writes_no_report(tmp_path: Path):
    repo = tmp_path / "synthetic"
    target = "src/tether/sample.py"
    suite = "tests/test_sample.py"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: (
                "def is_positive(value):\n"
                "    return value > 0\n"
            ),
            suite: (
                "def test_baseline_failure():\n"
                "    assert False\n"
            ),
        },
    )
    out_dir = tmp_path / "out"

    with pytest.raises(EM.EnumerationError, match="baseline"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
        )
    assert not out_dir.exists()


def _sample_target_repo(tmp_path: Path) -> tuple[Path, str, str]:
    repo = tmp_path / "synthetic"
    target = "src/tether/sample.py"
    suite = "tests/test_sample.py"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: (
                "def is_positive(value):\n"
                "    return value > 0\n"
            ),
            suite: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_positive():\n"
                "    assert is_positive(1) is True\n"
                "    assert is_positive(-1) is False\n"
            ),
        },
    )
    return repo, target, suite


def _first_mutant_cache_key(
    repo: Path, target: str, suites: list[str]
) -> str:
    raw = (repo / target).read_bytes()
    seed = int.from_bytes(
        hashlib.sha256(target.encode("utf-8")).digest()[:8], "big"
    )
    mutants = verification.generate_mutants(
        raw.decode("utf-8"),
        list(verification.MUTATION_OPERATORS),
        seed=seed,
        max_mutants=10**9,
    )
    return EM.mutation_cache_key(
        hashlib.sha256(raw).hexdigest(),
        mutants[0].operator,
        mutants[0].site,
        EM.selected_suite_hash(suites),
    )


def _two_suite_target_repo(
    tmp_path: Path,
) -> tuple[Path, str, str, str]:
    repo = tmp_path / "synthetic_two_suites"
    target = "src/tether/sample.py"
    suite_a = "tests/test_a.py"
    suite_b = "tests/test_b.py"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: (
                "def is_positive(value):\n"
                "    return value > 0\n"
            ),
            suite_a: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_positive():\n"
                "    assert is_positive(1) is True\n"
                "    assert is_positive(-1) is False\n"
            ),
            suite_b: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_more_positive():\n"
                "    assert is_positive(2) is True\n"
            ),
        },
    )
    return repo, target, suite_a, suite_b


def test_parser_execution_order_is_optional_and_repeatable():
    parser = EM._build_parser()
    base = [
        "--repo-label", "tether",
        "--target", "tests/test_mod.py",
        "--suite", "tests/test_a.py",
        "--out-dir", "out",
    ]
    omitted = parser.parse_args(base)
    assert omitted.execution_order is None
    wired = parser.parse_args([
        *base,
        "--execution-order", "tests/test_b.py",
        "--execution-order", "tests/test_a.py",
    ])
    assert wired.execution_order == [
        "tests/test_b.py",
        "tests/test_a.py",
    ]


@pytest.mark.parametrize(
    "kind", ["missing", "extra", "duplicate", "empty"]
)
def test_invalid_execution_order_fails_closed_without_report_or_status(
    tmp_path: Path, kind: str
):
    repo, target, suite = _sample_target_repo(tmp_path)
    other_suite = "tests/test_other.py"
    canonical_suites = [suite, other_suite]
    if kind == "missing":
        execution_order = [suite]
    elif kind == "extra":
        execution_order = [
            suite, other_suite, "tests/test_extra.py",
        ]
    elif kind == "duplicate":
        execution_order = [suite, suite]
    else:
        execution_order = []
    out_dir = tmp_path / "out"
    cache_dir = tmp_path / "cache"
    status_path = tmp_path / "status.json"
    with pytest.raises(EM.EnumerationError, match="execution-order"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=canonical_suites,
            execution_order=execution_order,
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            cache_dir=cache_dir,
            status_out=status_path,
        )
    assert not out_dir.exists()
    assert not cache_dir.exists()
    assert not status_path.exists()


def test_invalid_execution_order_cli_returns_nonzero_without_outputs(
    tmp_path: Path,
):
    repo, target, suite = _sample_target_repo(tmp_path)
    other_suite = "tests/test_other.py"
    out_dir = tmp_path / "out"
    cache_dir = tmp_path / "cache"
    status_path = tmp_path / "status.json"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--suite", other_suite,
        "--execution-order", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(out_dir),
        "--cache-dir", str(cache_dir),
        "--status-out", str(status_path),
    ])
    assert rc == 1
    assert not out_dir.exists()
    assert not cache_dir.exists()
    assert not status_path.exists()


def test_cache_second_run_reuses_statuses_without_rerunning_suite(
    monkeypatch, tmp_path: Path
):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    pytest_calls: list[list[str]] = []
    real_popen = subprocess.Popen

    def counting_popen(command, *args: Any, **kwargs: Any):
        parts = [str(part) for part in command]
        if "pytest" in parts:
            pytest_calls.append(parts)
        return real_popen(command, *args, **kwargs)

    monkeypatch.setattr(EM.subprocess, "Popen", counting_popen)

    first_out = tmp_path / "out1"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(first_out),
        "--cache-dir", str(cache_dir),
    ])
    assert rc == 0
    report_path = first_out / "tether_src_tether_sample_py.json"
    first_report = json.loads(report_path.read_text(encoding="utf-8"))
    # Baseline precheck plus one suite run per mutant.
    assert len(pytest_calls) == 5
    cache_files = sorted(cache_dir.glob("*.json"))
    assert len(cache_files) == 4
    assert all(
        json.loads(path.read_text(encoding="utf-8"))["status"]
        in ("killed", "survived", "timeout")
        for path in cache_files
    )

    pytest_calls.clear()
    second_out = tmp_path / "out2"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(second_out),
        "--cache-dir", str(cache_dir),
    ])
    assert rc == 0
    second_report = json.loads(
        (second_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert second_report == first_report
    # Only the clean-clone baseline precheck may invoke pytest.
    assert len(pytest_calls) == 1


@pytest.mark.parametrize(
    "payload",
    [
        "{not valid json",
        "{}",
        json.dumps({"status": "bogus"}),
        json.dumps({"status": "skipped"}),
    ],
)
def test_malformed_cache_fails_closed_and_writes_no_report(
    tmp_path: Path, payload: str
):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    key = _first_mutant_cache_key(repo, target, [suite])
    (cache_dir / f"{key}.json").write_text(payload, encoding="utf-8")
    out_dir = tmp_path / "out"
    with pytest.raises(EM.EnumerationError, match="cache"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            cache_dir=cache_dir,
        )
    assert not out_dir.exists()


@pytest.mark.parametrize(
    "kind",
    ["missing", "malformed-json", "invalid-schema"],
)
def test_malformed_coverage_map_fails_closed_and_writes_no_report(
    tmp_path: Path, kind: str
):
    repo, target, suite = _sample_target_repo(tmp_path)
    coverage_path = tmp_path / "coverage.json"
    if kind == "missing":
        pass
    elif kind == "malformed-json":
        coverage_path.write_text("{broken", encoding="utf-8")
    else:
        coverage_path.write_text(
            json.dumps({"schema": "coverage-map/other", "suites": {}}),
            encoding="utf-8",
        )
    out_dir = tmp_path / "out"
    cache_dir = tmp_path / "cache"
    with pytest.raises(EM.EnumerationError, match="coverage"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            coverage_map=coverage_path,
            cache_dir=cache_dir,
        )
    assert not out_dir.exists()
    assert not cache_dir.exists()


def test_coverage_selection_excludes_non_covering_killer_suite(tmp_path: Path):
    repo = tmp_path / "synthetic"
    target = "src/tether/sample.py"
    covering_suite = "tests/test_cover.py"
    noncovering_suite = "tests/test_other.py"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: (
                "def is_positive(value):\n"
                "    return value > 0\n"
            ),
            covering_suite: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_cover():\n"
                "    assert is_positive(5) is True\n"
            ),
            noncovering_suite: (
                "from tether.sample import is_positive\n"
                "\n"
                "\n"
                "def test_other():\n"
                "    assert is_positive(0) is False\n"
            ),
        },
    )
    coverage_path = tmp_path / "coverage.json"
    coverage_path.write_text(
        json.dumps({
            "schema": "coverage-map/v1",
            "suites": {
                covering_suite: [target],
                noncovering_suite: ["src/tether/other.py"],
            },
        }),
        encoding="utf-8",
    )
    suites = [covering_suite, noncovering_suite]

    guided_out = tmp_path / "guided"
    EM.enumerate_mutations(
        repo_root=repo,
        repo_label="tether",
        targets=[target],
        suites=suites,
        workers=1,
        timeout_seconds=15,
        out_dir=guided_out,
        coverage_map=coverage_path,
    )
    guided = json.loads(
        (guided_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert guided["suites"] == [covering_suite]
    assert guided["generated"] == 4
    assert guided["killed"] == 2
    assert guided["survived"] == 2
    guided_survivor_ops = {
        row["operator"] for row in guided["survivors"]
    }
    assert "boundary_shift" in guided_survivor_ops

    full_out = tmp_path / "full"
    EM.enumerate_mutations(
        repo_root=repo,
        repo_label="tether",
        targets=[target],
        suites=suites,
        workers=1,
        timeout_seconds=15,
        out_dir=full_out,
    )
    full = json.loads(
        (full_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert full["suites"] == suites
    # The non-covering suite would have killed the boundary_shift mutant.
    assert full["killed"] == 3
    assert full["survived"] == 1


def test_timeout_status_round_trips_through_cache(
    monkeypatch, tmp_path: Path
):
    repo, target, suite = _sample_target_repo(tmp_path)
    original_source = (repo / target).read_text(encoding="utf-8")
    cache_dir = tmp_path / "cache"
    real_factory = EM.make_suite_factory

    def timeout_factory(repo_label, suites, timeout_seconds):
        factory = real_factory(repo_label, suites, timeout_seconds)

        def wrapper(worker_root: Path):
            run_suite = factory(worker_root)

            def run_with_timeout():
                mutated = (Path(worker_root) / target).read_text(
                    encoding="utf-8"
                )
                if mutated != original_source:
                    raise subprocess.TimeoutExpired(
                        ["pytest"], timeout_seconds
                    )
                return run_suite()

            return run_with_timeout

        return wrapper

    monkeypatch.setattr(EM, "make_suite_factory", timeout_factory)
    first_out = tmp_path / "out1"
    EM.enumerate_mutations(
        repo_root=repo,
        repo_label="tether",
        targets=[target],
        suites=[suite],
        workers=1,
        timeout_seconds=15,
        out_dir=first_out,
        cache_dir=cache_dir,
    )
    first = json.loads(
        (first_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert first["generated"] == 4
    assert first["killed"] == 0
    assert first["survived"] == 0
    assert first["timeout"] == 4
    assert first["kill_rate"] == 0.0
    cache_files = sorted(cache_dir.glob("*.json"))
    assert len(cache_files) == 4
    assert all(
        json.loads(path.read_text(encoding="utf-8")) == {"status": "timeout"}
        for path in cache_files
    )

    monkeypatch.setattr(EM, "make_suite_factory", real_factory)
    second_out = tmp_path / "out2"
    EM.enumerate_mutations(
        repo_root=repo,
        repo_label="tether",
        targets=[target],
        suites=[suite],
        workers=1,
        timeout_seconds=15,
        out_dir=second_out,
        cache_dir=cache_dir,
    )
    second = json.loads(
        (second_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert second == first
    assert second["timeout"] == 4
    assert second["killed"] == 0


def _counting_pytest_popen(
    monkeypatch: pytest.MonkeyPatch,
) -> list[list[str]]:
    pytest_calls: list[list[str]] = []
    real_popen = subprocess.Popen

    def counting_popen(command, *args: Any, **kwargs: Any):
        parts = [str(part) for part in command]
        if "pytest" in parts:
            pytest_calls.append(parts)
        return real_popen(command, *args, **kwargs)

    monkeypatch.setattr(EM.subprocess, "Popen", counting_popen)
    return pytest_calls


def test_execution_order_controls_pytest_argv_but_not_report_or_cache(
    monkeypatch, tmp_path: Path
):
    repo, target, suite_a, suite_b = _two_suite_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    pytest_calls = _counting_pytest_popen(monkeypatch)
    first_out = tmp_path / "out_first"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite_a,
        "--suite", suite_b,
        "--execution-order", suite_b,
        "--execution-order", suite_a,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(first_out),
        "--cache-dir", str(cache_dir),
    ])
    assert rc == 0
    # Baseline precheck plus one suite run per mutant.
    assert len(pytest_calls) == 5
    assert all(call[-2:] == [suite_b, suite_a] for call in pytest_calls)
    first_report = json.loads(
        (first_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert first_report["suites"] == [suite_a, suite_b]
    canonical_key = _first_mutant_cache_key(
        repo, target, [suite_a, suite_b]
    )
    reversed_key = _first_mutant_cache_key(
        repo, target, [suite_b, suite_a]
    )
    assert canonical_key != reversed_key
    assert (cache_dir / f"{canonical_key}.json").is_file()
    assert not (cache_dir / f"{reversed_key}.json").exists()
    cache_files_before = sorted(
        path.name for path in cache_dir.glob("*.json")
    )
    assert len(cache_files_before) == 4

    pytest_calls.clear()
    second_out = tmp_path / "out_second"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite_a,
        "--suite", suite_b,
        "--execution-order", suite_a,
        "--execution-order", suite_b,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(second_out),
        "--cache-dir", str(cache_dir),
    ])
    assert rc == 0
    # Only the baseline precheck reruns, in the new execution order.
    assert len(pytest_calls) == 1
    assert pytest_calls[0][-2:] == [suite_a, suite_b]
    second_report = json.loads(
        (second_out / "tether_src_tether_sample_py.json").read_text(
            encoding="utf-8"
        )
    )
    assert second_report == first_report
    assert sorted(
        path.name for path in cache_dir.glob("*.json")
    ) == cache_files_before


def test_cache_shards_bounded_resume_and_complete_report(
    monkeypatch, tmp_path: Path
):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    pytest_calls = _counting_pytest_popen(monkeypatch)
    base_args = [
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--cache-dir", str(cache_dir),
    ]

    first_out = tmp_path / "out1"
    first_status = tmp_path / "status1.json"
    rc = EM.main([
        *base_args,
        "--max-new-mutants", "1",
        "--no-report",
        "--out-dir", str(first_out),
        "--status-out", str(first_status),
    ])
    assert rc == 0
    cache_files = list(cache_dir.iterdir())
    assert len(cache_files) == 1
    assert cache_files[0].suffix == ".json"
    assert sorted(path.name for path in cache_files) == [
        cache_files[0].name
    ]
    assert not first_out.exists()
    # Only the baseline precheck and the single bounded mutant ran.
    assert len(pytest_calls) == 2
    first_progress = json.loads(
        first_status.read_text(encoding="utf-8")
    )
    assert first_progress == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": 4,
        "cached_before": 0,
        "new_executed": 1,
        "cached_after": 1,
        "remaining": 3,
        "completed": False,
    }

    pytest_calls.clear()
    second_out = tmp_path / "out2"
    second_status = tmp_path / "status2.json"
    rc = EM.main([
        *base_args,
        "--max-new-mutants", "3",
        "--no-report",
        "--out-dir", str(second_out),
        "--status-out", str(second_status),
    ])
    assert rc == 0
    assert len(list(cache_dir.glob("*.json"))) == 4
    assert not second_out.exists()
    # Baseline precheck plus only the three previously uncached mutants.
    assert len(pytest_calls) == 4
    second_progress = json.loads(
        second_status.read_text(encoding="utf-8")
    )
    assert second_progress == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": 4,
        "cached_before": 1,
        "new_executed": 3,
        "cached_after": 4,
        "remaining": 0,
        "completed": True,
    }

    pytest_calls.clear()
    final_out = tmp_path / "final_out"
    final_status = tmp_path / "final_status.json"
    rc = EM.main([
        *base_args,
        "--max-new-mutants", "0",
        "--require-cache-complete",
        "--out-dir", str(final_out),
        "--status-out", str(final_status),
    ])
    assert rc == 0
    # Only the baseline precheck invokes pytest; all mutants are cache hits.
    assert len(pytest_calls) == 1
    report_file = (
        final_out / "tether_src_tether_sample_py.json"
    )
    assert sorted(path.name for path in final_out.iterdir()) == [
        report_file.name
    ]
    report = json.loads(report_file.read_text(encoding="utf-8"))
    _assert_report_shape(report)
    assert report["generated"] == 4
    assert report["killed"] == 3
    assert report["survived"] == 1
    assert report["timeout"] == 0
    assert report["generated"] == (
        report["killed"] + report["survived"] + report["timeout"]
    )
    assert sum(
        counts["killed"] + counts["survived"] + counts["timeout"]
        for counts in report["per_operator"].values()
    ) == report["generated"]
    assert len(report["survivors"]) == 1
    assert report["survivors"][0]["status"] == "survived"
    final_progress = json.loads(
        final_status.read_text(encoding="utf-8")
    )
    assert final_progress == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": 4,
        "cached_before": 4,
        "new_executed": 0,
        "cached_after": 4,
        "remaining": 0,
        "completed": True,
    }


def test_tool_cache_key_occurrence_matches_legacy_and_disambiguates():
    args = ("a" * 64, "arithmetic", "1:7", "suite-v1")
    base = EM.mutation_cache_key(*args)
    assert base == verification.mutation_cache_key(*args)
    expected_legacy = hashlib.sha256(
        json.dumps(
            list(args), separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    assert base == expected_legacy
    assert EM.mutation_cache_key(*args, occurrence=0) == base
    assert EM.mutation_cache_key(*args, 0) == base
    expected_second = hashlib.sha256(
        json.dumps(
            [*args, 2], separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    first = EM.mutation_cache_key(*args, occurrence=1)
    second = EM.mutation_cache_key(*args, occurrence=2)
    assert first == hashlib.sha256(
        json.dumps(
            [*args, 1], separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    assert second == expected_second
    assert len({base, first, second}) == 3
    assert all(len(key) == 64 for key in (base, first, second))


@pytest.mark.parametrize(
    "bad_occurrence",
    [-1, -5, True, False, 1.0, 1.5, "1", None],
)
def test_tool_cache_key_rejects_invalid_occurrence(bad_occurrence):
    with pytest.raises(ValueError):
        EM.mutation_cache_key(
            "a" * 64, "arithmetic", "1:7", "suite-v1",
            occurrence=bad_occurrence,
        )


def test_cache_keys_disambiguate_colliding_same_site_mutants(
    monkeypatch, tmp_path: Path
):
    target = "src/tether/sample.py"
    source = (
        "def divide(a, b, c):\n"
        "    return a / b / c\n"
    )
    suite = "tests/test_sample.py"
    repo = tmp_path / "collision_repo"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: source,
            suite: (
                "from tether.sample import divide\n"
                "\n"
                "\n"
                "def test_divide_callable():\n"
                "    assert callable(divide)\n"
            ),
        },
    )
    seed = int.from_bytes(
        hashlib.sha256(target.encode("utf-8")).digest()[:8], "big"
    )
    mutants = verification.generate_mutants(
        source,
        list(verification.MUTATION_OPERATORS),
        seed=seed,
        max_mutants=10**9,
    )
    arithmetic = [m for m in mutants if m.operator == "arithmetic"]
    assert len(arithmetic) == 2
    assert len({m.site for m in arithmetic}) == 1
    assert len({m.source for m in arithmetic}) == 2
    total = len(mutants)
    assert total == 5

    occurrences: list[int] = []
    seen: dict[tuple[str, str], int] = {}
    for mutant in mutants:
        base = (mutant.operator, mutant.site)
        occurrence = seen.get(base, 0)
        seen[base] = occurrence + 1
        occurrences.append(occurrence)
    assert occurrences.count(1) == 2
    statuses = [
        "killed" if occurrence == 0 else "survived"
        for occurrence in occurrences
    ]

    module_sha256 = hashlib.sha256(
        (repo / target).read_bytes()
    ).hexdigest()
    suite_hash = EM.selected_suite_hash([suite])
    expected_keys = [
        EM.mutation_cache_key(
            module_sha256,
            mutant.operator,
            mutant.site,
            suite_hash,
            occurrence=occurrences[index],
        )
        for index, mutant in enumerate(mutants)
    ]
    assert len(set(expected_keys)) == total
    for index, mutant in enumerate(mutants):
        if occurrences[index] == 0:
            assert expected_keys[index] == verification.mutation_cache_key(
                module_sha256, mutant.operator, mutant.site, suite_hash
            )

    status_by_source = {
        mutant.source: statuses[index]
        for index, mutant in enumerate(mutants)
    }
    assert len(status_by_source) == total
    executed_sources: list[str] = []

    def fake_execute_mutant(
        path: Path, original: bytes, mutated_source: str, suite_closure: Any
    ) -> tuple[str, str]:
        executed_sources.append(mutated_source)
        return status_by_source[mutated_source], ""

    monkeypatch.setattr(
        EM.verification, "_execute_mutant", fake_execute_mutant
    )

    cache_dir = tmp_path / "cache"
    common = {
        "repo_root": repo,
        "repo_label": "tether",
        "targets": [target],
        "suites": [suite],
        "workers": 1,
        "timeout_seconds": 15,
        "cache_dir": cache_dir,
    }

    first_out = tmp_path / "out1"
    first_status = tmp_path / "status1.json"
    EM.enumerate_mutations(
        **common,
        max_new_mutants=2,
        no_report=True,
        out_dir=first_out,
        status_out=first_status,
    )
    assert not first_out.exists()
    assert executed_sources == [m.source for m in mutants[:2]]
    assert sorted(path.name for path in cache_dir.glob("*.json")) == sorted(
        f"{key}.json" for key in expected_keys[:2]
    )
    for index in range(2):
        assert json.loads(
            (cache_dir / f"{expected_keys[index]}.json").read_text(
                encoding="utf-8"
            )
        ) == {"status": statuses[index]}
    assert json.loads(first_status.read_text(encoding="utf-8")) == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": total,
        "cached_before": 0,
        "new_executed": 2,
        "cached_after": 2,
        "remaining": 3,
        "completed": False,
    }

    second_out = tmp_path / "out2"
    second_status = tmp_path / "status2.json"
    EM.enumerate_mutations(
        **common,
        max_new_mutants=1,
        no_report=True,
        out_dir=second_out,
        status_out=second_status,
    )
    assert not second_out.exists()
    assert executed_sources == [m.source for m in mutants[:3]]
    assert sorted(path.name for path in cache_dir.glob("*.json")) == sorted(
        f"{key}.json" for key in expected_keys[:3]
    )
    assert not (cache_dir / f"{expected_keys[3]}.json").exists()
    assert json.loads(second_status.read_text(encoding="utf-8")) == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": total,
        "cached_before": 2,
        "new_executed": 1,
        "cached_after": 3,
        "remaining": 2,
        "completed": False,
    }

    third_out = tmp_path / "out3"
    third_status = tmp_path / "status3.json"
    EM.enumerate_mutations(
        **common,
        max_new_mutants=2,
        no_report=True,
        out_dir=third_out,
        status_out=third_status,
    )
    assert not third_out.exists()
    assert executed_sources == [m.source for m in mutants]
    assert sorted(path.name for path in cache_dir.glob("*.json")) == sorted(
        f"{key}.json" for key in expected_keys
    )
    for index, status in enumerate(statuses):
        assert json.loads(
            (cache_dir / f"{expected_keys[index]}.json").read_text(
                encoding="utf-8"
            )
        ) == {"status": status}
    assert json.loads(third_status.read_text(encoding="utf-8")) == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": total,
        "cached_before": 3,
        "new_executed": 2,
        "cached_after": total,
        "remaining": 0,
        "completed": True,
    }

    final_out = tmp_path / "final_out"
    final_status = tmp_path / "final_status.json"
    EM.enumerate_mutations(
        **common,
        require_cache_complete=True,
        out_dir=final_out,
        status_out=final_status,
    )
    assert executed_sources == [m.source for m in mutants]
    report_file = final_out / "tether_src_tether_sample_py.json"
    assert sorted(path.name for path in final_out.iterdir()) == [
        report_file.name
    ]
    report = json.loads(report_file.read_text(encoding="utf-8"))
    _assert_report_shape(report)
    expected_per_operator: dict[str, dict[str, int]] = {}
    for mutant, status in zip(mutants, statuses):
        counts = expected_per_operator.setdefault(
            mutant.operator, {"killed": 0, "survived": 0, "timeout": 0}
        )
        counts[status] += 1
    assert report["generated"] == total
    assert report["killed"] == statuses.count("killed")
    assert report["survived"] == statuses.count("survived")
    assert report["timeout"] == 0
    assert report["per_operator"] == expected_per_operator
    assert sorted(
        (row["operator"], row["site"], row["status"])
        for row in report["survivors"]
    ) == sorted(
        (mutant.operator, mutant.site, statuses[index])
        for index, mutant in enumerate(mutants)
        if statuses[index] == "survived"
    )
    assert json.loads(final_status.read_text(encoding="utf-8")) == {
        "schema": "mutation-cache-progress/v1",
        "repo": "tether",
        "module": target,
        "total": total,
        "cached_before": total,
        "new_executed": 0,
        "cached_after": total,
        "remaining": 0,
        "completed": True,
    }
    for index, status in enumerate(statuses):
        assert json.loads(
            (cache_dir / f"{expected_keys[index]}.json").read_text(
                encoding="utf-8"
            )
        ) == {"status": status}


def test_require_cache_complete_fails_before_mutation_and_writes_no_report(
    monkeypatch, tmp_path: Path
):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    rc = EM.main([
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--cache-dir", str(cache_dir),
        "--no-report",
        "--out-dir", str(tmp_path / "populate_out"),
    ])
    assert rc == 0
    cache_files = sorted(cache_dir.glob("*.json"))
    assert len(cache_files) == 4
    cache_files[-1].unlink()

    executed: list[Any] = []

    def record_execute(*args: Any, **kwargs: Any):
        executed.append(args)
        return "killed", ""

    monkeypatch.setattr(
        EM.verification, "_execute_mutant", record_execute
    )
    out_dir = tmp_path / "out"
    status_path = tmp_path / "status.json"
    with pytest.raises(EM.EnumerationError, match="incomplete"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            cache_dir=cache_dir,
            max_new_mutants=0,
            require_cache_complete=True,
            status_out=status_path,
        )
    assert executed == []
    assert not out_dir.exists()
    assert not status_path.exists()
    assert len(list(cache_dir.glob("*.json"))) == 3


@pytest.mark.parametrize(
    "flag",
    [
        "max-new-mutants",
        "no-report",
        "require-cache-complete",
        "status-out",
    ],
)
def test_cache_view_flags_require_cache_dir(tmp_path: Path, flag: str):
    repo, target, suite = _sample_target_repo(tmp_path)
    out_dir = tmp_path / "out"
    status_path = tmp_path / "status.json"
    argv = [
        "--repo-root", str(repo),
        "--repo-label", "tether",
        "--target", target,
        "--suite", suite,
        "--workers", "1",
        "--timeout-seconds", "15",
        "--out-dir", str(out_dir),
    ]
    if flag == "max-new-mutants":
        argv.extend(["--max-new-mutants", "1"])
    elif flag == "no-report":
        argv.append("--no-report")
    elif flag == "require-cache-complete":
        argv.append("--require-cache-complete")
    else:
        argv.extend(["--status-out", str(status_path)])
    assert EM.main(argv) == 1
    assert not out_dir.exists()
    assert not status_path.exists()


def test_negative_max_new_mutants_fails_closed(tmp_path: Path):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    out_dir = tmp_path / "out"
    with pytest.raises(EM.EnumerationError, match="max_new_mutants"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            cache_dir=cache_dir,
            max_new_mutants=-1,
        )
    assert not cache_dir.exists()
    assert not out_dir.exists()


def test_malformed_cache_fails_closed_in_no_report_mode(tmp_path: Path):
    repo, target, suite = _sample_target_repo(tmp_path)
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    key = _first_mutant_cache_key(repo, target, [suite])
    (cache_dir / f"{key}.json").write_text("{broken", encoding="utf-8")
    out_dir = tmp_path / "out"
    status_path = tmp_path / "status.json"
    with pytest.raises(EM.EnumerationError, match="cache"):
        EM.enumerate_mutations(
            repo_root=repo,
            repo_label="tether",
            targets=[target],
            suites=[suite],
            workers=1,
            timeout_seconds=15,
            out_dir=out_dir,
            cache_dir=cache_dir,
            max_new_mutants=1,
            no_report=True,
            status_out=status_path,
        )
    assert not out_dir.exists()
    assert not status_path.exists()


def _broken_target_repo(
    tmp_path: Path, kind: str
) -> tuple[Path, str, str]:
    repo = tmp_path / "broken_repo"
    target = "src/tether/broken.py"
    suite = "tests/test_ok.py"
    if kind == "non-utf8":
        content: str | bytes = b"def broken():\n    return 1\n# \xff\xfe\n"
    elif kind == "unparseable":
        content = "def broken(:\n    pass\n"
    else:
        content = "def broken():\n    return 1\n"
    _init_repo(
        repo,
        {
            "src/tether/__init__.py": "",
            target: content,
            suite: "def test_ok():\n    assert True\n",
        },
    )
    if kind == "unreadable":
        (repo / target).chmod(0)
    return repo, target, suite


@pytest.mark.parametrize(
    "kind", ["unreadable", "non-utf8", "unparseable"]
)
@pytest.mark.parametrize("no_report", [False, True])
def test_invalid_target_fails_closed_without_report_or_status(
    tmp_path: Path, kind: str, no_report: bool
):
    repo, target, suite = _broken_target_repo(tmp_path, kind)
    try:
        cache_dir = tmp_path / "cache"
        out_dir = tmp_path / "out"
        status_path = tmp_path / "status.json"
        argv = [
            "--repo-root", str(repo),
            "--repo-label", "tether",
            "--target", target,
            "--suite", suite,
            "--workers", "1",
            "--timeout-seconds", "15",
            "--out-dir", str(out_dir),
            "--cache-dir", str(cache_dir),
            "--status-out", str(status_path),
        ]
        if no_report:
            argv.append("--no-report")
        assert EM.main(argv) == 1
        assert not out_dir.exists()
        assert not status_path.exists()
        assert not cache_dir.exists()
    finally:
        if kind == "unreadable":
            (repo / target).chmod(0o644)
