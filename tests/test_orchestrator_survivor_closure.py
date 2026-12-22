"""Behavioral survivor-closure tests for tether.orchestrator.

These tests exercise observable behavior only: report dictionaries, audit
events, persisted evidence files, prompts sent to scripted adapters, lock
files, and git/workspace side effects.  They never inspect implementation
source text, AST, line numbers, or mutant metadata.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import tether.orchestrator as orch_mod
from tether.adapters.base import AgentAdapter, SessionInfo
from tether.audit import AuditTrail, find_session_dir
from tether.git_safety import create_checkpoint, head_sha
from tether.manifest import snapshot_manifest
from tether.models import (
    AgentState,
    AssertionResult,
    AssertionSpec,
    AutoProbesSpec,
    BudgetSpec,
    CheckpointInfo,
    MissionContract,
    MutantResult,
    MutationSpec,
    MutationSummary,
    ProbeSpec,
    RecoverySpec,
    RetriesSpec,
    ReviewSpec,
    TetherConfig,
    VerificationResult,
    VerificationSpec,
)
from tether.orchestrator import (
    REVIEW_RETRY_GUIDANCE,
    REVIEWER_CREDIBILITY_FAILURE,
    Orchestrator,
    _GitStateViolationError,
    _SandboxViolationError,
    _core_hooks_path,
    _file_sha256,
)
from tether.orchestrator import (
    _git_patch_bytes,
    _git_untracked_files,
    _hook_file_digests,
    _lock_age_seconds,
    _pid_alive,
    _read_lock_payload,
    _release_writer_lock,
    _run_credibility_probe,
    _snapshot_hook_integrity,
    _submodule_shas,
    acquire_writer_lock,
    find_incomplete_sessions,
    fresh_lock_holder,
    writer_lock_path,
)
from tether.verification import ProbeResult

PASS_CMD = f"{sys.executable} -c 'pass'"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def _git_repo(project: Path, files: dict[str, str] | None = None) -> str:
    project.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"],
                   cwd=project, check=True)
    subprocess.run(["git", "config", "user.name", "t"],
                   cwd=project, check=True)
    for rel, content in (files or {"f.txt": "original\n"}).items():
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=project, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=project, check=True)
    return head_sha(project) or ""


def _gb(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(project), *args],
                          capture_output=True, text=True, check=True)


def _mission(**kwargs) -> MissionContract:
    kwargs.setdefault("name", "m")
    kwargs.setdefault("goal", "g")
    if "verification" not in kwargs:
        kwargs["verification"] = VerificationSpec(commands=[PASS_CMD])
    return MissionContract(mission={}, **kwargs)


def _audit(project: Path, session_id: str = "sess12345678") -> AuditTrail:
    return AuditTrail(project, ".tether/sessions", "m", session_id)


def _events(project: Path, report: dict) -> list[dict]:
    d = find_session_dir(project, ".tether/sessions", report["session_id"])
    assert d is not None
    return [json.loads(line) for line in
            (d / "events.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]


class _ScriptedAdapter(AgentAdapter):
    """Deterministic adapter.  ``handler(prompt, session, adapter)`` decides
    each reply; the default replies to plan/execute/review/auto-probe
    sessions with completed states."""

    name = "scripted"
    verified = True

    def __init__(self, handler=None, *, available: bool = True,
                 settings: dict | None = None, name: str | None = None):
        super().__init__(settings or {})
        self.handler = handler
        self._available = available
        if name is not None:
            self.name = name
        self.sessions: list[SessionInfo] = []
        self.prompts: list[tuple[str, str]] = []
        self.cancelled: list[SessionInfo] = []
        self.started_with: list[tuple[str, str]] = []

    def is_available(self):
        return self._available, "" if self._available else "missing binary"

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        self.started_with.append((project_dir, session_id))
        info = SessionInfo(session_id=session_id, project_dir=project_dir)
        self.sessions.append(info)
        return info

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        self.prompts.append((session.session_id, prompt))
        if self.handler is not None:
            return self.handler(prompt, session, self)
        if session.session_id.endswith("-review"):
            return AgentState(status="completed",
                              logs="REVIEW: APPROVE\nlooks good")
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs="")
        if len(self.prompts) == 1:
            return AgentState(status="completed", logs="plan text")
        return AgentState(status="completed", logs="done")

    def cancel(self, session: SessionInfo) -> None:
        self.cancelled.append(session)


# --------------------------------------------------------------------------
# lock helpers
# --------------------------------------------------------------------------


def test_writer_lock_path_and_read_payload_variants(tmp_path):
    project = tmp_path / "proj"
    assert writer_lock_path(project) == project / ".tether" / "tether.lock"
    lock = writer_lock_path(project)
    assert _read_lock_payload(lock) is None
    lock.parent.mkdir(parents=True)
    lock.write_text("  \n", encoding="utf-8")
    assert _read_lock_payload(lock) is None

    lock.write_text(json.dumps({"session_id": "s1", "pid": 42,
                                "created_at": 123.5}), encoding="utf-8")
    assert _read_lock_payload(lock) == {
        "session_id": "s1", "pid": 42, "created_at": 123.5}

    lock.write_text("legacy-session", encoding="utf-8")
    assert _read_lock_payload(lock) == {
        "session_id": "legacy-session", "pid": None, "created_at": None}

    lock.write_text('{"broken json', encoding="utf-8")
    payload = _read_lock_payload(lock)
    assert payload["session_id"] == '{"broken json'
    assert payload["pid"] is None and payload["created_at"] is None

    lock.write_text(json.dumps({"session_id": "", "pid": 0,
                                "created_at": "not-a-number"}),
                    encoding="utf-8")
    payload = _read_lock_payload(lock)
    assert payload["pid"] is None and payload["created_at"] is None
    assert payload["session_id"].startswith("{")


def test_pid_alive_branches(monkeypatch):
    assert _pid_alive(None) is None
    assert _pid_alive(os.getpid()) is True

    monkeypatch.setattr(orch_mod.os, "name", "nt")
    assert _pid_alive(123) is None
    monkeypatch.setattr(orch_mod.os, "name", "posix")

    def raiser(exc):
        def _kill(pid, sig):
            raise exc
        return _kill

    monkeypatch.setattr(orch_mod.os, "kill",
                        raiser(ProcessLookupError("gone")))
    assert _pid_alive(123) is False
    monkeypatch.setattr(orch_mod.os, "kill",
                        raiser(PermissionError("other user")))
    assert _pid_alive(123) is True
    monkeypatch.setattr(orch_mod.os, "kill", raiser(OSError("weird")))
    assert _pid_alive(123) is None


def test_lock_age_seconds_prefers_created_at_clamps_and_falls_back(
        tmp_path, monkeypatch):
    now = 1000.0
    monkeypatch.setattr(orch_mod.time, "time", lambda: now)
    lock = tmp_path / "lock"
    assert _lock_age_seconds(lock, {"created_at": 900.0}) == 100.0
    assert _lock_age_seconds(lock, {"created_at": 2000.0}) == 0.0

    lock.write_text("legacy", encoding="utf-8")
    os.utime(lock, (950.0, 950.0))
    assert _lock_age_seconds(lock, {"created_at": None}) == 50.0
    missing = tmp_path / "missing"
    assert _lock_age_seconds(missing, {"created_at": None}) == 0.0


def test_fresh_lock_holder_live_dead_stale_and_boundary(tmp_path, monkeypatch):
    lock = tmp_path / "lock"
    assert fresh_lock_holder(lock) is None

    lock.write_text(json.dumps({"session_id": "live", "pid": 99,
                                "created_at": 900.0}), encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(orch_mod.time, "time", lambda: 1000.0)
    assert fresh_lock_holder(lock, stale_seconds=100) == "live"  # equal is fresh
    assert fresh_lock_holder(lock, stale_seconds=99) is None

    monkeypatch.setattr(orch_mod, "_pid_alive", lambda pid: False)
    assert fresh_lock_holder(lock, stale_seconds=1000) is None


def test_acquire_writer_lock_creates_contends_and_handles_stale(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    ok, holder = acquire_writer_lock(project, "first")
    assert (ok, holder) == (True, None)
    lock = writer_lock_path(project)
    stored = json.loads(lock.read_text(encoding="utf-8"))
    assert stored["session_id"] == "first"
    assert stored["pid"] == os.getpid()
    assert isinstance(stored["created_at"], float)
    original = lock.read_text(encoding="utf-8")

    ok, holder = acquire_writer_lock(project, "second")
    assert ok is False and holder == "first"
    assert lock.read_text(encoding="utf-8") == original

    # Dead-PID lock is taken over atomically and replaced.
    lock.write_text(json.dumps({"session_id": "dead", "pid": 2**30,
                                "created_at": time.time()}),
                    encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_pid_alive", lambda pid: False)
    ok, holder = acquire_writer_lock(project, "owner")
    assert (ok, holder) == (True, None)
    assert json.loads(lock.read_text(encoding="utf-8"))["session_id"] == "owner"


def test_acquire_writer_lock_exhaustion_and_create_error(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    lock = writer_lock_path(project)
    lock.parent.mkdir(parents=True)
    lock.write_text("old", encoding="utf-8")

    def always_exists(path, flags, mode):
        raise FileExistsError("busy")

    monkeypatch.setattr(orch_mod.os, "open", always_exists)
    monkeypatch.setattr(orch_mod, "_WRITER_LOCK_ATTEMPTS", 2)
    monkeypatch.setattr(orch_mod, "fresh_lock_holder",
                        lambda *a, **k: None)
    ok, holder = acquire_writer_lock(project, "contender")
    assert ok is False and holder == f"unknown holder at {lock}"

    monkeypatch.setattr(orch_mod, "fresh_lock_holder",
                        lambda *a, **k: "ghost")
    ok, holder = acquire_writer_lock(project, "contender")
    assert (ok, holder) == (False, "ghost")

    def denied(path, flags, mode):
        raise PermissionError("denied")

    monkeypatch.setattr(orch_mod.os, "open", denied)
    with pytest.raises(RuntimeError, match="Cannot create writer lock"):
        acquire_writer_lock(project, "contender")


def test_release_writer_lock_ownership_and_errors(tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    lock = writer_lock_path(project)
    lock.parent.mkdir(parents=True)
    lock.write_text(json.dumps({"session_id": "other", "pid": 1,
                                "created_at": time.time()}),
                    encoding="utf-8")
    with caplog.at_level("WARNING"):
        _release_writer_lock(project, "mine")
    assert lock.exists()
    assert "now held by other" in caplog.text

    lock.write_text(json.dumps({"session_id": "mine", "pid": 1,
                                "created_at": time.time()}),
                    encoding="utf-8")
    _release_writer_lock(project, "mine")
    assert not lock.exists()
    _release_writer_lock(project, "mine")  # missing is a quiet no-op

    lock.write_text("mine", encoding="utf-8")

    def fail_unlink(self, *args, **kwargs):
        raise OSError("read-only")

    caplog.clear()
    monkeypatch.setattr(orch_mod.Path, "unlink", fail_unlink)
    with caplog.at_level("WARNING"):
        _release_writer_lock(project, "mine")
    assert "Failed to remove writer lock" in caplog.text


def test_find_incomplete_sessions_classifies_and_excludes_current(tmp_path):
    assert find_incomplete_sessions(tmp_path, ".tether/sessions") == []
    root = tmp_path / ".tether" / "sessions"
    root.mkdir(parents=True)

    def mk(name, content):
        d = root / name
        d.mkdir()
        if content is not None:
            (d / "events.jsonl").write_text(content, encoding="utf-8")
        return d

    mk("a-missing", None)
    mk("b-blank", "\n \n")
    mk("c-badjson", "{not json\n")
    mk("d-other-last", '{"kind": "session_start"}\n{"kind": "tool"}\n')
    mk("e-complete", '{"kind": "session_start"}\n{"kind": "session_end"}\n')
    mk("f-current-abcdef12", '{"kind": "session_start"}\n')
    (root / "not-a-dir.txt").write_text("ignored", encoding="utf-8")

    found = find_incomplete_sessions(
        tmp_path, ".tether/sessions", exclude_session_id="abcdef123456")
    assert found == ["a-missing", "b-blank", "c-badjson", "d-other-last"]


# --------------------------------------------------------------------------
# credibility probe and git helper primitives
# --------------------------------------------------------------------------


def test_credibility_probe_success_parses_argv_pipes_stdin_and_clips(
        tmp_path, monkeypatch):
    seen = {}

    def fake_run(argv, **kwargs):
        seen["argv"] = argv
        seen.update(kwargs)
        return subprocess.CompletedProcess(argv, 0, b"x" * 300, b"err")

    monkeypatch.setattr(orch_mod.subprocess, "run", fake_run)
    ok, detail = _run_credibility_probe(
        'checker --flag "two words"', "response-body", tmp_path, 7)
    assert ok is True
    assert seen["argv"] == ["checker", "--flag", "two words"]
    assert seen["input"] == b"response-body"
    assert seen["cwd"] == str(tmp_path)
    assert seen["timeout"] == 7
    assert detail.startswith("x" * 100)
    assert "[truncated" in detail and detail.endswith("err")
    assert len(detail) < 400


def test_credibility_probe_empty_command_nonzero_and_exceptions(
        tmp_path, monkeypatch):
    assert _run_credibility_probe("   ", "r", tmp_path, 5) == (
        False, "empty credibility probe command")

    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 3, b"out", b"bad"))
    ok, detail = _run_credibility_probe("checker", "r", tmp_path, 5)
    assert ok is False and detail == "outbad"

    def timeout(argv, **kw):
        raise subprocess.TimeoutExpired(argv, 1)

    monkeypatch.setattr(orch_mod.subprocess, "run", timeout)
    ok, detail = _run_credibility_probe("checker", "r", tmp_path, 5)
    assert ok is False and "TimeoutExpired" in detail

    def oserror(argv, **kw):
        raise OSError("spawn failed")

    monkeypatch.setattr(orch_mod.subprocess, "run", oserror)
    ok, detail = _run_credibility_probe("checker", "r", tmp_path, 5)
    assert ok is False and "spawn failed" in detail


def test_git_patch_bytes_and_untracked_files_helpers(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo, {"f.txt": "one\n"})
    (repo / "f.txt").write_text("two\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")
    (repo / ".tether").mkdir()
    (repo / ".tether" / "x").write_text("hidden\n", encoding="utf-8")
    assert _git_patch_bytes(repo, base).startswith(b"diff --git")
    assert _git_untracked_files(repo) == ["new.txt"]

    def run_error(argv, **kw):
        raise OSError("no git")

    monkeypatch.setattr(orch_mod.subprocess, "run", run_error)
    assert _git_patch_bytes(repo, base) is None
    assert _git_untracked_files(repo) == []

    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", "err"))
    assert _git_patch_bytes(repo, base) is None
    assert _git_untracked_files(repo) == []


def test_hook_digest_core_hooks_path_file_hash_and_submodule_helpers(
        tmp_path, monkeypatch):
    hooks = tmp_path / "hooks"
    assert _hook_file_digests(hooks) == {}
    (hooks / "sub").mkdir(parents=True)
    hook = hooks / "sub" / "pre-commit"
    hook.write_bytes(b"#!/bin/sh\necho hi\n")
    expected = hashlib.sha256(b"#!/bin/sh\necho hi\n").hexdigest()
    assert _hook_file_digests(hooks) == {"sub/pre-commit": expected}

    assert _file_sha256(tmp_path / "missing") is None
    assert _file_sha256(hooks) is None  # directory
    assert _file_sha256(hook) == expected

    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 0, " hooks/x \n", ""))
    assert _core_hooks_path(tmp_path) == "hooks/x"
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 0, " \n", ""))
    assert _core_hooks_path(tmp_path) is None
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", "err"))
    assert _core_hooks_path(tmp_path) is None
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: (_ for _ in ()).throw(OSError("no git")))
    assert _core_hooks_path(tmp_path) is None

    lines = " abc123 sub/mod (heads/main)\n\n +def456 other (v1)\n badline\n"
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 0, lines, ""))
    assert _submodule_shas(tmp_path) == {"sub/mod": "abc123",
                                         "other": "def456"}
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, lines, ""))
    assert _submodule_shas(tmp_path) == {}
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: (_ for _ in ()).throw(OSError("no git")))
    assert _submodule_shas(tmp_path) == {}


def test_snapshot_hook_integrity_combines_all_sources(tmp_path, monkeypatch):
    gitdir = tmp_path / ".git"
    (gitdir / "hooks").mkdir(parents=True)
    (gitdir / "hooks" / "pre-commit").write_text("hook", encoding="utf-8")
    (gitdir / "config").write_text("[core]\n", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "myhooks")
    monkeypatch.setattr(orch_mod, "_submodule_shas",
                        lambda p: {"sub": "sha"})
    digests, hooks_path, extra, subs = _snapshot_hook_integrity(tmp_path)
    assert digests == {
        "pre-commit": hashlib.sha256(b"hook").hexdigest()}
    assert hooks_path == "myhooks"
    assert extra[".git/config"] == hashlib.sha256(b"[core]\n").hexdigest()
    assert extra[".git/info/exclude"] is None
    assert extra[".git/info/sparse-checkout"] is None
    assert subs == {"sub": "sha"}


# --------------------------------------------------------------------------
# mission summary, effective resolution, sandbox, change artifacts
# --------------------------------------------------------------------------


def test_mission_summary_renders_optional_sections_only_when_present():
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), Path("."))
    mission = _mission(name="Mission Name", goal="Do the thing",
                       context=["ctx one", "ctx two"],
                       constraints=["only x"])
    assert orch.mission_summary(mission) == (
        "# Mission: Mission Name\n"
        "Goal: Do the thing\n"
        "Context:\n- ctx one\n- ctx two\n"
        "Constraints:\n- only x"
    )
    plain = _mission(name="M", goal="G")
    assert orch.mission_summary(plain) == "# Mission: M\nGoal: G"


def test_effective_resolution_prefers_mission_over_config_and_falls_back():
    cfg = TetherConfig(
        max_attempts=7,
        verification_timeout_seconds=99,
        verification=VerificationSpec(
            commands=["cfg-cmd"],
            timeout_seconds=3,
            artifacts=["cfg*.txt"],
            assertions=[AssertionSpec(path="cfg.py", contains="c")],
            probes=[ProbeSpec(command="cfg-probe", contains="c")],
            mutation=MutationSpec(enabled=True, max_mutants=2),
            auto_probes=AutoProbesSpec(enabled=True, max_probes=2),
            clean_room=True,
            clean_room_copy=[".venv"],
        ),
    )
    orch = Orchestrator(_ScriptedAdapter(), cfg, Path("."))

    mission = _mission(
        recovery=RecoverySpec(max_attempts=2, strategy="reset_to_checkpoint"),
        verification=VerificationSpec(
            commands=["m-cmd"],
            timeout_seconds=5,
            artifacts=["m*.txt"],
            assertions=[AssertionSpec(path="m.py", contains="m")],
            probes=[ProbeSpec(command="m-probe", contains="m")],
            mutation=MutationSpec(enabled=True, max_mutants=4),
            auto_probes=AutoProbesSpec(enabled=True, max_probes=4),
            clean_room=False,
            clean_room_copy=["lib"],
        ),
    )
    assert orch._effective_max_attempts(mission) == 2
    assert orch._effective_recovery_strategy(mission) == "reset_to_checkpoint"
    assert orch._effective_verification_commands(mission) == ["m-cmd"]
    assert orch._effective_verification_timeout(mission) == 5
    assert orch._effective_verification_artifacts(mission) == ["m*.txt"]
    assert orch._effective_verification_assertions(mission)[0].path == "m.py"
    assert orch._effective_verification_probes(mission)[0].command == "m-probe"
    assert orch._effective_verification_mutation(mission).max_mutants == 4
    assert orch._effective_verification_auto_probes(mission).max_probes == 4
    assert orch._effective_verification_clean_room(mission) is False
    assert orch._effective_verification_clean_room_copy(mission) == ["lib"]

    fallback = _mission(verification=VerificationSpec())
    assert orch._effective_max_attempts(fallback) == 7
    assert orch._effective_recovery_strategy(fallback) == "cumulative"
    assert orch._effective_verification_commands(fallback) == ["cfg-cmd"]
    assert orch._effective_verification_timeout(fallback) == 99
    assert orch._effective_verification_artifacts(fallback) == ["cfg*.txt"]
    assert orch._effective_verification_assertions(fallback)[0].path == "cfg.py"
    assert orch._effective_verification_probes(fallback)[0].command == "cfg-probe"
    assert orch._effective_verification_mutation(fallback).max_mutants == 2
    assert orch._effective_verification_auto_probes(fallback).max_probes == 2
    assert orch._effective_verification_clean_room(fallback) is True
    assert orch._effective_verification_clean_room_copy(fallback) == [".venv"]

    # Hand-built mission objects without recovery/strategy keep legacy default.
    assert orch._effective_recovery_strategy(SimpleNamespace(recovery=None)) \
        == "cumulative"
    assert orch._effective_recovery_strategy(
        SimpleNamespace(recovery=object())) == "cumulative"


def test_sandbox_violations_reports_forbidden_and_outside_allowlist():
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), Path("."))
    mission = _mission(allowed_paths=["src/**"],
                       forbidden_paths=["src/secret.py"])
    violations = orch._sandbox_violations(
        mission, ["src/ok.py", "src/secret.py", "other.txt"])
    assert violations == [
        {"path": "src/secret.py", "rule": "forbidden_paths: src/secret.py"},
        {"path": "other.txt",
         "rule": "outside allowed_paths (allowed_paths: src/**)"},
    ]
    assert orch._sandbox_violations(mission, ["src/ok.py"]) == []
    assert orch._sandbox_violations(
        SimpleNamespace(allowed_paths=None, forbidden_paths=None),
        ["anything.txt"]) == []


def test_persist_change_artifact_git_writes_patch_and_untracked(tmp_path):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    (repo / "f.txt").write_text("changed\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")
    audit = _audit(tmp_path / "nonrepo")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), repo)
    orch._persist_change_artifact(
        audit, CheckpointInfo(is_git_repo=True, original_head=base), None)
    assert (audit.dir / "patch.diff").read_bytes().startswith(b"diff --git")
    assert (audit.dir / "untracked.txt").read_text(encoding="utf-8") == \
        "new.txt\n"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    capture = [e for e in events if e["kind"] == "change_capture"][-1]
    assert capture["patch_diff"] is True and capture["untracked_count"] == 1

    # Patch failure still records untracked evidence with patch_diff False.
    audit2 = AuditTrail(tmp_path / "nonrepo", ".tether/sessions", "m",
                        "sess2")
    orch_mod._git_patch_bytes_orig = orch_mod._git_patch_bytes
    try:
        orch_mod._git_patch_bytes = lambda project, base: None
        orch._persist_change_artifact(
            audit2, CheckpointInfo(is_git_repo=True, original_head=base), None)
    finally:
        orch_mod._git_patch_bytes = orch_mod._git_patch_bytes_orig
    assert not (audit2.dir / "patch.diff").exists()
    assert (audit2.dir / "untracked.txt").exists()
    events2 = [json.loads(line) for line in
               (audit2.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    capture2 = [e for e in events2 if e["kind"] == "change_capture"][-1]
    assert capture2["patch_diff"] is False


def test_persist_change_artifact_non_git_manifest_diff_and_errors(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "a.txt").write_text("one\n", encoding="utf-8")
    before = snapshot_manifest(project)
    (project / "a.txt").write_text("two\n", encoding="utf-8")
    (project / "b.txt").write_text("new\n", encoding="utf-8")
    audit = _audit(tmp_path / "nonrepo")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), project)
    orch._persist_change_artifact(audit, CheckpointInfo(), before)
    payload = json.loads((audit.dir / "manifest_diff.json").read_text(
        encoding="utf-8"))
    assert payload["added"] == ["b.txt"]
    assert payload["modified"] == ["a.txt"]
    assert payload["deleted"] == []
    assert set(payload["before"]) == {"a.txt"}
    assert set(payload["after"]) == {"a.txt", "b.txt"}
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    assert any(e["kind"] == "change_capture" and e["manifest_diff"] is True
               for e in events)

    # None manifest_before is a quiet no-op.
    audit2 = AuditTrail(tmp_path / "nonrepo", ".tether/sessions", "m",
                        "sess3")
    orch._persist_change_artifact(audit2, CheckpointInfo(), None)
    assert not (audit2.dir / "manifest_diff.json").exists()
    assert not (audit2.dir / "events.jsonl").exists()

    # Snapshot OSError is swallowed.
    monkeypatch.setattr(orch_mod, "snapshot_manifest",
                        lambda p: (_ for _ in ()).throw(OSError("boom")))
    orch._persist_change_artifact(audit2, CheckpointInfo(), before)
    assert not (audit2.dir / "manifest_diff.json").exists()


def test_git_state_violations_reports_head_and_ref_drift(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    _git_repo(repo)
    cp = create_checkpoint(repo, "sess")
    assert cp.original_head
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), repo,
                        session_id="sess")
    assert orch._git_state_violations(cp) == []

    _gb(repo, "commit", "-q", "--allow-empty", "-m", "move")
    moved = head_sha(repo)
    violations = orch._git_state_violations(cp)
    assert len(violations) == 1
    assert "HEAD drifted" in violations[0]
    assert cp.original_head[:12] in violations[0]
    assert moved[:12] in violations[0]

    _gb(repo, "update-ref", "refs/tether/checkpoint/sess", moved)
    violations = orch._git_state_violations(cp)
    assert len(violations) == 2
    assert any("session checkpoint ref" in v and "moved off" in v
               for v in violations)

    _gb(repo, "reset", "--hard", cp.original_head)
    _gb(repo, "update-ref", "-d", "refs/tether/checkpoint/sess")
    violations = orch._git_state_violations(cp)
    assert len(violations) == 1
    assert "no longer resolves" in violations[0]
    assert cp.original_head[:12] in violations[0]

    monkeypatch.setattr(orch_mod, "head_sha",
                        lambda p: (_ for _ in ()).throw(OSError("no git")))
    monkeypatch.setattr(orch_mod.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no git")))
    violations = orch._git_state_violations(cp)
    assert any("<unresolvable>" in v for v in violations)
    assert any("no longer resolves" in v for v in violations)


def test_hook_integrity_violations_detects_hook_metadata_and_submodule_drift(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    hooks = project / ".git" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "a.sh").write_text("original", encoding="utf-8")
    (hooks / "old.sh").write_text("old", encoding="utf-8")
    config = project / ".git" / "config"
    config.write_text("[core]\n", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "base-hooks")
    monkeypatch.setattr(orch_mod, "_submodule_shas", lambda p: {"sub": "s1"})

    baseline = (
        {"a.sh": hashlib.sha256(b"original").hexdigest(),
         "old.sh": hashlib.sha256(b"old").hexdigest()},
        "base-hooks",
        {".git/config": _file_sha256(config),
         ".git/info/exclude": None,
         ".git/info/sparse-checkout": None},
        {"sub": "s1"},
    )
    (hooks / "a.sh").write_text("modified", encoding="utf-8")
    (hooks / "old.sh").unlink()
    (hooks / "new.sh").write_text("planted", encoding="utf-8")
    config.write_text("[core]\nchanged\n", encoding="utf-8")
    info = project / ".git" / "info"
    info.mkdir()
    (info / "exclude").write_text("secret\n", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "new-hooks")
    monkeypatch.setattr(orch_mod, "_submodule_shas",
                        lambda p: {"sub": "s2", "extra": "s3"})

    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), project,
                        session_id="sess")
    violations = orch._hook_integrity_violations(baseline, label="sib")
    assert all(v.startswith("sib: ") for v in violations)
    assert any("new git hook planted" in v and ".git/hooks/new.sh" in v
               for v in violations)
    assert any("existing git hook deleted" in v
               and ".git/hooks/old.sh" in v for v in violations)
    assert any("existing git hook modified" in v
               and ".git/hooks/a.sh" in v for v in violations)
    assert any("core.hooksPath moved from 'base-hooks' at mission start "
               "to 'new-hooks'" in v for v in violations)
    assert any("git metadata drift: .git/config changed" in v
               for v in violations)
    assert any("git metadata drift: .git/info/exclude changed" in v
               for v in violations)
    assert any("submodule pointer drift: sub changed" in v
               for v in violations)
    assert any("submodule pointer drift: extra changed" in v
               for v in violations)
    assert orch._hook_integrity_violations(None) == []


def test_hook_integrity_unset_to_set_repo_selection_and_clean_baseline(
        tmp_path, monkeypatch):
    other = tmp_path / "other"
    (other / ".git" / "hooks").mkdir(parents=True)
    (other / ".git" / "hooks" / "planted").write_text("x", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "hooks-dir")
    monkeypatch.setattr(orch_mod, "_submodule_shas", lambda p: {})
    baseline = ({}, None, {}, {})
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), tmp_path,
                        session_id="sess")
    violations = orch._hook_integrity_violations(
        baseline, repo=other, label="other")
    assert any("other: new git hook planted during the session: "
               ".git/hooks/planted" in v for v in violations)
    assert any("other: git hooks redirect detected: core.hooksPath was "
               "unset at mission start and is now set to 'hooks-dir'" in v
               for v in violations)

    # If the actual repo looks identical to the baseline, there is no drift.
    clean = tmp_path / "clean"
    clean.mkdir()
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: None)
    clean_baseline = ({}, None, {
        ".git/config": None, ".git/info/exclude": None,
        ".git/info/sparse-checkout": None}, {})
    assert orch._hook_integrity_violations(
        clean_baseline, repo=clean) == []


def test_snapshot_sibling_baseline_filters_and_handles_errors(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    sib_head = _git_repo(tmp_path / "sib1")
    (tmp_path / "notgit").mkdir()
    mission = _mission(verification=VerificationSpec(
        clean_room_copy=["../sib1", "../sib1/", "../notgit", "sib1",
                         "../a/b", "..", ".", "../missing"]))
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), main)
    assert orch._snapshot_sibling_baseline(mission) == {
        "../sib1": sib_head, "../sib1/": sib_head}

    monkeypatch.setattr(orch_mod.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    assert orch._snapshot_sibling_baseline(mission) == {}


def test_sibling_state_violations_matching_drift_and_errors(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    base = _git_repo(tmp_path / "sib")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(), main)
    assert orch._sibling_state_violations(None) == []
    assert orch._sibling_state_violations({}) == []
    assert orch._sibling_state_violations({"../sib": base}) == []

    _gb(tmp_path / "sib", "commit", "-q", "--allow-empty", "-m", "advance")
    moved = head_sha(tmp_path / "sib")
    violations = orch._sibling_state_violations({"../sib": base})
    assert len(violations) == 1
    assert "sibling ../sib HEAD drifted" in violations[0]
    assert base[:12] in violations[0] and moved[:12] in violations[0]

    violations = orch._sibling_state_violations(
        {"../missing": "abcdef1234567890"})
    assert len(violations) == 1
    assert "<unresolvable>" in violations[0]

    monkeypatch.setattr(orch_mod.subprocess, "run",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    violations = orch._sibling_state_violations({"../sib": base})
    assert len(violations) == 1 and "<unresolvable>" in violations[0]


# --------------------------------------------------------------------------
# gate and capture, attempt patches, forensic context, workspace mutators
# --------------------------------------------------------------------------


def _orch(project: Path, *, config: TetherConfig | None = None,
          session_id: str = "sess12345678", reviewer=None) -> Orchestrator:
    return Orchestrator(
        _ScriptedAdapter(),
        config or TetherConfig(audit_dir=".tether/sessions"),
        project, session_id=session_id, reviewer=reviewer)


def test_gate_and_capture_git_captures_changes_and_dry_run_is_read_only(
        tmp_path):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    orch = _orch(repo)
    (repo / "f.txt").write_text("changed\n", encoding="utf-8")
    (repo / "new.txt").write_text("new\n", encoding="utf-8")
    audit = _audit(repo, orch.session_id)
    changed = orch._gate_and_capture(
        audit, _mission(), cp, None, dry_run=False)
    assert changed == ["f.txt", "new.txt"]
    assert (audit.dir / "patch.diff").read_bytes().startswith(b"diff --git")
    assert (audit.dir / "untracked.txt").read_text(encoding="utf-8") == \
        "new.txt\n"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    kinds = [e["kind"] for e in events]
    assert "changed_files" in kinds and "change_capture" in kinds
    assert "workspace_changed" in kinds
    changed_event = [e for e in events if e["kind"] == "changed_files"][-1]
    assert changed_event["files"] == ["f.txt", "new.txt"]

    audit2 = AuditTrail(repo, ".tether/sessions", "m", "dryrun01")
    changed2 = orch._gate_and_capture(
        audit2, _mission(), cp, None, dry_run=True)
    assert changed2 == ["f.txt", "new.txt"]
    assert not (audit2.dir / "patch.diff").exists()
    assert not (audit2.dir / "untracked.txt").exists()
    events2 = [json.loads(line) for line in
               (audit2.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert [e["kind"] for e in events2] == ["changed_files"]


def test_gate_and_capture_non_git_manifest_and_enforce_mode(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "a.txt").write_text("one\n", encoding="utf-8")
    before = snapshot_manifest(project)
    (project / "a.txt").write_text("two\n", encoding="utf-8")
    (project / "b.txt").write_text("new\n", encoding="utf-8")
    orch = _orch(project)
    audit = _audit(project, orch.session_id)
    changed = orch._gate_and_capture(
        audit, _mission(), CheckpointInfo(), before, dry_run=False)
    assert changed == ["a.txt", "b.txt"]
    assert (audit.dir / "manifest_diff.json").exists()

    # Git repo in enforce mode unions manifest-only writes (gitignored file).
    repo = tmp_path / "repo"
    base = _git_repo(repo, {"f.txt": "orig\n", ".gitignore": "*.log\n"})
    before_git = snapshot_manifest(repo)
    (repo / "hidden.log").write_text("hidden\n", encoding="utf-8")
    orch_git = _orch(repo, config=TetherConfig(
        audit_dir=".tether/sessions", sandbox_mode="enforce"))
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    audit_git = _audit(repo, orch_git.session_id)
    changed_git = orch_git._gate_and_capture(
        audit_git, _mission(), cp, before_git, dry_run=False)
    assert changed_git == ["hidden.log"]


def test_gate_and_capture_sandbox_violation_warn_and_events(
        tmp_path, caplog):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    orch = _orch(repo)
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    audit = _audit(repo, orch.session_id)
    (repo / "bad.txt").write_text("x\n", encoding="utf-8")
    mission = _mission(allowed_paths=["ok.py"])
    with caplog.at_level("WARNING"):
        with pytest.raises(_SandboxViolationError) as excinfo:
            orch._gate_and_capture(audit, mission, cp, None, dry_run=False)
    assert excinfo.value.violations == [{
        "path": "bad.txt",
        "rule": "outside allowed_paths (allowed_paths: ok.py)"}]
    assert "sandbox_mode is 'warn'" in caplog.text
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    assert any(e["kind"] == "sandbox_violations"
               and e["violations"] == excinfo.value.violations
               for e in events)


def test_gate_and_capture_workspace_repos_union_and_persist(tmp_path,
                                                            monkeypatch):
    root = tmp_path
    main = root / "main"
    main_base = _git_repo(main, {"main.txt": "orig\n"})
    sib = root / "sib"
    sib_base = _git_repo(sib, {"sib.txt": "orig\n"})
    (main / "main.txt").write_text("changed\n", encoding="utf-8")
    (main / "main_new.txt").write_text("new\n", encoding="utf-8")
    (sib / "sib.txt").write_text("changed\n", encoding="utf-8")
    (sib / "sib_new.py").write_text("print(1)\n", encoding="utf-8")
    mission = _mission(workspace_repos=["../sib"])
    orch = _orch(main)
    cp = CheckpointInfo(is_git_repo=True, original_head=main_base,
                        workspace_heads={str(sib.resolve()): sib_base})
    audit = _audit(main, orch.session_id)
    changed = orch._gate_and_capture(
        audit, mission, cp, None, dry_run=False)
    assert changed == sorted([
        "main.txt", "main_new.txt", "sib/sib.txt", "sib/sib_new.py"])
    assert (audit.dir / "patch_sib.diff").read_bytes().startswith(
        b"diff --git")
    assert (audit.dir / "untracked_sib.txt").read_text(
        encoding="utf-8") == "sib_new.py\n"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    ws_event = [e for e in events if e["kind"] == "workspace_changed"][-1]
    assert ws_event[str(sib.resolve())] == ["sib.txt", "sib_new.py"]

    # Missing workspace_heads falls back to diffing against each sibling HEAD.
    cp_fallback = CheckpointInfo(is_git_repo=True,
                                 original_head=main_base)
    audit2 = AuditTrail(main, ".tether/sessions", "m", "fallback01")
    assert orch._gate_and_capture(
        audit2, mission, cp_fallback, None, dry_run=False) == changed

    # Resolver failure is tolerated and leaves primary changes intact.
    import tether.git_safety as git_safety
    monkeypatch.setattr(
        git_safety, "resolve_workspace_repos",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad repos")))
    audit3 = AuditTrail(main, ".tether/sessions", "m", "resolver01")
    assert orch._gate_and_capture(
        audit3, mission, cp, None, dry_run=False) == [
        "main.txt", "main_new.txt"]


def test_gate_and_capture_git_state_guard_aggregates_all_drift_sources(
        tmp_path, monkeypatch):
    root = tmp_path
    main = root / "main"
    base = _git_repo(main)
    (root / "sib").mkdir()
    mission = _mission(git_state_guard=True, workspace_repos=["../sib"])
    orch = _orch(main)
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    audit = _audit(main, orch.session_id)

    monkeypatch.setattr(Orchestrator, "_git_state_violations",
                        lambda self, checkpoint: ["head-drift"])
    seen_hooks = []

    def fake_hook_integrity(self, baseline, repo=None, label=""):
        seen_hooks.append((baseline, repo, label))
        return [f"hook:{label or 'primary'}"]

    monkeypatch.setattr(Orchestrator, "_hook_integrity_violations",
                        fake_hook_integrity)
    monkeypatch.setattr(Orchestrator, "_sibling_state_violations",
                        lambda self, baseline: ["sib-drift"])
    hook_baseline = {
        str(main.resolve()): ("primary-base",),
        str((root / "sib").resolve()): ("sib-base",),
    }
    with pytest.raises(_GitStateViolationError) as excinfo:
        orch._gate_and_capture(
            audit, mission, cp, None, dry_run=False,
            hook_baseline=hook_baseline,
            sibling_baseline={"../sib": "abc"})
    assert excinfo.value.violations == [
        "head-drift", "hook:primary", "hook:sib", "sib-drift"]
    assert len(seen_hooks) == 2
    assert seen_hooks[0][0] == ("primary-base",)
    assert seen_hooks[1][0] == ("sib-base",)
    assert seen_hooks[1][2] == "sib"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    git_events = [e for e in events if e["kind"] == "git_state_violations"]
    assert git_events and git_events[-1]["violations"] == \
        excinfo.value.violations
    assert not any(e["kind"] == "sandbox_violations" for e in events)


def test_gate_git_state_guard_inert_when_disabled_dry_run_or_non_git(
        tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    orch = _orch(repo)

    def fail_if_called(*a, **k):
        raise AssertionError("guard should be inert")

    monkeypatch.setattr(Orchestrator, "_git_state_violations", fail_if_called)
    monkeypatch.setattr(Orchestrator, "_hook_integrity_violations",
                        fail_if_called)
    monkeypatch.setattr(Orchestrator, "_sibling_state_violations",
                        fail_if_called)

    for idx, (mission, checkpoint, dry) in enumerate([
        (_mission(git_state_guard=None), cp, False),
        (_mission(git_state_guard=True), cp, True),
        (_mission(git_state_guard=True),
         CheckpointInfo(is_git_repo=False), False),
        (_mission(git_state_guard=True),
         CheckpointInfo(is_git_repo=True, original_head=None), False),
    ]):
        audit = AuditTrail(repo, ".tether/sessions", "m",
                           f"inert{idx:04d}x")
        orch._gate_and_capture(audit, mission, checkpoint, None, dry_run=dry)


def test_save_attempt_patch_git_non_git_and_failures(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    cp = CheckpointInfo(is_git_repo=True, original_head=base)
    orch = _orch(repo)
    (repo / "f.txt").write_text("changed\n", encoding="utf-8")
    audit = _audit(repo, orch.session_id)
    orch._save_attempt_patch(audit, cp, 2)
    patch = audit.dir / "verification" / "attempt-02.patch"
    assert patch.read_bytes().startswith(b"diff --git")

    audit_ng = AuditTrail(repo, ".tether/sessions", "m", "nongit01")
    orch._save_attempt_patch(audit_ng, CheckpointInfo(), 1)
    assert not (audit_ng.dir / "verification" / "attempt-01.patch").exists()

    monkeypatch.setattr(orch_mod, "_git_patch_bytes", lambda *a: None)
    audit_none = AuditTrail(repo, ".tether/sessions", "m", "none01")
    orch._save_attempt_patch(audit_none, cp, 3)
    assert not (audit_none.dir / "verification" / "attempt-03.patch").exists()

    def boom(self, data):
        raise OSError("disk full")

    monkeypatch.setattr(orch_mod, "_git_patch_bytes",
                        lambda *a: b"diff --git x")
    monkeypatch.setattr(orch_mod.Path, "write_bytes", boom)
    audit_err = AuditTrail(repo, ".tether/sessions", "m", "err01")
    orch._save_attempt_patch(audit_err, cp, 4)  # swallowed


def test_forensic_context_git_non_git_previous_and_clipping(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    audit = _audit(project)
    orch = _orch(project)
    cp_git = CheckpointInfo(is_git_repo=True, original_head="abc")
    (audit.dir / "patch.diff").write_text("DIFF-CONTENT\n", encoding="utf-8")
    text = orch._forensic_context(audit, cp_git, ["a.py", "b.py"], None)
    assert text.startswith("--- Forensic context ---")
    assert "Changed files:\n- a.py\n- b.py" in text
    assert "Changed files at previous attempt" not in text
    assert "Latest change artifact (patch.diff):\nDIFF-CONTENT" in text

    empty = orch._forensic_context(audit, cp_git, [], ["old.py"])
    assert "Changed files:\n- (none)" in empty
    assert "Changed files at previous attempt:\n- old.py" in empty

    cp_ng = CheckpointInfo(is_git_repo=False)
    assert "Latest change artifact" not in orch._forensic_context(
        audit, cp_ng, ["x"], None)
    (audit.dir / "manifest_diff.json").write_text(
        "MANIFEST-CONTENT\n", encoding="utf-8")
    assert "Latest change artifact (manifest_diff.json):\nMANIFEST-CONTENT" \
        in orch._forensic_context(audit, cp_ng, ["x"], None)
    (audit.dir / "patch.diff").write_text("x" * 5000, encoding="utf-8")
    clipped = orch._forensic_context(audit, cp_git, ["x"], None)
    assert "truncated" in clipped and len(clipped) < 4800


def test_drop_workspace_prefix_duplicates_rules(tmp_path):
    main = tmp_path / "main"
    (main / "scripts").mkdir(parents=True)
    (main / "scripts" / "a.py").write_text("x", encoding="utf-8")
    (main / "local.py").write_text("x", encoding="utf-8")
    sib = tmp_path / "tether"
    (sib / "scripts").mkdir(parents=True)
    (sib / "scripts" / "b.py").write_text("x", encoding="utf-8")
    orch = _orch(main)
    targets = [
        "scripts/a.py",
        "tether/scripts/a.py",
        "tether/scripts/b.py",
        "tether/scripts/missing.py",
        "other/thing.py",
        "local.py",
    ]
    assert orch._drop_workspace_prefix_duplicates(targets, ["../tether"]) == [
        "scripts/a.py",
        "../tether/scripts/b.py",
        "tether/scripts/missing.py",
        "other/thing.py",
        "local.py",
    ]
    assert orch._drop_workspace_prefix_duplicates(targets, []) == [
        "scripts/a.py",
        "../tether/scripts/b.py".replace("../tether/", "tether/"),
        "tether/scripts/missing.py",
        "other/thing.py",
        "local.py",
    ]
    assert orch._drop_workspace_prefix_duplicates([], ["../tether"]) == []


def test_mutation_targets_filtering_baseline_fallback_and_workspace(
        tmp_path, caplog):
    main = tmp_path / "main"
    (main / "pkg").mkdir(parents=True)
    (main / "pkg" / "d.py").write_text("x", encoding="utf-8")
    (main / "scripts").mkdir()
    (main / "scripts" / "a.py").write_text("x", encoding="utf-8")
    sib = tmp_path / "tether"
    (sib / "scripts").mkdir(parents=True)
    (sib / "scripts" / "b.py").write_text("x", encoding="utf-8")
    orch = _orch(main)

    mission = _mission(allowed_paths=["a.py", "pkg/**", "forbid/**"],
                       forbidden_paths=["forbid/**"])
    changed = ["z.py", "b.txt", ".tether/c.py", "pkg/d.py",
               "forbid/e.py", "a.py", "src/x.py"]
    assert orch._mutation_targets(mission, changed) == ["a.py", "pkg/d.py"]

    spec = MutationSpec(enabled=True,
                        baseline_targets=["z.py", "a.txt", ".tether/x.py"])
    base_mission = _mission()
    with caplog.at_level("WARNING"):
        assert orch._mutation_targets(base_mission, ["readme.md"], spec) == \
            ["z.py"]
    assert "fall back to baseline_targets" in caplog.text
    assert orch._mutation_targets(
        base_mission, ["pkg/d.py"], spec) == ["pkg/d.py"]
    empty_spec = MutationSpec(enabled=True,
                              baseline_targets=["a.txt", ".tether/b.py"])
    assert orch._mutation_targets(
        base_mission, ["readme.md"], empty_spec) == []

    ws_mission = _mission(workspace_repos=["../tether"])
    assert orch._mutation_targets(ws_mission, [
        "scripts/a.py", "tether/scripts/a.py", "tether/scripts/b.py",
    ]) == ["scripts/a.py", "../tether/scripts/b.py"]


def test_run_mutation_check_builds_suite_persists_and_logs(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "calc.py").write_text("x = 1\n", encoding="utf-8")
    audit = _audit(project)
    orch = _orch(project)
    mission = _mission(verification=VerificationSpec(
        commands=["vcmd"],
        assertions=[AssertionSpec(path="calc.py", contains="x")],
        probes=[ProbeSpec(command="pcmd", contains="ok")],
    ))
    spec = MutationSpec(enabled=True, fail_below=0.5)
    captured = {}
    calls = []

    def fake_run_mutation(spec_arg, targets, target, run_suite,
                          timeout_seconds=600, collect_results=None,
                          **kwargs):
        captured.update(spec=spec_arg, targets=list(targets),
                        target=target, timeout=timeout_seconds)
        captured["suite"] = run_suite()
        collect_results.extend([
            MutantResult(file="calc.py", operator="flip_bool",
                         site="1:0", status="killed"),
            MutantResult(file="calc.py", operator="arithmetic",
                         site="2:0", status="survived"),
        ])
        return MutationSummary(total=2, killed=1, survived=1, kill_rate=0.5)

    def fake_verify(commands, target, timeout_seconds=600, dry_run=False):
        calls.append(("verify", list(commands), target, timeout_seconds))
        return [VerificationResult(command="vcmd", passed=True, exit_code=0)]

    def fake_assert(specs, target):
        calls.append(("assert", [s.path for s in specs], target))
        return [AssertionResult(path="calc.py", passed=True)]

    def fake_probes(specs, target, timeout_seconds=600, dry_run=False):
        calls.append(("probe", [s.command for s in specs], target,
                      timeout_seconds))
        return [ProbeResult(command="pcmd", passed=True)]

    monkeypatch.setattr(orch_mod, "run_mutation_testing", fake_run_mutation)
    monkeypatch.setattr(orch_mod, "run_verification", fake_verify)
    monkeypatch.setattr(orch_mod, "check_assertions", fake_assert)
    monkeypatch.setattr(orch_mod, "run_probes", fake_probes)

    summary, mutants = orch._run_mutation_check(
        audit, mission, spec, ["calc.py"], 17, project_dir=project)
    assert captured["targets"] == ["calc.py"]
    assert captured["target"] == project
    assert captured["timeout"] == 17
    assert captured["suite"] == (True, "")
    assert calls == [
        ("verify", ["vcmd"], project, 17),
        ("assert", ["calc.py"], project),
        ("probe", ["pcmd"], project, 17),
    ]
    assert summary.target_source == "changed"
    assert [m.status for m in mutants] == ["killed", "survived"]
    payload = json.loads((audit.dir / "verification" / "mutation.json")
                         .read_text(encoding="utf-8"))
    assert [p["status"] for p in payload] == ["killed", "survived"]
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    event = [e for e in events if e["kind"] == "mutation"][-1]
    assert event["enabled"] is True
    assert event["targets"] == ["calc.py"]
    assert event["target_source"] == "changed"
    assert event["fail_below"] == 0.5
    assert event["survived_operators"] == ["arithmetic"]


def test_run_mutation_check_baseline_source_and_suite_failures(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project)
    mission = _mission(verification=VerificationSpec(
        commands=["vcmd"],
        assertions=[AssertionSpec(path="x.py")],
        probes=[ProbeSpec(command="pcmd")],
    ))
    spec = MutationSpec(enabled=True, baseline_targets=["fallback.py"])
    audit = _audit(project)

    def fake_run(spec_arg, targets, target, run_suite,
                 timeout_seconds=600, collect_results=None, **kwargs):
        run_suite()
        return MutationSummary(total=0)

    monkeypatch.setattr(orch_mod, "run_mutation_testing", fake_run)

    # Verification failure short-circuits assertion and probe tiers.
    calls = []
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: (
            calls.append("verify") or
            [VerificationResult(command="vcmd", passed=False, exit_code=1,
                                stderr="boom")]))
    monkeypatch.setattr(orch_mod, "check_assertions",
                        lambda *a: calls.append("assert") or [])
    monkeypatch.setattr(orch_mod, "run_probes",
                        lambda *a, **k: calls.append("probe") or [])
    summary, _ = orch._run_mutation_check(
        audit, mission, spec, ["notes.txt"], 3)
    assert summary.target_source == "baseline"
    assert calls == ["verify"]
    event = [json.loads(line) for line in
             (audit.dir / "events.jsonl").read_text(
                 encoding="utf-8").splitlines()][-1]
    assert event["targets"] == ["fallback.py"]
    assert event["target_source"] == "baseline"

    # Assertion failure short-circuits probe tier.
    calls.clear()
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: (
            calls.append("verify") or
            [VerificationResult(command="vcmd", passed=True, exit_code=0)]))
    monkeypatch.setattr(
        orch_mod, "check_assertions",
        lambda specs, target: (
            calls.append("assert") or
            [AssertionResult(path="x.py", passed=False, detail="nope")]))
    summary, _ = orch._run_mutation_check(
        audit, mission, spec, [], 3)
    assert calls == ["verify", "assert"]

    # Probe failure runs after green verification + assertions.
    calls.clear()
    monkeypatch.setattr(
        orch_mod, "check_assertions",
        lambda specs, target: (
            calls.append("assert") or
            [AssertionResult(path="x.py", passed=True)]))
    monkeypatch.setattr(
        orch_mod, "run_probes",
        lambda specs, target, **kw: (
            calls.append("probe") or
            [ProbeResult(command="pcmd", passed=False, detail="missing")]))
    summary, _ = orch._run_mutation_check(
        audit, mission, spec, [], 3)
    assert calls == ["verify", "assert", "probe"]


def test_synthesize_auto_probes_success_uses_reviewer_and_captured_artifacts(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    audit = _audit(project)
    (audit.dir / "patch.diff").write_text("DIFFTEXT", encoding="utf-8")
    (audit.dir / "untracked.txt").write_text("NEWFILE", encoding="utf-8")
    probe = ProbeSpec(command="true", contains="ok")
    parsed = {}

    def fake_parse(logs, max_probes):
        parsed.update(logs=logs, max_probes=max_probes)
        return [probe]

    monkeypatch.setattr(orch_mod, "parse_generated_probes", fake_parse)
    reviewer = _ScriptedAdapter(
        lambda prompt, session, adapter: AgentState(
            status="completed", logs="YAML-DOC"),
        name="reviewer-x")

    def handler(prompt, session, adapter):
        return AgentState(status="completed", logs="YAML-DOC")

    reviewer.handler = handler
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"),
        project, session_id="sess", reviewer=reviewer)
    mission = _mission(goal="GOAL-TEXT")
    specs, info = orch._synthesize_auto_probes(
        audit, mission, CheckpointInfo(is_git_repo=True),
        AutoProbesSpec(enabled=True, max_probes=3))
    assert specs == [probe]
    assert info == {
        "enabled": True,
        "adapter": "reviewer-x",
        "status": "synthesized",
        "count": 1,
        "probes": [probe.model_dump()],
    }
    assert parsed == {"logs": "YAML-DOC", "max_probes": 3}
    assert reviewer.started_with == [(str(project), "sess-auto-probes")]
    prompt = reviewer.prompts[0][1]
    assert "GOAL-TEXT" in prompt and "DIFFTEXT" in prompt
    assert "NEWFILE" in prompt and "3 probes" in prompt
    prompt_files = list((audit.dir / "prompts").glob("*-auto-probes.txt"))
    response_files = list((audit.dir / "responses").glob(
        "*-auto-probes.json"))
    assert prompt_files and prompt_files[-1].read_text(
        encoding="utf-8") == prompt
    assert response_files
    assert json.loads(response_files[-1].read_text(
        encoding="utf-8"))["logs"] == "YAML-DOC"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    event = [e for e in events if e["kind"] == "auto_probes"][-1]
    assert event["status"] == "synthesized"
    assert event["adapter"] == "reviewer-x"


def test_synthesize_auto_probes_resolves_named_adapter_and_non_git_artifact(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    audit = _audit(project)
    (audit.dir / "manifest_diff.json").write_text("MANIFEST-DATA",
                                                  encoding="utf-8")
    probe = ProbeSpec(command="true", contains="ok")
    monkeypatch.setattr(orch_mod, "parse_generated_probes",
                        lambda logs, max_probes: [probe])
    resolved = _ScriptedAdapter(name="gen")
    resolved.handler = lambda prompt, session, adapter: AgentState(
        status="completed", logs="yaml")
    seen = {}
    config = TetherConfig(audit_dir=".tether/sessions",
                          adapters={"custom": {"cmd": "x"}},
                          command_timeout_seconds=9)
    orch = Orchestrator(_ScriptedAdapter(), config, project, session_id="s")

    def fake_resolve(name, adapters, default_timeout=None):
        seen.update(name=name, adapters=adapters, default_timeout=default_timeout)
        return resolved

    monkeypatch.setattr(orch_mod, "resolve_adapter", fake_resolve)
    specs, info = orch._synthesize_auto_probes(
        audit, _mission(), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True, adapter="custom", max_probes=2))
    assert specs == [probe]
    assert info["adapter"] == "gen" and info["status"] == "synthesized"
    assert seen == {"name": "custom", "adapters": {"custom": {"cmd": "x"}},
                    "default_timeout": 9}
    prompt = resolved.prompts[0][1]
    assert "Captured change (manifest_diff.json):" in prompt
    assert "MANIFEST-DATA" in prompt
    assert "untracked" not in prompt


def test_synthesize_auto_probes_failure_modes_fail_safe(tmp_path,
                                                        monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess")

    # Unresolvable adapter.
    monkeypatch.setattr(orch_mod, "resolve_adapter",
                        lambda *a, **k: (_ for _ in ()).throw(
                            ValueError("unknown adapter")))
    audit1 = AuditTrail(project, ".tether/sessions", "m", "s1")
    specs, info = orch._synthesize_auto_probes(
        audit1, _mission(), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True, adapter="nope"))
    assert specs == []
    assert info["status"] == "failed"
    assert info["adapter"] == "nope"
    assert "failed to resolve" in info["reason"]
    events1 = [json.loads(line) for line in
               (audit1.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert events1[-1]["kind"] == "auto_probes"
    assert events1[-1]["status"] == "failed"

    # start_session / send interaction failure.
    broken = _ScriptedAdapter(name="broken")

    def raise_start(project_dir, session_id):
        raise RuntimeError("spawn failed")

    broken.start_session = raise_start
    orch_broken = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=broken)
    audit2 = AuditTrail(project, ".tether/sessions", "m", "s2")
    specs, info = orch_broken._synthesize_auto_probes(
        audit2, _mission(), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True))
    assert specs == [] and info["status"] == "failed"
    assert "synthesis send failed" in info["reason"]

    # Non-completed state.
    failed_reviewer = _ScriptedAdapter(name="failed")
    failed_reviewer.handler = lambda p, s, a: AgentState(
        status="failed", logs="nope")
    orch_failed = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=failed_reviewer)
    audit3 = AuditTrail(project, ".tether/sessions", "m", "s3")
    specs, info = orch_failed._synthesize_auto_probes(
        audit3, _mission(), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True))
    assert specs == [] and info["status"] == "failed"
    assert info["reason"] == "synthesis send returned failed"
    assert list((audit3.dir / "responses").glob("*-auto-probes.json"))

    # Malformed synthesis output.
    malformed = _ScriptedAdapter(name="malformed")
    malformed.handler = lambda p, s, a: AgentState(
        status="completed", logs="not yaml")
    orch_bad = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=malformed)
    audit4 = AuditTrail(project, ".tether/sessions", "m", "s4")
    specs, info = orch_bad._synthesize_auto_probes(
        audit4, _mission(), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True))
    assert specs == [] and info["status"] == "failed"
    assert "probe synthesis failed" in info["reason"]


# --------------------------------------------------------------------------
# reviewer consultation, review gate, auto rollback
# --------------------------------------------------------------------------


def test_consult_reviewer_transient_retry_and_credibility_probe(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    audit = _audit(project)
    replies = [
        AgentState(status="failed", error="rate_limit hit", logs="busy"),
        AgentState(status="completed",
                   logs="REVIEW: APPROVE\nlooks good"),
    ]
    adapter = _ScriptedAdapter(
        lambda prompt, session, a: replies.pop(0), name="rev-a")
    config = TetherConfig(
        audit_dir=".tether/sessions", command_timeout_seconds=7,
        retries=RetriesSpec(max_transient_retries=1,
                            transient_backoff_seconds=0))
    orch = Orchestrator(_ScriptedAdapter(), config, project,
                        session_id="sess", reviewer=adapter)
    outcome, state = orch._consult_reviewer(
        audit, ReviewSpec(enabled=True), adapter, "review", "PROMPT")
    assert outcome == {"verdict": "approve", "reason": "looks good"}
    assert state["status"] == "completed" and state["logs"].startswith(
        "REVIEW: APPROVE")
    assert adapter.started_with == [(str(project), "sess-review")]
    assert [p for _, p in adapter.prompts] == ["PROMPT", "PROMPT"]
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    retry = [e for e in events if e["kind"] == "transient_retry"]
    assert retry and retry[0]["step"] == "review"

    # Credibility probe gets the raw response, project dir and timeout.
    audit2 = AuditTrail(project, ".tether/sessions", "m", "cred")
    caller = _ScriptedAdapter(
        lambda p, s, a: AgentState(
            status="completed", logs="REVIEW: APPROVE\nfine"),
        name="rev-b")
    probe_calls = []

    def fake_probe(command, response, project_dir, timeout_seconds):
        probe_calls.append((command, response, project_dir, timeout_seconds))
        return (True, "probe detail")

    monkeypatch.setattr(orch_mod, "_run_credibility_probe", fake_probe)
    spec = ReviewSpec(enabled=True, credibility_probe="checker 'arg'")
    outcome, _ = orch._consult_reviewer(
        audit2, spec, caller, "review", "P")
    assert outcome["verdict"] == "approve"
    assert probe_calls == [("checker 'arg'", "REVIEW: APPROVE\nfine",
                            project, 7)]
    events2 = [json.loads(line) for line in
               (audit2.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    cred = [e for e in events2 if e["kind"] == "reviewer_credibility"]
    assert cred and cred[-1]["adapter"] == "rev-b"
    assert cred[-1]["ok"] is True and cred[-1]["detail"] == "probe detail"

    # Failed credibility probe forces request_changes fail-closed.
    audit3 = AuditTrail(project, ".tether/sessions", "m", "cred2")
    monkeypatch.setattr(orch_mod, "_run_credibility_probe",
                        lambda *a, **k: (False, "bad signature"))
    outcome, _ = orch._consult_reviewer(
        audit3, spec, caller, "review", "P")
    assert outcome == {"verdict": "request_changes",
                       "reason": REVIEWER_CREDIBILITY_FAILURE}
    events3 = [json.loads(line) for line in
               (audit3.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert [e for e in events3 if e["kind"] == "reviewer_credibility"][-1][
        "ok"] is False


def test_consult_reviewer_failure_paths_fail_safe(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    config = TetherConfig(audit_dir=".tether/sessions")
    orch = Orchestrator(_ScriptedAdapter(), config, project,
                        session_id="sess")
    audit = _audit(project)

    raising_send = _ScriptedAdapter(
        lambda p, s, a: (_ for _ in ()).throw(RuntimeError("agent boom")),
        name="raising")
    outcome, state = orch._consult_reviewer(
        audit, ReviewSpec(enabled=True), raising_send, "review", "P")
    assert outcome["verdict"] == "request_changes"
    assert "reviewer failed: RuntimeError('agent boom')" in outcome["reason"]
    assert state == {"status": "unavailable", "logs": ""}

    broken = _ScriptedAdapter(name="broken")

    def raise_start(project_dir, session_id):
        raise RuntimeError("spawn failed")

    broken.start_session = raise_start
    outcome, state = orch._consult_reviewer(
        audit, ReviewSpec(enabled=True), broken, "review", "P")
    assert outcome["verdict"] == "request_changes"
    assert "spawn failed" in outcome["reason"]
    assert state == {"status": "unavailable", "logs": ""}

    unparseable = _ScriptedAdapter(
        lambda p, s, a: AgentState(status="completed", logs="not a verdict"),
        name="unparseable")
    outcome, state = orch._consult_reviewer(
        audit, ReviewSpec(enabled=True), unparseable, "review", "P")
    assert outcome["verdict"] == "request_changes"
    assert "no valid review verdict" in outcome["reason"]
    assert state["logs"] == "not a verdict"


def _install_gate_consult(monkeypatch, outcomes=None):
    """Replace _consult_reviewer with a capture fake; returns call records."""
    calls = []
    queue = list(outcomes) if outcomes is not None else [
        {"verdict": "approve", "reason": "ok"}]

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        calls.append({
            "audit": audit, "review_spec": review_spec,
            "adapter": adapter, "label": label, "prompt": prompt,
        })
        outcome = queue.pop(0) if len(queue) > 1 else queue[0]
        state = {"status": "completed", "logs": outcome["verdict"]}
        return dict(outcome), state

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    return calls


def test_review_gate_single_prompt_untracked_evidence_and_persistence(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "notes.txt").write_text("NOTES-BODY", encoding="utf-8")
    audit = _audit(project)
    (audit.dir / "patch.diff").write_text("DIFF-EXCERPT", encoding="utf-8")
    (audit.dir / "untracked.txt").write_text(
        "notes.txt\nmissing.txt\n", encoding="utf-8")
    calls = _install_gate_consult(monkeypatch, [
        {"verdict": "approve", "reason": "looks solid"}])
    reviewer = _ScriptedAdapter(name="rev-x")
    orch = _orch(project, reviewer=reviewer)
    mission = _mission(goal="GOAL-X", review=ReviewSpec(
        enabled=True, required=True))
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    info = orch._run_review_gate(audit, mission, cp)
    assert info == {"enabled": True, "adapter": "rev-x",
                    "verdict": "approve", "reason": "looks solid"}
    assert len(calls) == 1 and calls[0]["label"] == "review"
    assert calls[0]["adapter"] is reviewer
    prompt = calls[0]["prompt"]
    assert "GOAL-X" in prompt
    assert "Captured change (patch.diff):\nDIFF-EXCERPT" in prompt
    assert "--- untracked: notes.txt ---\nNOTES-BODY" in prompt
    assert "adversarial code reviewer" in prompt
    assert "When no change was captured" in prompt
    assert "Verification evidence" not in prompt
    assert "sibling repositories" not in prompt
    prompt_files = list((audit.dir / "prompts").glob("*-review.txt"))
    assert prompt_files and prompt_files[-1].read_text(
        encoding="utf-8") == prompt
    response_files = list((audit.dir / "responses").glob("*-review.json"))
    assert response_files
    assert json.loads(response_files[-1].read_text(
        encoding="utf-8"))["logs"] == "approve"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    event = [e for e in events if e["kind"] == "review"][-1]
    assert event["verdict"] == "approve"
    assert event["adapter"] == "rev-x"

    # Evidence block and workspace scope appear when supplied.
    audit2 = AuditTrail(project, ".tether/sessions", "m", "evid")
    (audit2.dir / "patch.diff").write_text("DIFF", encoding="utf-8")
    mission2 = _mission(
        goal="G2",
        review=ReviewSpec(enabled=True),
        workspace_repos=["../QED", ".", "../VeriTrial"])
    info2 = orch._run_review_gate(
        audit2, mission2, cp, evidence="VERIFY-EVIDENCE-MARKER")
    prompt2 = calls[-1]["prompt"]
    assert "Verification evidence" in prompt2
    assert "VERIFY-EVIDENCE-MARKER" in prompt2
    assert "../QED, ../VeriTrial" in prompt2
    assert "git -C ../QED log" in prompt2 and "ls ../VeriTrial" in prompt2
    assert "SHELL commands spelled relatively" in prompt2
    assert info2["verdict"] == "approve"


def test_review_gate_full_context_budget_and_non_git_manifest(
        tmp_path, monkeypatch):
    project = tmp_path / "tether"
    project.mkdir()
    audit = _audit(project)
    long_diff = "HEAD" + "A" * 4000 + "MIDDLEMARKER" + "B" * 4000 + "TAIL"
    (audit.dir / "patch.diff").write_text(long_diff, encoding="utf-8")
    calls = _install_gate_consult(monkeypatch, [
        {"verdict": "approve", "reason": "ok"}])
    orch = _orch(project)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    full_mission = _mission(review=ReviewSpec(enabled=True, context="full"))
    orch._run_review_gate(audit, full_mission, cp)
    prompt_full = calls[-1]["prompt"]
    assert "MIDDLEMARKER" in prompt_full
    assert "Cite specific hunks or lines" in prompt_full

    audit2 = AuditTrail(project, ".tether/sessions", "m", "excerpt")
    (audit2.dir / "patch.diff").write_text(long_diff, encoding="utf-8")
    excerpt_mission = _mission(review=ReviewSpec(enabled=True))
    orch._run_review_gate(audit2, excerpt_mission, cp)
    prompt_excerpt = calls[-1]["prompt"]
    assert "HEAD" in prompt_excerpt and "TAIL" in prompt_excerpt
    assert "MIDDLEMARKER" not in prompt_excerpt
    assert "Cite specific hunks or lines" not in prompt_excerpt

    non_git_project = tmp_path / "nongit"
    non_git_project.mkdir()
    audit3 = _audit(non_git_project)
    (audit3.dir / "manifest_diff.json").write_text(
        "MANIFEST-DIFF-BODY", encoding="utf-8")
    cp_ng = CheckpointInfo(is_git_repo=False)
    orch._run_review_gate(audit3, _mission(
        review=ReviewSpec(enabled=True)), cp_ng)
    prompt_ng = calls[-1]["prompt"]
    assert "Captured change (manifest_diff.json):" in prompt_ng
    assert "MANIFEST-DIFF-BODY" in prompt_ng

    audit4 = AuditTrail(non_git_project, ".tether/sessions", "m", "empty")
    orch._run_review_gate(audit4, _mission(
        review=ReviewSpec(enabled=True)), cp_ng)
    assert "(no change captured)" in calls[-1]["prompt"]


def test_review_gate_workspace_sibling_patch_and_untracked_safety_budget(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    qed = tmp_path / "QED"
    qed.mkdir()
    (qed / "new.txt").write_text(
        "SIB-CONTENT-" + "Y" * 5000 + "SIBTAIL", encoding="utf-8")
    (qed / ".git").mkdir()
    (qed / ".git" / "config").write_text("GITSECRET", encoding="utf-8")
    (tmp_path / "escape.txt").write_text("ESCAPE-SECRET", encoding="utf-8")
    audit = _audit(main)
    (audit.dir / "patch.diff").write_text("PRIMARY-DIFF", encoding="utf-8")
    (audit.dir / "patch_QED.diff").write_text(
        "PATCH-QED-" + "P" * 10000 + "PATCHTAIL", encoding="utf-8")
    (audit.dir / "untracked_QED.txt").write_text(
        "new.txt\n../escape.txt\n.git/config\n/abs.txt\nmissing.txt\n",
        encoding="utf-8")
    calls = _install_gate_consult(monkeypatch, [
        {"verdict": "approve", "reason": "ok"}])
    orch = _orch(main)
    mission = _mission(
        review=ReviewSpec(enabled=True),
        workspace_repos=["../QED"])
    orch._run_review_gate(
        audit, mission, CheckpointInfo(is_git_repo=True,
                                       original_head="abc"))
    prompt = calls[-1]["prompt"]
    assert "PRIMARY-DIFF" in prompt
    assert "sibling patch: QED" in prompt
    assert "PATCH-QED-" in prompt and "PATCHTAIL" not in prompt
    assert "sibling untracked: QED/new.txt" in prompt
    assert "SIB-CONTENT-" in prompt and "SIBTAIL" not in prompt
    assert "ESCAPE-SECRET" not in prompt
    assert "GITSECRET" not in prompt
    assert "/abs.txt" not in prompt and "missing.txt" not in prompt


def test_review_gate_multi_reviewer_consensus_and_unresolved_reviewer(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")

    def run_case(reviewers, consensus, outcomes, adapters):
        valid = {n: adapters[n] for n in reviewers if n in adapters}

        def fake_resolve(name, registry, default_timeout=None):
            if name not in valid:
                raise ValueError("missing reviewer")
            return valid[name]

        monkeypatch.setattr(orch_mod, "resolve_adapter", fake_resolve)
        consult_calls = []

        def fake_consult(self, audit, review_spec, adapter, label, prompt):
            consult_calls.append((adapter.name, label))
            outcome = outcomes.pop(0)
            return dict(outcome), {"status": "completed", "logs": ""}

        monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
        audit = AuditTrail(project, ".tether/sessions", "m",
                           f"rv{len(consult_calls)}{time.time_ns()}")
        mission = _mission(review=ReviewSpec(
            enabled=True, reviewers=list(reviewers),
            consensus=consensus))
        info = orch._run_review_gate(audit, mission, cp)
        return info, audit, consult_calls

    adapters = {n: _ScriptedAdapter(name=n) for n in ("a", "b", "c")}
    info, audit, consults = run_case(
        ["a", "b"], "all",
        [{"verdict": "approve", "reason": "ok"},
         {"verdict": "approve", "reason": "ok"}], adapters)
    assert info["verdict"] == "approve"
    assert info["reason"] == "2/2 reviewers approved (consensus: all)"
    assert info["adapter"] == "a,b"
    assert [r["adapter"] for r in info["reviewers"]] == ["a", "b"]
    assert consults == [("a", "review-a"), ("b", "review-b")]
    assert list((audit.dir / "responses").glob("*-review-a.json"))
    assert list((audit.dir / "responses").glob("*-review-b.json"))
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    assert [e for e in events if e["kind"] == "review"][-1]["reviewers"] == \
        info["reviewers"]

    info, _, _ = run_case(
        ["a", "b", "c"], "majority",
        [{"verdict": "approve", "reason": "ok"},
         {"verdict": "request_changes", "reason": "bad b"},
         {"verdict": "approve", "reason": "ok"}], adapters)
    assert info["verdict"] == "approve"
    assert info["reason"] == "2/3 reviewers approved (consensus: majority)"
    assert info["consensus"] == "majority"

    info, _, _ = run_case(
        ["a", "b"], "majority",
        [{"verdict": "approve", "reason": "ok"},
         {"verdict": "request_changes", "reason": ""}], adapters)
    assert info["verdict"] == "request_changes"
    assert info["reason"] == \
        "consensus not met: 1/2 approvals (policy: majority)"

    info, audit, consults = run_case(
        ["a", "ghost", "b"], "all",
        [{"verdict": "approve", "reason": "ok"},
         {"verdict": "approve", "reason": "ok"}], adapters)
    # Ghost never reaches _consult_reviewer, so outcomes are consumed only
    # for the two resolved reviewers a and b.
    assert [r["adapter"] for r in info["reviewers"]] == ["a", "ghost", "b"]
    assert info["adapter"] == "a,b"
    assert info["verdict"] == "request_changes"
    assert info["reason"] == "reviewer failed: ValueError('missing reviewer')"
    assert consults == [("a", "review-a"), ("b", "review-b")]
    assert not list((audit.dir / "responses").glob("*-review-ghost.json"))


def test_auto_rollback_git_and_non_git_delegation(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    config = TetherConfig(audit_dir=".tether/sessions",
                          backup_dir=".tether/backups")
    orch = _orch(project, config=config)
    calls = []

    def fake_workspace_rollback(*args, **kwargs):
        calls.append(("workspace", args, kwargs))
        return True, "line1\nline2"

    monkeypatch.setattr(orch_mod, "workspace_rollback", fake_workspace_rollback)
    cp_git = CheckpointInfo(is_git_repo=True, original_head="abc")
    result = orch._auto_rollback(
        cp_git, pre_existing_untracked=["pre.txt"],
        mission=_mission(workspace_repos=["../QED"]))
    assert result == {"attempted": True, "ok": True,
                      "message": "line1\nline2"}
    assert calls == [(
        "workspace", (project, orch.session_id, ["../QED"]),
        {"audit_dir": ".tether/sessions", "clean": True,
         "preserve": ["pre.txt"]})]

    calls.clear()

    def fake_restore(*args, **kwargs):
        calls.append(("restore", args, kwargs))
        return False, "first\nsecond"

    monkeypatch.setattr(orch_mod, "restore_from_backup", fake_restore)
    cp_ng = CheckpointInfo(is_git_repo=False)
    result = orch._auto_rollback(cp_ng, mission=_mission())
    assert result == {"attempted": True, "ok": False,
                      "message": "first\nsecond"}
    assert calls == [(
        "restore", (project, orch.session_id),
        {"backup_dir": ".tether/backups",
         "audit_dir": ".tether/sessions"})]

    monkeypatch.setattr(orch_mod, "restore_from_backup",
                        lambda *a, **k: (True, ""))
    result = orch._auto_rollback(cp_ng)
    assert result == {"attempted": True, "ok": True, "message": ""}


# --------------------------------------------------------------------------
# public run() entry point: lock lifecycle, preflight reports, preflight gates
# --------------------------------------------------------------------------


def test_run_lock_contention_reports_failure_and_preserves_holder_lock(
        tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    lock = writer_lock_path(project)
    lock.parent.mkdir(parents=True)
    original = json.dumps({"session_id": "holder", "pid": os.getpid(),
                           "created_at": time.time()})
    lock.write_text(original, encoding="utf-8")
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="contend0001")
    report = orch.run(_mission(name="mname"))
    assert report["status"] == "failed"
    assert report["session_id"] == "contend0001"
    assert report["mission_name"] == "mname"
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"] is None
    assert report["plan"] == ""
    assert len(report["next_steps"]) == 2
    assert "holder" in report["next_steps"][0]
    assert str(lock) in report["next_steps"][0]
    assert "stale lock file" in report["next_steps"][1]
    assert Path(report["audit_dir"]).is_dir()
    assert json.loads((Path(report["audit_dir"]) / "report.json").read_text(
        encoding="utf-8")) == report
    assert adapter.sessions == [] and adapter.prompts == []
    assert lock.read_text(encoding="utf-8") == original
    events = _events(project, report)
    kinds = [e["kind"] for e in events]
    assert kinds == ["session_start", "lock_contended", "session_end"]
    assert events[1]["held_by"] == "holder"
    assert events[2]["status"] == "failed"


def test_run_releases_lock_on_success_exception_and_uses_config_defaults(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="runok0001")
    report = orch.run(_mission())
    assert report["status"] == "success"
    assert not writer_lock_path(project).exists()

    project2 = tmp_path / "proj2"
    project2.mkdir()

    def kaboom(self, mission, allow_dirty, dry_run, started_at):
        raise RuntimeError("locked run failed")

    monkeypatch.setattr(Orchestrator, "_run_locked", kaboom)
    orch2 = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project2)
    with pytest.raises(RuntimeError, match="locked run failed"):
        orch2.run(_mission())
    assert not writer_lock_path(project2).exists()

    captured = {}

    def fake_locked(self, mission, allow_dirty, dry_run, started_at):
        captured.update(
            allow_dirty=allow_dirty, dry_run=dry_run,
            started_at=started_at,
            lock_present=writer_lock_path(self.project_dir).exists(),
        )
        return {"status": "captured"}

    monkeypatch.setattr(Orchestrator, "_run_locked", fake_locked)
    project3 = tmp_path / "proj3"
    project3.mkdir()
    cfg = TetherConfig(audit_dir=".tether/sessions", allow_dirty=True,
                       dry_run=True)
    orch3 = Orchestrator(_ScriptedAdapter(), cfg, project3)
    assert orch3.run(_mission()) == {"status": "captured"}
    assert captured["allow_dirty"] is True and captured["dry_run"] is True
    assert captured["lock_present"] is True
    assert isinstance(captured["started_at"], str) and captured["started_at"]
    assert not writer_lock_path(project3).exists()

    assert orch3.run(_mission(), allow_dirty=False, dry_run=False) == {
        "status": "captured"}
    assert captured["allow_dirty"] is False and captured["dry_run"] is False
    assert not writer_lock_path(project3).exists()


def test_run_unavailable_adapter_fails_fast_with_report_and_events(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(available=False, name="nope")
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="unavail0001")
    report = orch.run(_mission(name="unavail"))
    assert report["status"] == "failed"
    assert report["adapter"] == "nope"
    assert report["next_steps"] == [
        "Adapter 'nope' is unavailable: missing binary"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"] is None
    assert report["plan"] == ""
    assert Path(report["audit_dir"]).is_dir()
    assert (Path(report["audit_dir"]) / "report.json").exists()
    assert adapter.sessions == [] and adapter.prompts == []
    assert not (project / ".tether" / "backups").exists()
    events = _events(project, report)
    assert [e["kind"] for e in events] == ["session_start", "session_end"]
    assert events[0]["mission_name"] == "unavail"
    assert events[0]["adapter"] == "nope"
    assert events[0]["dry_run"] is False
    assert events[1]["status"] == "failed"
    assert not writer_lock_path(project).exists()


def test_run_model_pin_violation_and_reviewer_model_accounting(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(
        name="pinned", settings={"command": ["cli", "run", "-m",
                                             "actual/model"]})
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="pin1")
    mission = _mission(required_model="expected/model")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["required_model"] == "expected/model"
    assert report["model_pin_violation"] == {
        "adapter:pinned": {"expected": "expected/model",
                           "actual": "actual/model"}}
    assert any("Required model 'expected/model' is pinned" in s
               and "Refusing to run" in s for s in report["next_steps"])
    audit_dir = Path(report["audit_dir"])
    assert (audit_dir / "mission.json").exists()
    assert (audit_dir / "resolved-adapter.json").exists()
    assert (audit_dir / "resolved-config.json").exists()
    events = _events(project, report)
    pin_check = [e for e in events if e["kind"] == "model_pin_check"][-1]
    assert pin_check["ok"] is False
    assert pin_check["actual_models"] == {"adapter:pinned": "actual/model"}
    pin_violation = [e for e in events
                     if e["kind"] == "model_pin_violation"][-1]
    assert pin_violation["violations"] == report["model_pin_violation"]
    assert adapter.sessions == []
    assert not writer_lock_path(project).exists()

    # Matching primary/reviewer models pass; ghost + wrong reviewer reported.
    project2 = tmp_path / "proj2"
    project2.mkdir()
    matching = _ScriptedAdapter(
        name="pinned2",
        settings={"env": {"OPENCODE_MODEL": "expected/model"}})
    reviewer_ok = _ScriptedAdapter(
        name="rev-ok",
        settings={"env": {"OPENCODE_MODEL": "expected/model"}})
    reviewer_bad = _ScriptedAdapter(
        name="rev-bad",
        settings={"env": {"OPENCODE_MODEL": "wrong/model"}})

    def fake_resolve(name, registry, default_timeout=None):
        if name == "ghost":
            raise ValueError("unknown reviewer")
        return reviewer_bad

    monkeypatch.setattr(orch_mod, "resolve_adapter", fake_resolve)
    mission2 = _mission(
        required_model="expected/model",
        review=ReviewSpec(enabled=True, reviewers=["ghost", "rev"]))
    orch2 = Orchestrator(matching, TetherConfig(
        audit_dir=".tether/sessions"), project2, session_id="pin2",
        reviewer=reviewer_ok)
    report2 = orch2.run(mission2)
    assert report2["status"] == "failed"
    violations = report2["model_pin_violation"]
    assert set(violations) == {"reviewer:ghost", "reviewer:rev"}
    assert violations["reviewer:rev"] == {
        "expected": "expected/model", "actual": "wrong/model"}
    assert "unresolved" in violations["reviewer:ghost"]["actual"]
    events2 = _events(project2, report2)
    pin2 = [e for e in events2 if e["kind"] == "model_pin_check"][-1]
    assert pin2["ok"] is False
    assert set(pin2["actual_models"]) == {
        "adapter:pinned2", "reviewer:rev-ok", "reviewer:ghost",
        "reviewer:rev"}
    assert matching.sessions == []


def test_run_model_pin_matching_succeeds_and_saves_redacted_config(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(
        name="pinned", settings={"command": ["cli", "-m", "wanted/model"]})
    reviewer = _ScriptedAdapter(
        name="rev-ok",
        settings={"command": ["cli", "-m", "wanted/model"]})

    def fake_resolve(name, registry, default_timeout=None):
        return reviewer

    monkeypatch.setattr(orch_mod, "resolve_adapter", fake_resolve)
    config = TetherConfig(
        audit_dir=".tether/sessions", dry_run=True,
        adapters={"rev": {"api_key": "SUPER-SECRET-VALUE"}})
    mission = _mission(
        required_model="wanted/model",
        review=ReviewSpec(enabled=True, reviewers=["rev"]))
    orch = Orchestrator(adapter, config, project, session_id="pinok",
                        reviewer=reviewer)
    report = orch.run(mission)
    assert report["status"] == "success"
    assert report["required_model"] == "wanted/model"
    assert "model_pin_violation" not in report
    assert report["model"] == "wanted/model"
    events = _events(project, report)
    pin = [e for e in events if e["kind"] == "model_pin_check"][-1]
    assert pin["ok"] is True
    assert pin["actual_models"] == {
        "adapter:pinned": "wanted/model",
        "reviewer:rev-ok": "wanted/model",
        "reviewer:rev": "wanted/model",
    }
    audit_dir = Path(report["audit_dir"])
    adapter_json = json.loads((audit_dir / "resolved-adapter.json").read_text(
        encoding="utf-8"))
    assert adapter_json["adapter"] == "pinned"
    assert adapter_json["command"] == ["cli", "-m", "wanted/model"]
    assert adapter_json["required_model"] == "wanted/model"
    resolved_config_text = (audit_dir / "resolved-config.json").read_text(
        encoding="utf-8")
    assert "SUPER-SECRET-VALUE" not in resolved_config_text
    assert "[REDACTED]" in resolved_config_text


def test_run_incomplete_session_warning_is_advisory(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    sessions = project / ".tether" / "sessions"
    old_incomplete = sessions / "20260101-000000-m-old1"
    old_incomplete.mkdir(parents=True)
    (old_incomplete / "events.jsonl").write_text(
        '{"kind": "session_start"}\n', encoding="utf-8")
    old_done = sessions / "20260101-000000-m-done"
    old_done.mkdir()
    (old_done / "events.jsonl").write_text(
        '{"kind": "session_start"}\n{"kind": "session_end"}\n',
        encoding="utf-8")
    current_stale = sessions / "20260101-000000-m-cur12345"
    current_stale.mkdir()
    (current_stale / "events.jsonl").write_text(
        '{"kind": "session_start"}\n', encoding="utf-8")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="cur1234567890")
    report = orch.run(_mission())
    assert report["status"] == "success"
    assert any("Incomplete previous session(s) detected" in s
               and "old1" in s and "done" not in s
               for s in report["next_steps"])
    audit_path = Path(report["audit_dir"])
    events = [json.loads(line) for line in
              (audit_path / "events.jsonl").read_text(
                  encoding="utf-8").splitlines() if line.strip()]
    detected = [e for e in events
                if e["kind"] == "incomplete_sessions_detected"]
    assert len(detected) == 1
    assert detected[0]["sessions"] == ["20260101-000000-m-old1"]


def test_run_workspace_checkpoint_report_and_workspace_dirty_gate(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main_base = _git_repo(main, {"main.txt": "orig\n"})
    sib = tmp_path / "sib"
    sib_base = _git_repo(sib, {"sib.txt": "orig\n"})
    state = {"main": 0}

    def handler(prompt, session, adapter):
        state["main"] += 1
        if state["main"] == 1:
            return AgentState(status="completed", logs="plan")
        (main / "main.txt").write_text("changed\n", encoding="utf-8")
        (sib / "sib.txt").write_text("sib changed\n", encoding="utf-8")
        return AgentState(status="completed", logs="done")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(workspace_repos=["../sib"])
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        main, session_id="workspace0001")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert report["changed_files"] == ["main.txt", "sib/sib.txt"]
    workspace = report["checkpoint_info"]["workspace"]
    assert str((sib).resolve()) in workspace
    assert workspace[str(sib.resolve())]["original_head"] == sib_base
    checkpoint_json = json.loads(
        (Path(report["audit_dir"]) / "checkpoint.json").read_text(
            encoding="utf-8"))
    assert "workspace" in checkpoint_json
    events = _events(main, report)
    checkpoint_event = [e for e in events if e["kind"] == "checkpoint"][-1]
    assert "workspace" in checkpoint_event
    ws_changed = [e for e in events if e["kind"] == "workspace_changed"]
    assert ws_changed and str(sib.resolve()) in ws_changed[-1]

    # Workspace-level dirtiness marks the primary checkpoint dirty and aborts.
    project2 = tmp_path / "proj2"
    project2.mkdir()
    monkeypatch.setattr(orch_mod, "workspace_create_checkpoint",
                        lambda *a, **k: {
                            str(project2): CheckpointInfo(
                                created=False, is_git_repo=True,
                                original_head=main_base),
                            "legacy": {"created": False, "note": "raw"},
                        })
    monkeypatch.setattr(orch_mod, "workspace_is_dirty",
                        lambda *a, **k: True)
    adapter2 = _ScriptedAdapter()
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), project2, session_id="wsdirty0001")
    report2 = orch2.run(_mission(workspace_repos=["../sib"]))
    assert report2["status"] == "failed"
    assert report2["checkpoint_info"]["dirty"] is True
    assert report2["checkpoint_info"]["workspace"]["legacy"] == {
        "created": False, "note": "raw"}
    assert any("Working tree is dirty" in s for s in report2["next_steps"])
    events2 = _events(project2, report2)
    assert any(e["kind"] == "aborted_dirty" for e in events2)
    assert adapter2.sessions == []

    # Dirty-detection exception is tolerated; raw workspace info still appears.
    project3 = tmp_path / "proj3"
    project3.mkdir()
    monkeypatch.setattr(orch_mod, "workspace_create_checkpoint",
                        lambda *a, **k: {
                            str(project3): CheckpointInfo(
                                created=False, is_git_repo=False),
                            "raw": {"x": 1},
                        })
    monkeypatch.setattr(orch_mod, "workspace_is_dirty",
                        lambda *a, **k: (_ for _ in ()).throw(
                            RuntimeError("dirty probe broke")))
    orch3 = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project3, session_id="wstolerate01")
    report3 = orch3.run(_mission())
    assert report3["status"] == "success"
    assert report3["checkpoint_info"]["workspace"]["raw"] == {"x": 1}


def test_run_dirty_git_tree_aborts_before_agent(tmp_path):
    project = tmp_path / "repo"
    base = _git_repo(project)
    (project / "f.txt").write_text("dirty\n", encoding="utf-8")
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="dirty0001")
    report = orch.run(_mission())
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"]["is_git_repo"] is True
    assert report["checkpoint_info"]["dirty"] is True
    assert report["checkpoint_info"]["original_head"] == base
    assert any("Working tree is dirty; refusing to start the agent"
               and "--allow-dirty" in s for s in report["next_steps"])
    assert adapter.sessions == []
    events = _events(project, report)
    assert any(e["kind"] == "aborted_dirty"
               and e["session_id"] == "dirty0001" for e in events)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"
    assert (Path(report["audit_dir"]) / "report.json").exists()
    assert not writer_lock_path(project).exists()


def test_run_non_git_backup_success_and_failure_reports(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "seed.txt").write_text("seed\n", encoding="utf-8")
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", backup_dir=".tether/backups"),
        project, session_id="backupok0001")
    report = orch.run(_mission(name="backup-ok"))
    assert report["status"] == "success"
    events = _events(project, report)
    backups = [e for e in events if e["kind"] == "backup"]
    assert backups and backups[0]["path"].endswith(
        f"{orch.session_id}.tar.gz")
    assert Path(backups[0]["path"]).exists()
    assert (project / "seed.txt").read_text(encoding="utf-8") == "seed\n"

    project2 = tmp_path / "proj2"
    project2.mkdir()
    monkeypatch.setattr(
        orch_mod, "make_file_backup",
        lambda *a, **k: (_ for _ in ()).throw(
            RuntimeError("disk full while backing up")))
    adapter2 = _ScriptedAdapter()
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions", backup_dir=".tether/backups"),
        project2, session_id="backupfail01")
    report2 = orch2.run(_mission(name="backup-fail"))
    assert report2["status"] == "failed"
    assert report2["next_steps"] == [
        "disk full while backing up Fix the backup location or use a git "
        "repository for safe rollback."]
    assert report2["verification_results"] == []
    assert report2["changed_files"] == []
    assert report2["checkpoint_info"]["is_git_repo"] is False
    assert adapter2.sessions == []
    events2 = _events(project2, report2)
    assert not any(e["kind"] == "backup" for e in events2)
    assert events2[-1]["kind"] == "session_end"
    assert events2[-1]["status"] == "failed"
    assert (Path(report2["audit_dir"]) / "report.json").exists()
    assert not writer_lock_path(project2).exists()


def test_run_context_files_invalid_rejected_and_valid_embedded_or_redacted(
        tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {"notes.txt": "CONTEXT-BODY\n"})
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="ctxbad0001")
    report = orch.run(_mission(context_files=["missing.txt"]))
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert any("Mission aborted: invalid context_files." in s
               and "missing.txt" in s for s in report["next_steps"])
    assert adapter.sessions == []
    events = _events(repo, report)
    rejected = [e for e in events if e["kind"] == "context_files_rejected"]
    assert rejected and any("missing.txt" in err
                            for err in rejected[0]["errors"])

    repo2 = tmp_path / "repo2"
    _git_repo(repo2, {"notes.txt": "CONTEXT-BODY\n"})
    adapter2 = _ScriptedAdapter()
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), repo2, session_id="ctxok0001")
    report2 = orch2.run(_mission(context_files=["notes.txt"]))
    assert report2["status"] == "success"
    plan_prompt = adapter2.prompts[0][1]
    assert "# Reference context files" in plan_prompt
    assert "## Context file: notes.txt (13 bytes)" in plan_prompt
    assert "CONTEXT-BODY" in plan_prompt
    events2 = _events(repo2, report2)
    ctx_event = [e for e in events2 if e["kind"] == "context_files"][-1]
    assert ctx_event["files"] == [{"path": "notes.txt", "bytes": 13}]
    assert ctx_event["total_bytes"] == 13
    assert ctx_event["redacted"] is False

    repo3 = tmp_path / "repo3"
    secret_body = "A" * 80 + "SECRET-CONTEXT-TOKEN" + "B" * 80 + "\n"
    _git_repo(repo3, {"secret.txt": secret_body})
    adapter3 = _ScriptedAdapter()
    orch3 = Orchestrator(adapter3, TetherConfig(
        audit_dir=".tether/sessions", redact_prompts=True),
        repo3, session_id="ctxred0001")
    report3 = orch3.run(_mission(context_files=["secret.txt"]))
    assert report3["status"] == "success"
    for _, prompt in adapter3.prompts:
        assert "SECRET-CONTEXT-TOKEN" not in prompt
        assert "[REDACTED" in prompt
    events3 = _events(repo3, report3)
    ctx3 = [e for e in events3 if e["kind"] == "context_files"][-1]
    assert ctx3["redacted"] is True
    assert ctx3["files"] == [{"path": "secret.txt",
                              "bytes": len(secret_body.encode("utf-8"))}]
    prompt_file = next((Path(report3["audit_dir"]) / "prompts").glob(
        "*-plan.txt"))
    assert "SECRET-CONTEXT-TOKEN" not in prompt_file.read_text(
        encoding="utf-8")


def test_run_dry_run_skips_all_tiers_and_records_skip_events(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(available=False, name="dry-adapter")
    mission = _mission(
        name="dry",
        verification=VerificationSpec(
            commands=[PASS_CMD], timeout_seconds=5,
            artifacts=["missing.txt"],
            assertions=[AssertionSpec(path="*.py", contains="x")],
            probes=[ProbeSpec(command="nonexistent-cmd", contains="x")],
            auto_probes=AutoProbesSpec(enabled=True),
            mutation=MutationSpec(enabled=True),
            clean_room=True,
        ),
        review=ReviewSpec(enabled=True, required=True),
        require_change=True,
    )
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="dryrun0001")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert adapter.sessions == [] and adapter.prompts == []
    assert report["plan"] == "[dry-run] skipped"
    assert len(report["verification_results"]) == 4
    assert all(r.get("passed") is True
               for r in report["verification_results"])
    assert any(r.get("skipped_dry_run") for r in report["verification_results"])
    assert report["review"] == {
        "enabled": True, "adapter": "dry-adapter",
        "verdict": "skipped", "reason": "dry-run"}
    assert report["auto_probes"] == {
        "enabled": True, "adapter": "", "status": "skipped",
        "reason": "dry-run", "probes": []}
    assert report["mutation"]["total"] == 0
    assert report["changed_files"] == []
    assert report["checkpoint_info"]["is_git_repo"] is False
    assert report["checkpoint_info"]["created"] is False
    events = _events(project, report)
    kinds = [e["kind"] for e in events]
    assert "adapter_session" not in kinds
    assert "backup" not in kinds
    clean = [e for e in events if e["kind"] == "clean_room"][-1]
    assert clean == {**clean, "enabled": True, "status": "skipped",
                     "reason": "dry-run"}
    auto = [e for e in events if e["kind"] == "auto_probes"][-1]
    assert auto["status"] == "skipped" and auto["reason"] == "dry-run"
    review = [e for e in events if e["kind"] == "review"][-1]
    assert review["verdict"] == "skipped" and review["reason"] == "dry-run"
    mutation = [e for e in events if e["kind"] == "mutation"][-1]
    assert mutation["status"] == "skipped" and mutation["reason"] == \
        "dry-run"
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "success"
    audit_dir = Path(report["audit_dir"])
    verification_payload = json.loads(
        (audit_dir / "verification" / "attempt-01.json").read_text(
            encoding="utf-8"))
    assert len(verification_payload) == 4
    assert not (audit_dir / "verification" / "mutation.json").exists()
    assert not writer_lock_path(project).exists()


# --------------------------------------------------------------------------
# execution failures, verification tiers, review/recovery loops
# --------------------------------------------------------------------------

FAIL_CMD = f"{sys.executable} -c 'import sys; sys.exit(1)'"
EMPTY_CHECK = f"{sys.executable} -c 'import sys; sys.exit(0)'"


def test_run_planning_failure_aborts_before_execution(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(
        lambda p, s, a: AgentState(status="failed", logs="", error="plan bad"),
        name="planfail")
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="planfail0001")
    report = orch.run(_mission(recovery=RecoverySpec(max_attempts=2)))
    assert report["status"] == "failed"
    assert any("Planning step ended with status 'failed'" in s
               for s in report["next_steps"])
    assert len(adapter.prompts) == 1
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["plan"] == ""
    assert report["cumulative_usage"]["send_count"] == 1
    events = _events(project, report)
    assert not any(e["kind"] == "review" for e in events)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"


def test_run_noncompleted_execute_state_fails_and_merges_state_fields(
        tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="PLAN")
        return AgentState(status="failed", logs="EXEC-LOGS",
                          error="exec broke", usage={"tokens": 5},
                          changed_files=["agent-reported.txt"])

    adapter = _ScriptedAdapter(handler)
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="execfail0001")
    report = orch.run(_mission(
        recovery=RecoverySpec(max_attempts=1)))
    assert report["status"] == "failed"
    assert any("Verification failed after 1 attempts" in s
               for s in report["next_steps"])
    assert report["plan"] == "PLAN"
    assert report["usage"] == {"tokens": 5}
    assert report["cumulative_usage"]["tokens"] == 5.0
    assert report["cumulative_usage"]["send_count"] == 2
    assert report["changed_files"] == ["agent-reported.txt"]
    assert len(adapter.prompts) == 2
    assert report["verification_results"][0]["passed"] is True
    events = _events(project, report)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"


def test_run_verification_artifact_assertion_and_probe_tiers_pass(
        tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "out.txt").write_text("NEEDLE-BODY\n", encoding="utf-8")
    probe_cmd = f"{sys.executable} -c 'print(\"PROBE-OK\")'"
    mission = _mission(verification=VerificationSpec(
        commands=[PASS_CMD],
        artifacts=["out.txt"],
        assertions=[AssertionSpec(path="out.txt",
                                  contains="NEEDLE-BODY")],
        probes=[ProbeSpec(command=probe_cmd, contains="PROBE-OK")],
    ))
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="tiersok0001")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert len(report["verification_results"]) == 4
    assert all(r["passed"] is True for r in report["verification_results"])
    assert [r.get("command") for r in report["verification_results"]] == [
        PASS_CMD, None, None, probe_cmd]
    audit_dir = Path(report["audit_dir"])
    saved = json.loads((audit_dir / "verification" / "attempt-01.json")
                       .read_text(encoding="utf-8"))
    assert len(saved) == 4
    assert report["recovery_attempts"] == []
    assert not any("failed" in s.lower() for s in report["next_steps"])


@pytest.mark.parametrize("verification,expected", [
    (VerificationSpec(commands=[PASS_CMD], artifacts=["missing.txt"]),
     "missing required artifacts: missing.txt"),
    (VerificationSpec(
        commands=[PASS_CMD],
        assertions=[AssertionSpec(path="*.py", contains="NEEDLE")]),
     "verification assertions failed:"),
    (VerificationSpec(
        commands=[PASS_CMD],
        probes=[ProbeSpec(
            command=f"{sys.executable} -c 'print(\"OUT\")'",
            contains="MISSING")]),
     "verification probes failed:"),
], ids=["artifacts", "assertions", "probes"])
def test_run_failed_verification_tier_reports_deliverable_failure(
        tmp_path, verification, expected):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="tierfail01")
    report = orch.run(_mission(
        verification=verification,
        recovery=RecoverySpec(max_attempts=1)))
    assert report["status"] == "failed"
    assert any(expected in s for s in report["next_steps"])
    assert any(r["passed"] is False
               for r in report["verification_results"])
    assert report["recovery_attempts"] == []
    assert (Path(report["audit_dir"]) / "verification" /
            "attempt-01.json").exists()
    events = _events(project, report)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"


def test_run_review_retry_on_rejection_routes_into_recovery(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {"f.txt": "original\n"})
    state = {"main": 0, "review": 0}

    def handler(prompt, session, adapter):
        if session.session_id.endswith("-review"):
            state["review"] += 1
            if state["review"] == 1:
                return AgentState(
                    status="completed",
                    logs="REVIEW: REQUEST_CHANGES\nplease fix f.txt")
            return AgentState(status="completed",
                              logs="REVIEW: APPROVE\nnow good")
        state["main"] += 1
        if state["main"] == 1:
            return AgentState(status="completed", logs="plan")
        if state["main"] == 2:
            (Path(session.project_dir) / "f.txt").write_text(
                "bad\n", encoding="utf-8")
            return AgentState(status="completed", logs="execute")
        (Path(session.project_dir) / "f.txt").write_text(
            "good\n", encoding="utf-8")
        return AgentState(status="completed", logs="repair")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        review=ReviewSpec(enabled=True, required=True,
                          retry_on_rejection=True),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="rvretry0001")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert state["review"] == 2
    main_prompts = [p for sid, p in adapter.prompts
                    if not sid.endswith("-review")]
    assert len(main_prompts) == 3
    repair_prompt = main_prompts[2]
    assert REVIEW_RETRY_GUIDANCE in repair_prompt
    assert "--- Failure class: review_rejection ---" in repair_prompt
    assert "please fix f.txt" in repair_prompt
    assert "--- Forensic context ---" in repair_prompt
    assert report["review"]["verdict"] == "approve"
    assert report["review"]["reason"] == "now good"
    assert len(report["recovery_attempts"]) == 1
    rec = report["recovery_attempts"][0]
    assert rec["failure_class"] == "review_rejection"
    assert rec["failing_output"] == "please fix f.txt"
    assert rec["changed_files_at_attempt"] == ["f.txt"]
    audit_dir = Path(report["audit_dir"])
    assert list((audit_dir / "prompts").glob("*-repair-1.txt"))
    assert list((audit_dir / "responses").glob("*-repair-1.json"))
    patch = audit_dir / "verification" / "attempt-01.patch"
    assert patch.exists() and b"good" in patch.read_bytes()
    events = _events(repo, report)
    reviews = [e for e in events if e["kind"] == "review"]
    assert [e["verdict"] for e in reviews] == [
        "request_changes", "approve"]


def test_run_review_rejection_exhausts_attempts_without_retry(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {"f.txt": "original\n"})
    count = {"n": 0}

    def handler(prompt, session, adapter):
        if session.session_id.endswith("-review"):
            return AgentState(status="completed",
                              logs="REVIEW: REQUEST_CHANGES\nno good")
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "f.txt").write_text(
            "changed\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        review=ReviewSpec(enabled=True, required=True,
                          retry_on_rejection=True),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="rvreject01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["review"]["verdict"] == "request_changes"
    assert any("Review gate rejected the change: no good" in s
               for s in report["next_steps"])
    assert report["recovery_attempts"] == []
    main_prompts = [p for sid, p in adapter.prompts
                    if not sid.endswith("-review")]
    assert len(main_prompts) == 2  # no repair round was sent


def test_run_recovery_prompt_guidance_forensics_and_successful_repair(
        tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo, {"f.txt": "original\n"})
    check_fixed = (
        sys.executable + ' -c "import pathlib, sys; sys.exit(0 if '
        "pathlib.Path('fixed.txt').exists() else 4)\"")
    state = {"main": 0}

    def handler(prompt, session, adapter):
        state["main"] += 1
        project = Path(session.project_dir)
        if state["main"] == 1:
            return AgentState(status="completed", logs="PLAN-STEP")
        if state["main"] == 2:
            (project / "f.txt").write_text("changed-by-agent\n",
                                           encoding="utf-8")
            return AgentState(status="completed", logs="EXEC")
        (project / "f.txt").write_text("repaired\n", encoding="utf-8")
        (project / "fixed.txt").write_text("fixed\n", encoding="utf-8")
        return AgentState(status="completed", logs="REPAIR",
                          usage={"tokens": 3})

    monkeypatch.setattr(orch_mod, "classify_failure",
                        lambda results: "compile_error")
    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        verification=VerificationSpec(commands=[check_fixed]),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="recoverok01")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert base and report["plan"] == "PLAN-STEP"
    assert "PLAN-STEP" in adapter.prompts[1][1]
    assert len(report["recovery_attempts"]) == 1
    rec = report["recovery_attempts"][0]
    assert rec["failure_class"] == "compile_error"
    assert "exit code 4" in rec["failing_output"]
    assert "f.txt" in rec["changed_files_at_attempt"]
    assert "fixed.txt" in rec["changed_files_at_attempt"]
    repair_prompt = adapter.prompts[2][1]
    assert "--- Failure class: compile_error ---" in repair_prompt
    assert "Fix syntax/import/type errors first." in repair_prompt
    assert "Changed files:\n- f.txt" in repair_prompt
    assert "Latest change artifact (patch.diff):" in repair_prompt
    assert "diff --git" in repair_prompt
    assert "--- Forensic context ---" in repair_prompt
    assert report["usage"] == {"tokens": 3}
    assert report["cumulative_usage"]["tokens"] == 3.0
    assert report["cumulative_usage"]["send_count"] == 3
    assert report["changed_files"] == ["f.txt", "fixed.txt"]
    assert report["verification_results"][0]["exit_code"] == 0
    audit_dir = Path(report["audit_dir"])
    assert (audit_dir / "verification" / "attempt-01.json").exists()
    assert (audit_dir / "verification" / "attempt-02.json").exists()
    assert (audit_dir / "verification" / "attempt-01.patch").exists()
    saved_prompt = next((audit_dir / "prompts").glob("*-repair-1.txt"))
    assert "Fix syntax/import/type errors first." in saved_prompt.read_text(
        encoding="utf-8")
    events = _events(repo, report)
    assert not any(e["kind"] == "recovery_reset" for e in events)


@pytest.mark.parametrize("failure_class,guidance", [
    ("test_failure", "Fix the failing assertions or the code they test."),
    ("timeout", "The command timed out; simplify or optimize."),
    ("missing_binary", "A required binary is missing; check the command."),
    ("mystery_class", "Diagnose the failure from the output below."),
])
def test_run_recovery_guidance_maps_failure_classes_and_unknown_fallback(
        tmp_path, monkeypatch, failure_class, guidance):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "classify_failure",
                        lambda results: failure_class)
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="guide0001")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["recovery_attempts"][0]["failure_class"] == failure_class
    repair_prompt = adapter.prompts[2][1]
    assert f"--- Failure class: {failure_class} ---" in repair_prompt
    assert guidance in repair_prompt


def test_run_reset_to_checkpoint_failure_is_recorded_and_repair_continues(
        tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    _git_repo(repo)
    calls = []

    def fake_git_rollback(*args, **kwargs):
        calls.append((args, kwargs))
        return False, "boom first line\nsecond"

    monkeypatch.setattr(orch_mod, "git_rollback", fake_git_rollback)
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=2,
                              strategy="reset_to_checkpoint"))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="resetfail01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert len(calls) == 1
    assert calls[0][0] == (repo, "resetfail01")
    assert calls[0][1] == {
        "audit_dir": ".tether/sessions", "clean": True, "preserve": []}
    assert len(report["recovery_attempts"]) == 1
    assert report["recovery_attempts"][0]["reset_error"] == \
        "boom first line\nsecond"
    events = _events(repo, report)
    resets = [e for e in events if e["kind"] == "recovery_reset"]
    assert len(resets) == 1
    assert resets[0]["attempt"] == 1 and resets[0]["ok"] is False
    assert resets[0]["method"] == "git_rollback"
    # Initial capture + post-reset recapture + post-repair recapture.
    changed_events = [e for e in events if e["kind"] == "changed_files"]
    assert len(changed_events) == 3
    assert len(adapter.prompts) == 3


def test_run_reset_to_checkpoint_non_git_uses_backup_restore(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    calls = []

    def fake_restore(*args, **kwargs):
        calls.append((args, kwargs))
        return True, "restored"

    monkeypatch.setattr(orch_mod, "restore_from_backup", fake_restore)
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=2,
                              strategy="reset_to_checkpoint"))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", backup_dir=".tether/backups"),
        project, session_id="resetbk01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert calls == [((project, "resetbk01"), {
        "backup_dir": ".tether/backups",
        "audit_dir": ".tether/sessions"})]
    rec = report["recovery_attempts"][0]
    assert "reset_error" not in rec
    events = _events(project, report)
    reset = [e for e in events if e["kind"] == "recovery_reset"][-1]
    assert reset["method"] == "backup_restore" and reset["ok"] is True
    assert len(adapter.prompts) == 3


def test_run_oscillation_escalates_reset_then_aborts_early(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    resets = []
    monkeypatch.setattr(orch_mod, "restore_from_backup",
                        lambda *a, **k: resets.append((a, k)) or
                        (True, "restored"))
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=5))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", backup_dir=".tether/backups"),
        project, session_id="oscillate01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert len(resets) == 1
    assert any("Oscillation detected: the same failure recurred" in s
               for s in report["next_steps"])
    assert len(report["recovery_attempts"]) == 3
    last = report["recovery_attempts"][-1]
    assert last["failure_class"] == "oscillation_detected"
    assert last["attempt"] == 3
    events = _events(project, report)
    osc = [e for e in events if e["kind"] == "oscillation_detected"]
    assert [(e["attempt"], e["occurrences"], e["escalated"])
            for e in osc] == [(2, 2, False), (3, 3, True)]
    assert last["oscillation_signature"] == osc[-1]["signature"]
    resets_events = [e for e in events if e["kind"] == "recovery_reset"]
    assert len(resets_events) == 1
    reset_ev = resets_events[0]
    assert reset_ev["attempt"] == 2 and reset_ev["method"] == \
        "backup_restore" and reset_ev["ok"] is True
    # plan, execute, repair-1, repair-2; attempt 3 aborts before another send.
    assert len(adapter.prompts) == 4


# --------------------------------------------------------------------------
# budgets, sandbox/git guard integration, require_change, clean rooms
# --------------------------------------------------------------------------


def test_run_budget_wall_clock_breach_before_execute_send(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    values = iter([0.0, 0.5, 2.0])

    def fake_clock():
        try:
            return next(values)
        except StopIteration:
            return 2.0

    monkeypatch.setattr(orch_mod.time, "monotonic", fake_clock)
    adapter = _ScriptedAdapter()
    mission = _mission(
        budget=BudgetSpec(max_wall_seconds=1),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="budgetwall01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["budget_exceeded"] == {
        "limit": "max_wall_seconds", "threshold": 1, "observed": 2.0}
    assert any("Mission budget exceeded: max_wall_seconds "
               "(threshold 1, observed 2.0)" in s
               for s in report["next_steps"])
    assert any("Remaining sends and verification were skipped" in s
               for s in report["next_steps"])
    assert len(adapter.prompts) == 1  # planning only; execute pre-send blocked
    assert report["cumulative_usage"]["send_count"] == 1
    assert report["verification_results"] == []
    events = _events(project, report)
    breach = [e for e in events if e["kind"] == "budget_exceeded"]
    assert breach and breach[-1]["limit"] == "max_wall_seconds"
    assert events[-1]["kind"] == "session_end"


def test_run_budget_usage_breach_after_execute_skips_verification(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan",
                              usage={"tokens": 10})
        return AgentState(status="completed", logs="exec",
                          usage={"tokens": 60})

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        budget=BudgetSpec(max_usage={"tokens": 50.0}),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="budgetusage1")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["budget_exceeded"] == {
        "limit": "max_usage[tokens]", "threshold": 50.0, "observed": 70.0}
    assert report["cumulative_usage"]["tokens"] == 70.0
    assert report["cumulative_usage"]["send_count"] == 2
    assert len(adapter.prompts) == 2
    assert report["verification_results"] == []
    assert not (Path(report["audit_dir"]) / "verification" /
                "attempt-01.json").exists()
    events = _events(project, report)
    assert any(e["kind"] == "budget_exceeded"
               and e["limit"] == "max_usage[tokens]" for e in events)


def test_run_sandbox_violation_skips_verification_and_reports_paths(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo)
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "secret.txt").write_text(
            "leak\n", encoding="utf-8")
        return AgentState(status="completed", logs="exec")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        forbidden_paths=["secret.txt"],
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="sandboxv01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["sandbox_violations"] == [{
        "path": "secret.txt", "rule": "forbidden_paths: secret.txt"}]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert any("Write sandbox violated:" in s
               and "secret.txt is forbidden by contract" in s
               and "Verification was skipped" in s
               and "tether rollback" in s for s in report["next_steps"])
    assert report["changed_files"] == ["secret.txt"]
    assert len(adapter.prompts) == 2
    events = _events(repo, report)
    violation_events = [e for e in events
                        if e["kind"] == "sandbox_violations"]
    assert violation_events and violation_events[-1]["violations"] == \
        report["sandbox_violations"]
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"


def test_run_git_state_guard_detects_planted_hook(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo)
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        hooks = Path(session.project_dir) / ".git" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / "post-checkout").write_text("#!/bin/sh\n",
                                             encoding="utf-8")
        return AgentState(status="completed", logs="exec")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        git_state_guard=True,
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="hookguard001")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    violations = report["git_state_violations"]
    assert any("new git hook planted during the session: "
               ".git/hooks/post-checkout" in v for v in violations)
    assert any("Git state violated:" in s and "Verification was skipped" in s
               and "tether rollback" in s for s in report["next_steps"])
    assert len(adapter.prompts) == 2
    events = _events(repo, report)
    assert any(e["kind"] == "git_state_violations" for e in events)


def test_run_require_change_rejects_green_empty_patch(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo)
    adapter = _ScriptedAdapter()
    mission = _mission(require_change=True,
                       recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="reqchange01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert any("require_change violated: verification commands were green "
               "but the captured patch is empty; refusing an empty-patch "
               "success." in s for s in report["next_steps"])
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["verification_results"][0]["passed"] is True
    assert len(adapter.prompts) == 2
    events = _events(repo, report)
    req = [e for e in events if e["kind"] == "require_change_violation"]
    assert req and req[-1]["changed_files"] == []
    assert req[-1]["reason"] == \
        "empty patch with green verification commands"


def test_run_clean_room_materializes_verifies_and_cleans_up(
        tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    clean_root = tmp_path / "cleanroot"
    calls = []

    def fake_mkdtemp(prefix=""):
        assert prefix == "tether-cleanroom-"
        clean_root.mkdir(parents=True)
        return str(clean_root)

    def fake_materialize(project_dir, head, audit_dir, copies, room):
        calls.append((project_dir, head, audit_dir, list(copies), room))
        room.mkdir(parents=True)
        (room / "clean-marker").write_text("ok\n", encoding="utf-8")

    monkeypatch.setattr(orch_mod.tempfile, "mkdtemp", fake_mkdtemp)
    monkeypatch.setattr(orch_mod, "materialize_clean_room",
                        fake_materialize)
    check_clean = (
        sys.executable + ' -c "import pathlib, sys; sys.exit(0 if '
        "pathlib.Path('clean-marker').exists() else 5)\"")
    mission = _mission(verification=VerificationSpec(
        commands=[check_clean], clean_room=True,
        clean_room_copy=[".venv"]))
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        repo, session_id="cleanroomok1")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert len(calls) == 1
    project_dir, head, audit_dir, copies, room = calls[0]
    assert project_dir == repo and head == base
    assert audit_dir == Path(report["audit_dir"])
    assert copies == [".venv"]
    assert room == clean_root / "attempt-01"
    assert report["verification_results"][0]["passed"] is True
    assert not clean_root.exists()


def test_run_clean_room_failures_are_fail_closed(tmp_path, monkeypatch):
    # Non-git project cannot materialize a checkpoint.
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[PASS_CMD],
                                      clean_room=True),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="cleanroomng1")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert any("Clean-room verification failed" in s
               and "clean-room verification requires a git checkpoint" in s
               and "Roll back with" in s for s in report["next_steps"])
    events = _events(project, report)
    err = [e for e in events if e["kind"] == "clean_room_error"][-1]
    assert "requires a git checkpoint" in err["error"]
    assert len(adapter.prompts) == 2

    # Materialization failure fails closed and still removes staging root.
    repo = tmp_path / "repo"
    _git_repo(repo)
    clean_root = tmp_path / "cleanroot2"

    def fake_mkdtemp(prefix=""):
        clean_root.mkdir(parents=True)
        return str(clean_root)

    monkeypatch.setattr(orch_mod.tempfile, "mkdtemp", fake_mkdtemp)
    monkeypatch.setattr(
        orch_mod, "materialize_clean_room",
        lambda *a, **k: (_ for _ in ()).throw(
            orch_mod.CleanRoomError("materialize broke")))
    adapter2 = _ScriptedAdapter()
    mission2 = _mission(verification=VerificationSpec(
        commands=[PASS_CMD], clean_room=True))
    orch2 = Orchestrator(adapter2, TetherConfig(audit_dir=".tether/sessions"),
                         repo, session_id="cleanroomer2")
    report2 = orch2.run(mission2)
    assert report2["status"] == "failed"
    assert report2["verification_results"] == []
    assert any("materialize broke" in s for s in report2["next_steps"])
    events2 = _events(repo, report2)
    err2 = [e for e in events2 if e["kind"] == "clean_room_error"][-1]
    assert err2["error"] == "materialize broke"
    assert not clean_root.exists()

    # mkdtemp OSError is reported as a clean-room staging failure.
    repo2 = tmp_path / "repo2"
    _git_repo(repo2)
    monkeypatch.setattr(
        orch_mod.tempfile, "mkdtemp",
        lambda prefix="": (_ for _ in ()).throw(OSError("no space")))
    adapter3 = _ScriptedAdapter()
    orch3 = Orchestrator(adapter3, TetherConfig(audit_dir=".tether/sessions"),
                         repo2, session_id="cleanroomer3")
    report3 = orch3.run(_mission(verification=VerificationSpec(
        commands=[PASS_CMD], clean_room=True)))
    assert report3["status"] == "failed"
    assert any("cannot create clean-room directory: no space" in s
               for s in report3["next_steps"])
    events3 = _events(repo2, report3)
    assert [e for e in events3 if e["kind"] == "clean_room_error"][-1][
        "error"] == "cannot create clean-room directory: no space"


# --------------------------------------------------------------------------
# auto-probes, teeth gate, mutation meta-check, runtime failure paths
# --------------------------------------------------------------------------


def _write_on_execute_adapter(files: dict[str, str], *, auto_probe_logs="yaml"):
    count = {"n": 0}

    def handler(prompt, session, adapter):
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs=auto_probe_logs)
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        for rel, content in files.items():
            target = Path(session.project_dir) / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        return AgentState(status="completed", logs="done")

    return _ScriptedAdapter(handler)


def test_run_auto_probes_skipped_without_change_and_failure_fallback(
        tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(verification=VerificationSpec(
        commands=[PASS_CMD], auto_probes=AutoProbesSpec(enabled=True)))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="autonochange1")
    report = orch.run(mission)
    assert report["status"] == "success"
    assert report["auto_probes"] == {
        "enabled": True, "adapter": "", "status": "skipped",
        "reason": "no change captured", "probes": []}
    assert len(adapter.sessions) == 1
    assert not any(s.session_id.endswith("-auto-probes")
                   for s in adapter.sessions)
    events = _events(project, report)
    auto = [e for e in events if e["kind"] == "auto_probes"][-1]
    assert auto["status"] == "skipped"
    assert auto["reason"] == "no change captured"

    project2 = tmp_path / "proj2"
    project2.mkdir()
    adapter2 = _write_on_execute_adapter(
        {"calc.py": "def f():\n    return 1\n"},
        auto_probe_logs="not a valid yaml probe response")
    orch2 = Orchestrator(adapter2, TetherConfig(audit_dir=".tether/sessions"),
                         project2, session_id="autofail0001")
    report2 = orch2.run(mission)
    assert report2["status"] == "success"
    assert report2["auto_probes"]["status"] == "failed"
    assert "probe synthesis failed" in report2["auto_probes"]["reason"]
    assert len(adapter2.sessions) == 2
    assert any(s.session_id.endswith("-auto-probes")
               for s in adapter2.sessions)
    events2 = _events(project2, report2)
    auto2 = [e for e in events2 if e["kind"] == "auto_probes"][-1]
    assert auto2["status"] == "failed"
    audit_dir = Path(report2["audit_dir"])
    assert list((audit_dir / "responses").glob("*-auto-probes.json"))
    assert list((audit_dir / "prompts").glob("*-auto-probes.txt"))


@pytest.mark.parametrize("killed,survived,kill_rate,expected_status", [
    (2, 0, 1.0, "success"),
    (0, 2, 0.0, "failed"),
])
def test_run_auto_probes_teeth_gate_persists_and_gates(
        tmp_path, monkeypatch, killed, survived, kill_rate,
        expected_status):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _write_on_execute_adapter({"calc.py": "x = 1\n"})
    probe_cmd = f"{sys.executable} -c 'print(\"PROBE-OK\")'"
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [ProbeSpec(command=probe_cmd,
                                            contains="PROBE-OK")])
    mutants = [
        MutantResult(file="calc.py", operator="flip_bool",
                     site=f"1:{idx}", status="killed" if idx < killed
                     else "survived")
        for idx in range(killed + survived)
    ]
    calls = []

    def fake_run_mutation(spec, targets, target, run_suite,
                          timeout_seconds=600, collect_results=None,
                          **kwargs):
        suite = run_suite()
        calls.append({"spec": spec, "targets": list(targets),
                      "target": target, "suite": suite,
                      "timeout": timeout_seconds})
        if collect_results is not None:
            collect_results.extend(mutants)
        return MutationSummary(total=2, killed=killed, survived=survived,
                               kill_rate=kill_rate)

    monkeypatch.setattr(orch_mod, "run_mutation_testing",
                        fake_run_mutation)
    mission = _mission(
        verification=VerificationSpec(
            commands=[PASS_CMD], timeout_seconds=11,
            auto_probes=AutoProbesSpec(
                enabled=True, min_teeth_rate=0.5, max_mutants=3,
                max_probes=2)),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="teeth0001")
    report = orch.run(mission)
    assert report["status"] == expected_status
    assert len(calls) == 1
    call = calls[0]
    assert call["spec"].enabled is True
    assert call["spec"].max_mutants == 3
    assert call["spec"].fail_below is None
    assert call["targets"] == ["calc.py"]
    assert call["target"] == project
    assert call["timeout"] == 11
    assert call["suite"] == (True, "")
    teeth = report["auto_probes"]["teeth"]
    assert teeth["total"] == 2 and teeth["killed"] == killed
    assert teeth["survived"] == survived
    assert len(report["verification_results"]) == 2
    audit_dir = Path(report["audit_dir"])
    payload = json.loads(
        (audit_dir / "verification" / "autoprobes-teeth.json").read_text(
            encoding="utf-8"))
    assert len(payload) == 2
    assert [row["status"] for row in payload] == [m.status for m in mutants]
    events = _events(project, report)
    teeth_events = [e for e in events if e["kind"] == "auto_probe_teeth"]
    assert len(teeth_events) == 1
    te = teeth_events[0]
    assert te["attempt"] == 1 and te["targets"] == ["calc.py"]
    assert te["min_teeth_rate"] == 0.5
    assert te["passed"] is (expected_status == "success")
    if expected_status == "failed":
        assert any("generated probes lack teeth" in s
                   for s in report["next_steps"])
        assert any("Verification failed after 1 attempts" in s
                   for s in report["next_steps"])
    else:
        assert not any("teeth" in s for s in report["next_steps"])


@pytest.mark.parametrize("fail_below,expected_status", [
    (0.5, "failed"),
    (None, "success"),
])
def test_run_mutation_meta_check_gates_or_advisory(
        tmp_path, monkeypatch, fail_below, expected_status):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _write_on_execute_adapter({"calc.py": "x = 1\n"})
    calls = []

    def fake_check(self, audit, mission, spec, changed, timeout,
                   project_dir=None):
        calls.append({"spec": spec, "changed": list(changed),
                      "timeout": timeout, "project_dir": project_dir})
        return (
            MutationSummary(total=1, killed=0, survived=1, kill_rate=0.0),
            [MutantResult(file="calc.py", operator="flip_bool",
                          site="1:0", status="survived")],
        )

    monkeypatch.setattr(Orchestrator, "_run_mutation_check", fake_check)
    mission = _mission(
        verification=VerificationSpec(
            commands=[PASS_CMD], timeout_seconds=7,
            mutation=MutationSpec(enabled=True, fail_below=fail_below)),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="metacheck01")
    report = orch.run(mission)
    assert report["status"] == expected_status
    assert len(calls) == 1
    assert calls[0]["spec"].fail_below == fail_below
    assert calls[0]["changed"] == ["calc.py"]
    assert calls[0]["timeout"] == 7
    assert calls[0]["project_dir"] == project
    assert report["mutation"]["total"] == 1
    assert report["mutation"]["survived"] == 1
    assert report["mutation"]["kill_rate"] == 0.0
    if expected_status == "failed":
        assert any("mutation testing exposed weak verification" in s
                   for s in report["next_steps"])
    else:
        assert not any("weak verification" in s
                       for s in report["next_steps"])


def test_run_keyboard_interrupt_cancels_agent_and_reports_cancelled(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(
        lambda p, s, a: (_ for _ in ()).throw(KeyboardInterrupt()))

    def cancel_bad(session):
        adapter.cancelled.append(session)
        raise RuntimeError("cancel broke")

    adapter.cancel = cancel_bad
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="cancel0001")
    with caplog.at_level("WARNING"):
        report = orch.run(_mission())
    assert report["status"] == "cancelled"
    assert report["usage"] is None
    assert report["cumulative_usage"]["send_count"] == 0
    assert any("Interrupted by user; partial changes may exist." in s
               and "tether rollback cancel0001" in s
               for s in report["next_steps"])
    assert len(adapter.sessions) == 1
    assert adapter.cancelled == adapter.sessions
    assert "Adapter cancel failed" in caplog.text
    events = _events(project, report)
    assert any(e["kind"] == "cancelled"
               and e["session_id"] == "cancel0001" for e in events)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "cancelled"
    assert (Path(report["audit_dir"]) / "report.json").exists()
    assert not writer_lock_path(project).exists()


def test_run_unexpected_internal_error_is_reported_and_cleaned_up(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()

    def bad_start(project_dir, session_id):
        raise ValueError("unexpected start failure")

    adapter.start_session = bad_start
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="internal01")
    report = orch.run(_mission())
    assert report["status"] == "failed"
    assert report["next_steps"] == [
        "Internal error: ValueError('unexpected start failure')"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["usage"] is None
    assert adapter.prompts == []
    events = _events(project, report)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"
    assert (Path(report["audit_dir"]) / "report.json").exists()
    assert not writer_lock_path(project).exists()


def test_run_auto_rollback_on_failure_restores_tree_and_updates_report(
        tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {"f.txt": "original\n"})
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        project = Path(session.project_dir)
        (project / "f.txt").write_text("bad\n", encoding="utf-8")
        (project / "new.txt").write_text("new\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=1))
    config = TetherConfig(audit_dir=".tether/sessions", auto_rollback=True)
    orch = Orchestrator(adapter, config, repo, session_id="autorollback1")
    report = orch.run(mission)
    assert report["status"] == "failed"
    rollback = report["auto_rollback"]
    assert rollback["attempted"] is True and rollback["ok"] is True
    assert isinstance(rollback["message"], str) and rollback["message"]
    assert (repo / "f.txt").read_text(encoding="utf-8") == "original\n"
    assert not (repo / "new.txt").exists()
    saved = json.loads((Path(report["audit_dir"]) / "report.json").read_text(
        encoding="utf-8"))
    assert saved["auto_rollback"] == rollback
    events = _events(repo, report)
    auto = [e for e in events if e["kind"] == "auto_rollback"]
    assert auto and auto[-1]["ok"] is True
    assert events[-1]["kind"] == "session_end"

    # Successful missions never auto-rollback even when the option is enabled.
    repo2 = tmp_path / "repo2"
    _git_repo(repo2, {"f.txt": "original\n"})
    count2 = {"n": 0}

    def handler2(prompt, session, adapter):
        count2["n"] += 1
        if count2["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "f.txt").write_text(
            "good\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter2 = _ScriptedAdapter(handler2)
    orch2 = Orchestrator(adapter2, config, repo2, session_id="autorollback2")
    report2 = orch2.run(_mission())
    assert report2["status"] == "success"
    assert "auto_rollback" not in report2
    assert (repo2 / "f.txt").read_text(encoding="utf-8") == "good\n"
    events2 = _events(repo2, report2)
    assert not any(e["kind"] == "auto_rollback" for e in events2)


def test_run_final_report_fields_usage_plan_truncation_and_manifest_diff(
        tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "existing.txt").write_text("seed\n", encoding="utf-8")
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(
                status="completed", logs="P" * 3000,
                usage={"tokens": 2, "flag": True, "label": "x",
                       "bad": "no"})
        (Path(session.project_dir) / "b.txt").write_text(
            "new\n", encoding="utf-8")
        return AgentState(
            status="completed", logs="EXEC",
            usage={"tokens": 5, "cost": 1.5, "flag": False},
            changed_files=["agent-reported.txt"])

    adapter = _ScriptedAdapter(handler)
    mission = _mission(name="fields",
                       verification=VerificationSpec(
                           commands=[PASS_CMD], timeout_seconds=7))
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="fields0001")
    report = orch.run(mission)
    assert report["status"] == "success"
    assert report["session_id"] == "fields0001"
    assert report["mission_name"] == "fields"
    assert report["adapter"] == "scripted" and report["model"] is None
    assert adapter.sessions[0].metadata["mission_name"] == "fields"
    assert report["plan"] == "P" * 2000 and len(report["plan"]) == 2000
    assert report["usage"] == {"tokens": 5, "cost": 1.5, "flag": False}
    cum = report["cumulative_usage"]
    assert cum["tokens"] == 7.0 and cum["cost"] == 1.5
    assert cum["send_count"] == 2
    assert isinstance(cum["wall_seconds"], float) and cum["wall_seconds"] >= 0
    assert "flag" not in cum and "label" not in cum and "bad" not in cum
    assert report["changed_files"] == ["agent-reported.txt", "b.txt"]
    assert report["sandbox_violations"] == []
    assert report["recovery_attempts"] == []
    assert len(report["verification_results"]) == 1
    assert report["verification_results"][0]["passed"] is True
    assert report["checkpoint_info"]["is_git_repo"] is False
    assert report["started_at"] and report["finished_at"]
    for absent in ("review", "git_state_violations", "budget_exceeded",
                   "mutation", "auto_probes", "auto_rollback"):
        assert absent not in report
    audit_dir = Path(report["audit_dir"])
    saved = json.loads((audit_dir / "report.json").read_text(
        encoding="utf-8"))
    assert saved["status"] == "success"
    assert saved["cumulative_usage"]["send_count"] == 2
    events = _events(project, report)
    assert any(e["kind"] == "backup" for e in events)
    manifest = [e for e in events if e["kind"] == "manifest_diff"][-1]
    assert manifest["added"] == ["b.txt"]
    assert manifest["modified"] == [] and manifest["deleted"] == []
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "success"


def test_run_manifest_snapshot_failure_is_tolerated(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(
        orch_mod, "snapshot_manifest",
        lambda p: (_ for _ in ()).throw(OSError("manifest failed")))
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(audit_dir=".tether/sessions"),
                        project, session_id="manifestfail1")
    report = orch.run(_mission())
    assert report["status"] == "success"
    assert report["changed_files"] == []
    events = _events(project, report)
    assert not any(e["kind"] == "manifest_diff" for e in events)
    assert events[-1]["kind"] == "session_end"


def test_run_sandbox_mode_advisory_only_in_warn_mode(tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(allowed_paths=["**"])
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True), project,
        session_id="advisory01")
    with caplog.at_level("WARNING"):
        report = orch.run(mission)
    assert report["status"] == "success"
    events = _events(project, report)
    advisory = [e for e in events if e["kind"] == "sandbox_mode_advisory"]
    assert len(advisory) == 1
    assert advisory[0]["sandbox_mode"] == "warn"
    assert advisory[0]["allowed_paths"] == ["**"]
    assert "allowed_paths is set but sandbox_mode is 'warn'" in caplog.text

    project2 = tmp_path / "proj2"
    project2.mkdir()
    orch2 = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions", dry_run=True,
        sandbox_mode="enforce"), project2, session_id="advisory02")
    report2 = orch2.run(mission)
    assert report2["status"] == "success"
    events2 = _events(project2, report2)
    assert not any(e["kind"] == "sandbox_mode_advisory" for e in events2)


def test_persist_and_mutation_detail_write_oserrors_are_swallowed(
        tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    base = _git_repo(repo)
    (repo / "f.txt").write_text("changed\n", encoding="utf-8")
    audit = _audit(tmp_path / "nonrepo")
    orch = _orch(repo)

    def boom_bytes(self, data):
        raise OSError("disk full")

    monkeypatch.setattr(orch_mod.Path, "write_bytes", boom_bytes)
    orch._persist_change_artifact(
        audit, CheckpointInfo(is_git_repo=True, original_head=base), None)
    assert not (audit.dir / "patch.diff").exists()
    events_path = audit.dir / "events.jsonl"
    events = [] if not events_path.exists() else [
        json.loads(line) for line in events_path.read_text(
            encoding="utf-8").splitlines()]
    assert not any(e["kind"] == "change_capture" for e in events)

    project = tmp_path / "proj"
    project.mkdir()
    audit2 = _audit(project)
    orch2 = _orch(project)
    monkeypatch.setattr(
        orch_mod, "run_mutation_testing",
        lambda *a, **k: MutationSummary(total=0))
    monkeypatch.setattr(
        orch_mod.Path, "write_text",
        lambda self, *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    summary, mutants = orch2._run_mutation_check(
        audit2, _mission(), MutationSpec(enabled=True), ["x.py"], 5)
    assert summary.target_source == "changed" and mutants == []
    events2 = [json.loads(line) for line in
               (audit2.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert events2[-1]["kind"] == "mutation"
