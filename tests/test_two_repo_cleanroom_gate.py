"""Fast deterministic unit tests for tools/two_repo_cleanroom_gate.py.

All repositories are tiny temporary git repos. Verification commands and the
Lean toolchain are injected through the gate's helper runner, so these tests
never run the full tether/QED suites.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import two_repo_cleanroom_gate as gate  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, (
        f"git {' '.join(args)} failed in {repo}: {proc.stderr}\n{proc.stdout}"
    )
    return proc.stdout.strip()


def _init_repo(repo: Path, files: dict[str, str] | None = None) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    payload = dict(files or {"README.md": "initial\n"})
    for rel, content in payload.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "tether-test@example.invalid")
    _git(repo, "config", "user.name", "Tether Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    return _git(repo, "rev-parse", "HEAD")


def _make_repo_pair(tmp_path: Path) -> tuple[Path, Path, str, str]:
    tether = tmp_path / "source" / "tether"
    qed = tmp_path / "source" / "QED"
    tether_head = _init_repo(
        tether, {"src/tether/__init__.py": "VALUE = 1\n"}
    )
    qed_head = _init_repo(
        qed,
        {
            "lean-toolchain": gate.LEAN_TOOLCHAIN + "\n",
            "test_axiom_audit.py": "def test_ok():\n    assert True\n",
            "test_semantic_closure.py": "def test_ok():\n    assert True\n",
            "test_pipeline.py": "def test_ok():\n    assert True\n",
            "test_semantic_binding.py": "def test_ok():\n    assert True\n",
        },
    )
    return tether, qed, tether_head, qed_head


def _fake_runner(
    *,
    fail=None,
    lean_version: str = "4.33.0",
    record: list[tuple[list[str], Path | None, dict[str, str] | None]] | None = None,
):
    """Delegate git to the real runner; fake tests/ruff/mypy/lean."""

    def runner(argv, cwd=None, env=None):
        command = list(argv)
        if command and command[0] == "git":
            return gate.run_command(command, cwd=cwd, env=env)
        if record is not None:
            record.append((command, Path(cwd) if cwd is not None else None, env))
        if fail is not None and fail(command, cwd):
            return subprocess.CompletedProcess(
                command,
                9,
                "FAILED-STDOUT-MARKER\n",
                "FAILED-STDERR-MARKER\n",
            )
        if command[:2] == ["lean", "--version"]:
            return subprocess.CompletedProcess(
                command,
                0,
                f"Lean (version {lean_version}, commit deadbeef, Release)\n",
                "",
            )
        return subprocess.CompletedProcess(command, 0, "ok\n", "")

    return runner


def _invoke_main(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tether: Path,
    qed: Path,
    runner,
    *extra_args: str,
) -> tuple[int, str, str]:
    original = gate.run_cleanroom_gate

    def injected(
        tether_root=Path("."),
        qed_root=Path("../QED"),
        *,
        skip_tests=False,
        **_ignored,
    ):
        return original(
            tether_root,
            qed_root,
            skip_tests=skip_tests,
            runner=runner,
        )

    monkeypatch.setattr(gate, "run_cleanroom_gate", injected)
    rc = gate.main(
        [
            "--tether-root",
            str(tether),
            "--qed-root",
            str(qed),
            *extra_args,
        ]
    )
    captured = capsys.readouterr()
    return rc, captured.out, captured.err


def test_clone_failure_fails_closed_and_cleans_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch
):
    tether, qed, _, _ = _make_repo_pair(tmp_path)
    bad_qed = tmp_path / "not_a_git_repo"
    bad_qed.mkdir()
    created: list[Path] = []
    real_mkdtemp = gate.tempfile.mkdtemp

    def tracking_mkdtemp(*args, **kwargs):
        path = Path(real_mkdtemp(*args, **kwargs))
        created.append(path)
        return str(path)

    monkeypatch.setattr(gate.tempfile, "mkdtemp", tracking_mkdtemp)
    rc = gate.main(
        [
            "--tether-root",
            str(tether),
            "--qed-root",
            str(bad_qed),
            "--skip-tests",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert "git clone --no-hardlinks --quiet" in captured.err
    assert "command failed" in captured.err
    assert "TWO REPO CLEANROOM OK" not in captured.out + captured.err
    assert created and all(not path.exists() for path in created)


def test_sibling_repository_present_fails_closed(tmp_path: Path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "ProjectAurelius").mkdir()
    with pytest.raises(gate.GateError, match="ProjectAurelius"):
        gate.assert_no_sibling_projects(workspace)


def test_run_gate_rejects_sibling_created_in_temp_workspace(
    tmp_path: Path, monkeypatch
):
    tether, qed, _, _ = _make_repo_pair(tmp_path)
    real_clone = gate.clone_repository

    def clone_and_plant(source, destination, runner=gate.run_command):
        real_clone(source, destination, runner=runner)
        if Path(destination).name == "QED":
            (Path(destination).parent / "DRIFT").mkdir()

    monkeypatch.setattr(gate, "clone_repository", clone_and_plant)
    with pytest.raises(gate.GateError, match="DRIFT"):
        gate.run_cleanroom_gate(
            tether,
            qed,
            skip_tests=True,
            runner=_fake_runner(),
        )


@pytest.mark.parametrize("name", gate.SIBLING_PROJECT_DIRS)
def test_each_forbidden_sibling_directory_fails_closed(
    tmp_path: Path, name: str
):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / name).mkdir()
    with pytest.raises(gate.GateError, match=name):
        gate.assert_no_sibling_projects(workspace)


def test_command_failure_propagates_nonzero_output(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch,
):
    tether, qed, _, _ = _make_repo_pair(tmp_path)

    def fail_ruff(command, cwd):
        return command[:2] == ["ruff", "check"]

    rc, out, err = _invoke_main(
        monkeypatch,
        capsys,
        tether,
        qed,
        _fake_runner(fail=fail_ruff),
    )
    combined = out + err
    assert rc == 1
    assert "ruff check src tests" in err
    assert "FAILED-STDOUT-MARKER" in err
    assert "FAILED-STDERR-MARKER" in err
    assert "command failed (exit 9)" in err
    assert "TWO REPO CLEANROOM OK" not in combined


def test_head_mismatch_fails_closed(tmp_path: Path):
    tether, _, _, _ = _make_repo_pair(tmp_path)
    clone = tmp_path / "clone"
    gate.clone_repository(tether, clone)
    assert gate.verify_clone(tether, clone, "tether") == gate.git_head(tether)

    (tether / "new.txt").write_text("advanced source\n", encoding="utf-8")
    _git(tether, "add", "new.txt")
    _git(tether, "commit", "-q", "-m", "advance source")
    with pytest.raises(gate.GateError, match="HEAD mismatch"):
        gate.verify_clone(tether, clone, "tether")


def test_dirty_clone_fails_closed(tmp_path: Path):
    tether, _, _, _ = _make_repo_pair(tmp_path)
    clone = tmp_path / "clone"
    gate.clone_repository(tether, clone)
    (clone / "dirty.txt").write_text("uncommitted\n", encoding="utf-8")
    with pytest.raises(gate.GateError, match="dirty"):
        gate.verify_clone(tether, clone, "tether")


def test_toolchain_file_mismatch_fails_closed(tmp_path: Path):
    qed = tmp_path / "QED"
    _init_repo(
        qed, {"lean-toolchain": "leanprover/lean4:v4.32.0\n"}
    )
    with pytest.raises(gate.GateError, match="lean-toolchain"):
        gate.assert_lean_toolchain_file(qed)


def test_toolchain_version_mismatch_fails_closed(tmp_path: Path):
    qed = tmp_path / "QED"
    _init_repo(
        qed, {"lean-toolchain": gate.LEAN_TOOLCHAIN + "\n"}
    )
    with pytest.raises(gate.GateError, match="Lean toolchain version mismatch"):
        gate.verify_lean_version(
            qed,
            runner=_fake_runner(lean_version="4.33.1"),
            home=tmp_path / "home",
        )


def test_toolchain_missing_fails_closed(tmp_path: Path):
    qed = tmp_path / "QED"
    _init_repo(
        qed, {"lean-toolchain": gate.LEAN_TOOLCHAIN + "\n"}
    )

    def missing_lean(command, cwd=None, env=None):
        raise gate.CommandFailure(
            command, 127, stderr="lean: command not found", cwd=cwd
        )

    with pytest.raises(gate.CommandFailure, match="lean --version"):
        gate.verify_lean_version(
            qed, runner=missing_lean, home=tmp_path / "home"
        )


def test_success_prints_heads_and_marker_with_all_commands(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch,
):
    tether, qed, tether_head, qed_head = _make_repo_pair(tmp_path)
    record: list[
        tuple[list[str], Path | None, dict[str, str] | None]
    ] = []
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    rc, out, err = _invoke_main(
        monkeypatch,
        capsys,
        tether,
        qed,
        _fake_runner(record=record),
    )
    assert rc == 0, err
    assert f"tether clone HEAD: {tether_head}" in out
    assert f"QED clone HEAD: {qed_head}" in out
    assert "TWO REPO CLEANROOM OK" in out
    commands = [command for command, _, _ in record]
    assert list(gate.TETHER_COMMANDS[0]) in commands
    assert list(gate.TETHER_COMMANDS[1]) in commands
    assert list(gate.TETHER_COMMANDS[2]) in commands
    qed_cmd = next(
        command for command in commands
        if command[:3] == ["python3", "-m", "pytest"]
        and "test_pipeline.py" in command
    )
    for name in gate.QED_REQUIRED_TESTS:
        assert name in qed_cmd
    assert "test_semantic_binding.py" in qed_cmd
    assert qed_cmd[-3:] == ["-q", "-p", "no:cacheprovider"]
    assert ["lean", "--version"] in commands
    lean_env = next(
        env for command, _, env in record
        if command == ["lean", "--version"]
    )
    assert lean_env is not None
    assert lean_env["PATH"].startswith(
        str(home / ".elan" / "bin") + os.pathsep
    )


def test_skip_tests_skips_suites_but_still_pins_toolchain(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch,
):
    tether, qed, _, _ = _make_repo_pair(tmp_path)
    record: list[
        tuple[list[str], Path | None, dict[str, str] | None]
    ] = []
    rc, out, err = _invoke_main(
        monkeypatch,
        capsys,
        tether,
        qed,
        _fake_runner(record=record),
        "--skip-tests",
    )
    assert rc == 0, err
    assert "TWO REPO CLEANROOM OK" in out
    commands = [command for command, _, _ in record]
    assert commands == [["lean", "--version"]]


@pytest.mark.parametrize(
    "case",
    [
        "tether-pytest",
        "ruff",
        "mypy",
        "qed-pytest",
        "lean-version",
    ],
)
def test_success_marker_only_when_every_command_passes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch,
    case: str,
):
    tether, qed, _, _ = _make_repo_pair(tmp_path)

    def fail(command, cwd):
        label = Path(cwd).name if cwd is not None else ""
        if case == "tether-pytest":
            return label == "tether" and command[:3] == [
                "python3", "-m", "pytest"
            ]
        if case == "ruff":
            return command[:2] == ["ruff", "check"]
        if case == "mypy":
            return command[:2] == ["mypy", "src/tether"]
        if case == "qed-pytest":
            return label == "QED" and command[:3] == [
                "python3", "-m", "pytest"
            ]
        return command == ["lean", "--version"]

    rc, out, err = _invoke_main(
        monkeypatch,
        capsys,
        tether,
        qed,
        _fake_runner(fail=fail),
    )
    combined = out + err
    assert rc == 1
    assert "FAILED-STDOUT-MARKER" in err
    assert "TWO REPO CLEANROOM OK" not in combined
