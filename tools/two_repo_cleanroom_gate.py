#!/usr/bin/env python3
"""Fresh-clone two-repository (tether/QED) clean-room gate.

Creates a throwaway workspace, clones ONLY the local tether and QED Git
repositories there, rejects any sibling project directory, and runs the
pinned Tether and QED verification gates in the isolated clones. All
subprocesses are invoked with ``shell=False`` and failures fail closed with a
nonzero exit status, naming the failing command and its nonzero output.

Helpers are importable so unit tests can exercise every failure mode without
running the full repository suites.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Mapping, Sequence

REPO_LABELS = ("tether", "QED")
SIBLING_PROJECT_DIRS = (
    "ProjectAurelius",
    "VeriTrial",
    "DRIFT",
    "Emergentia",
)
LEAN_TOOLCHAIN = "leanprover/lean4:v4.33.0"
LEAN_VERSION_NEEDLE = "4.33.0"
LEAN_TOOLCHAIN_FILE = "lean-toolchain"
QED_REQUIRED_TESTS = (
    "test_axiom_audit.py",
    "test_semantic_closure.py",
    "test_pipeline.py",
)
QED_OPTIONAL_TESTS = ("test_semantic_binding.py",)
TETHER_COMMANDS: tuple[tuple[str, ...], ...] = (
    ("python3", "-m", "pytest", "-q", "-p", "no:cacheprovider"),
    ("ruff", "check", "src", "tests"),
    ("mypy", "src/tether"),
)
_HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")

CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


class GateError(RuntimeError):
    """A fail-closed gate failure that must abort the run nonzero."""


class CommandFailure(GateError):
    """A shell-free command failed; carries the command and its output."""

    def __init__(
        self,
        argv: Sequence[str],
        returncode: int,
        stdout: str | None = None,
        stderr: str | None = None,
        cwd: Path | None = None,
    ) -> None:
        self.argv = list(argv)
        self.command = shlex.join(self.argv)
        self.returncode = returncode
        self.stdout = stdout or ""
        self.stderr = stderr or ""
        self.cwd = cwd
        output = _combined_output(self.stdout, self.stderr)
        lines = [
            f"command failed (exit {returncode}): {self.command}",
        ]
        if cwd is not None:
            lines.append(f"cwd: {cwd}")
        lines.append("nonzero output:")
        lines.append(output if output else "(no output)")
        super().__init__("\n".join(lines))


def _combined_output(stdout: str | None, stderr: str | None) -> str:
    parts: list[str] = []
    if stdout and stdout.strip():
        parts.append(stdout.rstrip("\n"))
    if stderr and stderr.strip():
        parts.append(stderr.rstrip("\n"))
    return "\n".join(parts)


def _invoke_runner(
    runner: CommandRunner,
    argv: Sequence[str],
    *,
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Invoke an injected/default command runner and enforce nonzero failure."""
    command = [str(part) for part in argv]
    try:
        proc = runner(command, cwd=cwd, env=dict(env) if env is not None else None)
    except CommandFailure:
        raise
    except GateError:
        raise
    except OSError as exc:
        raise CommandFailure(
            command, 127, stdout="", stderr=str(exc), cwd=cwd
        ) from exc
    if not isinstance(proc, subprocess.CompletedProcess):
        # Accept lightweight CompletedProcess-like fakes in unit tests.
        for attr in ("returncode", "stdout", "stderr"):
            if not hasattr(proc, attr):
                raise GateError(
                    f"command runner returned invalid result for "
                    f"{shlex.join(command)}: missing {attr}"
                )
    if proc.returncode != 0:
        raise CommandFailure(
            command,
            proc.returncode,
            stdout=getattr(proc, "stdout", "") or "",
            stderr=getattr(proc, "stderr", "") or "",
            cwd=cwd,
        )
    return proc


