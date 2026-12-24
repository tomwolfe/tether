"""Tests for tools/enumerate_mutations.py."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import enumerate_mutations as EM  # noqa: E402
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


def _init_repo(repo: Path, files: dict[str, str]) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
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

    def fake_run(command: list[str], **kwargs: Any):
        calls.append({"command": command, **kwargs})
        return subprocess.CompletedProcess(
            command, 1, stdout="out", stderr="err"
        )

    monkeypatch.setattr(EM.subprocess, "run", fake_run)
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
    assert call["timeout"] == 17
    assert call["shell"] is False
    assert call["env"]["PYTHONPATH"] == str(worker_root / "src")

    qed_calls: list[dict[str, Any]] = []

    def fake_qed_run(command: list[str], **kwargs: Any):
        qed_calls.append({"command": command, **kwargs})
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    monkeypatch.setattr(EM.subprocess, "run", fake_qed_run)
    passed, detail = EM.make_suite_factory("QED", ["tests/test_q.py"], 5)(
        worker_root
    )()
    assert passed is True and detail == "ok"
    assert qed_calls[0]["env"].get("PYTHONPATH") != str(worker_root / "src")


def test_timeout_expired_propagates_from_suite_factory(
    monkeypatch, tmp_path: Path
):
    def fake_run(command: list[str], **kwargs: Any):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(EM.subprocess, "run", fake_run)
    suite = EM.make_suite_factory("QED", ["tests/test_q.py"], 1)(tmp_path)
    with pytest.raises(subprocess.TimeoutExpired):
        suite()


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