def run_command(
    argv: Sequence[str],
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a shell-free command; return on exit 0, else raise CommandFailure."""
    command = [str(part) for part in argv]
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd) if cwd is not None else None,
            env=dict(env) if env is not None else None,
            capture_output=True,
            text=True,
            check=False,
            shell=False,
        )
    except OSError as exc:
        raise CommandFailure(
            command, 127, stdout="", stderr=str(exc), cwd=cwd
        ) from exc
    if proc.returncode != 0:
        raise CommandFailure(
            command,
            proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            cwd=cwd,
        )
    return proc


def git_head(repo: Path, runner: CommandRunner = run_command) -> str:
    """Resolve a repository's HEAD commit, failing closed if invalid."""
    proc = _invoke_runner(
        runner, ["git", "-C", str(repo), "rev-parse", "HEAD"]
    )
    head = (proc.stdout or "").strip()
    if not _HEX40.match(head):
        raise GateError(
            f"git rev-parse HEAD returned invalid HEAD for {repo}: {head!r}"
        )
    return head.lower()


def clone_repository(
    source: Path,
    destination: Path,
    runner: CommandRunner = run_command,
) -> None:
    """Clone one local repository with --no-hardlinks --quiet."""
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_dir():
        raise GateError(f"source repository is not a directory: {source_path}")
    _invoke_runner(
        runner,
        [
            "git",
            "clone",
            "--no-hardlinks",
            "--quiet",
            str(source_path),
            str(destination),
        ],
    )


def verify_clone(
    source: Path,
    clone: Path,
    label: str,
    runner: CommandRunner = run_command,
) -> str:
    """Verify the clone HEAD matches the source HEAD and its tree is clean."""
    source_head = git_head(Path(source), runner=runner)
    clone_head = git_head(Path(clone), runner=runner)
    if source_head != clone_head:
        raise GateError(
            f"{label} clone HEAD mismatch: source HEAD {source_head} != "
            f"clone HEAD {clone_head}"
        )
    proc = _invoke_runner(
        runner, ["git", "-C", str(clone), "status", "--porcelain"]
    )
    dirty = (proc.stdout or "").strip()
    if dirty:
        first = dirty.splitlines()[0]
        raise GateError(
            f"{label} clone tree is dirty after clone: {first!r}"
        )
    return clone_head


def assert_no_sibling_projects(workspace: Path) -> None:
    """Fail closed if the temp workspace contains a forbidden sibling dir."""
    root = Path(workspace)
    offenders = [
        name
        for name in SIBLING_PROJECT_DIRS
        if os.path.lexists(root / name)
    ]
    if offenders:
        raise GateError(
            "sibling project directories present in clean-room workspace "
            f"{root}: {', '.join(offenders)}"
        )


# Compatibility aliases: intuitive helper names for external/unit callers.
assert_no_sibling_directories = assert_no_sibling_projects
clone_repo = clone_repository


def assert_lean_toolchain_file(qed_root: Path) -> None:
    """Require QED's lean-toolchain file to pin the exact expected release."""
    path = Path(qed_root) / LEAN_TOOLCHAIN_FILE
    try:
        actual = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise GateError(
            f"cannot read {LEAN_TOOLCHAIN_FILE} in {qed_root}: {exc}"
        ) from exc
    if actual != LEAN_TOOLCHAIN:
        raise GateError(
            f"{LEAN_TOOLCHAIN_FILE} mismatch: expected {LEAN_TOOLCHAIN!r}, "
            f"got {actual!r}"
        )


def verify_lean_version(
    qed_root: Path,
    runner: CommandRunner = run_command,
    home: Path | None = None,
) -> str:
    """Run ``lean --version`` with ~/.elan/bin prepended to PATH and pin it."""
    elan_bin = (Path(home) if home is not None else Path.home()) / ".elan" / "bin"
    env = os.environ.copy()
    existing = env.get("PATH", "")
    env["PATH"] = (
        f"{elan_bin}{os.pathsep}{existing}" if existing else str(elan_bin)
    )
    proc = _invoke_runner(
        runner,
        ["lean", "--version"],
        cwd=Path(qed_root),
        env=env,
    )
    output = _combined_output(proc.stdout, proc.stderr).strip()
    if LEAN_VERSION_NEEDLE not in output:
        raise GateError(
            "Lean toolchain version mismatch: `lean --version` output must "
            f"contain {LEAN_VERSION_NEEDLE!r}; got {output!r}"
        )
    return output


def assert_lean_toolchain(
    qed_root: Path,
    runner: CommandRunner = run_command,
    home: Path | None = None,
) -> str:
    """Verify both lean-toolchain text and the pinned live lean version."""
    assert_lean_toolchain_file(qed_root)
    return verify_lean_version(qed_root, runner=runner, home=home)


check_toolchain = assert_lean_toolchain


def qed_test_command(qed_root: Path) -> list[str]:
    """Build the QED pytest argv, adding test_semantic_binding.py if present."""
    files = list(QED_REQUIRED_TESTS)
    for optional in QED_OPTIONAL_TESTS:
        if (Path(qed_root) / optional).is_file():
            files.append(optional)
    return [
        "python3",
        "-m",
        "pytest",
        *files,
        "-q",
        "-p",
        "no:cacheprovider",
    ]


def run_tether_checks(
    tether_clone: Path,
    *,
    skip_tests: bool = False,
    runner: CommandRunner = run_command,
) -> None:
    """Run pytest, ruff, and mypy in the tether clone."""
    if skip_tests:
        return
    for argv in TETHER_COMMANDS:
        _invoke_runner(runner, argv, cwd=Path(tether_clone))


def run_qed_checks(
    qed_clone: Path,
    *,
    skip_tests: bool = False,
    runner: CommandRunner = run_command,
    home: Path | None = None,
) -> None:
    """Verify the pinned Lean toolchain and run the QED core test files."""
    assert_lean_toolchain(qed_clone, runner=runner, home=home)
    if skip_tests:
        return
    _invoke_runner(
        runner,
        qed_test_command(qed_clone),
        cwd=Path(qed_clone),
    )


def run_cleanroom_gate(
    tether_root: Path = Path("."),
    qed_root: Path = Path("../QED"),
    *,
    skip_tests: bool = False,
    runner: CommandRunner = run_command,
    home: Path | None = None,
) -> tuple[str, str]:
    """Clone only tether/QED into a fresh temp workspace and run all gates.

    Returns ``(tether_clone_head, qed_clone_head)``. The temp workspace is
    removed in ``finally`` on both success and failure.
    """
    try:
        workspace = Path(tempfile.mkdtemp(
            prefix="tether-two-repo-cleanroom-"
        ))
    except OSError as exc:
        raise GateError(f"cannot create fresh temp workspace: {exc}") from exc
    try:
        tether_clone = workspace / "tether"
        qed_clone = workspace / "QED"
        clone_repository(
            Path(tether_root), tether_clone, runner=runner
        )
        clone_repository(Path(qed_root), qed_clone, runner=runner)
        assert_no_sibling_projects(workspace)
        tether_head = verify_clone(
            Path(tether_root), tether_clone, "tether", runner=runner
        )
        qed_head = verify_clone(
            Path(qed_root), qed_clone, "QED", runner=runner
        )
        run_tether_checks(
            tether_clone, skip_tests=skip_tests, runner=runner
        )
        run_qed_checks(
            qed_clone,
            skip_tests=skip_tests,
            runner=runner,
            home=home,
        )
        return tether_head, qed_head
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


# Alias for callers that prefer the shorter name.
run_gate = run_cleanroom_gate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tether-root",
        default=".",
        help="local tether repository to clone (default: .)",
    )
    parser.add_argument(
        "--qed-root",
        default="../QED",
        help="local QED repository to clone (default: ../QED)",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help=(
            "skip repository pytest/ruff/mypy commands for fast unit planning; "
            "still verifies clones, sibling absence, and the Lean toolchain pin"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        tether_head, qed_head = run_cleanroom_gate(
            Path(args.tether_root),
            Path(args.qed_root),
            skip_tests=bool(args.skip_tests),
        )
    except GateError as exc:
        print(f"CLEANROOM GATE FAILED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # fail closed on unexpected errors
        print(
            f"CLEANROOM GATE FAILED: unexpected error: {exc!r}",
            file=sys.stderr,
        )
        return 1
    print(f"tether clone HEAD: {tether_head}")
    print(f"QED clone HEAD: {qed_head}")
    print("TWO REPO CLEANROOM OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
