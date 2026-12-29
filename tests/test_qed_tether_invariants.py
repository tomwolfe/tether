"""Phase E: gated QED proofs for Tether invariants."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QED_ROOT = ROOT.parent / "QED"
INVARIANTS_PATH = QED_ROOT / "TetherInvariants.lean"
EXPECTED_THEOREMS = (
    "tether_retry_allowed_iff",
    "tether_retry_allowed_succ",
    "tether_kill_rate_denominator_ge_killed",
    "tether_oscillation_count_monotone",
    "tether_wall_budget_breached_iff",
    "tether_send_budget_breached_iff",
    "tether_usage_budget_breached_iff",
    "tether_oscillation_repeated_iff",
)
EXPECTED_DEFS = (
    "tetherRetryAllowed",
    "tetherKillRateDenominator",
    "tetherOscillationCount",
    "tetherWallBudgetBreached",
    "tetherSendBudgetBreached",
    "tetherUsageBudgetBreached",
    "tetherOscillationRepeated",
)


def _require_qed() -> Path:
    assert QED_ROOT.is_dir(), f"sibling QED repo missing: {QED_ROOT}"
    assert INVARIANTS_PATH.is_file(), f"missing {INVARIANTS_PATH}"
    return QED_ROOT


def test_tether_invariants_declares_exactly_gated_theorems() -> None:
    _require_qed()
    source = INVARIANTS_PATH.read_text(encoding="utf-8")
    theorem_names = re.findall(
        r"^\s*theorem\s+([A-Za-z_][A-Za-z0-9_']*)",
        source,
        flags=re.MULTILINE,
    )
    assert sorted(theorem_names) == sorted(EXPECTED_THEOREMS), (
        f"expected exactly {list(EXPECTED_THEOREMS)}, found {theorem_names}"
    )


def test_tether_invariants_declares_expected_defs() -> None:
    _require_qed()
    source = INVARIANTS_PATH.read_text(encoding="utf-8")
    for name in EXPECTED_DEFS:
        assert re.search(
            rf"^\s*def\s+{re.escape(name)}\b",
            source,
            flags=re.MULTILINE,
        ), f"missing def {name} in {INVARIANTS_PATH}"


def test_kernel_python_vs_lean_differential(tmp_path: Path) -> None:
    from tether import kernel

    _require_qed()
    env = os.environ.copy()
    elan_bin = str(Path.home() / ".elan" / "bin")
    env["PATH"] = elan_bin + os.pathsep + env.get("PATH", "")

    lean_path = shutil.which("lean", path=env["PATH"])
    if lean_path is None:
        elan_path = shutil.which("elan", path=env["PATH"])
        assert elan_path is not None, "neither lean nor elan found on PATH"
        probe = subprocess.run(
            [elan_path, "which", "lean"],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )
        assert probe.returncode == 0 and probe.stdout.strip(), (
            f"failed to resolve lean via elan: {probe.stdout}\\n{probe.stderr}"
        )
        lean_path = probe.stdout.strip()
    assert Path(lean_path).is_file(), f"lean binary missing: {lean_path}"

    def _has_init_omega(binary: str) -> bool:
        prefixed = subprocess.run(
            [binary, "--print-prefix"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )
        if prefixed.returncode != 0 or not prefixed.stdout.strip():
            return False
        lean_lib = Path(prefixed.stdout.strip()) / "lib" / "lean"
        return (lean_lib / "Init" / "Omega.olean").is_file()

    if not _has_init_omega(lean_path):
        toolchains = Path.home() / ".elan" / "toolchains"
        candidates: list[tuple[tuple[int, ...], str]] = []
        if toolchains.is_dir():
            for toolchain in toolchains.iterdir():
                binary = toolchain / "bin" / "lean"
                if (
                    binary.is_file()
                    and (toolchain / "lib" / "lean" / "Init" / "Omega.olean").is_file()
                ):
                    version = tuple(int(part) for part in re.findall(r"\d+", toolchain.name))
                    candidates.append((version, str(binary)))
        candidates.sort()
        assert candidates, (
            f"lean at {lean_path} cannot import Init.Omega and no elan "
            "toolchain with Init.Omega was found"
        )
        lean_path = candidates[-1][1]

    wall_cases = (
        (0, 0),
        (1, 0),
        (0, 1),
        (5, 5),
        (4, 5),
        (5, 4),
        (10, 5),
    )
    send_cases = (
        (0, 0, True),
        (0, 0, False),
        (1, 0, True),
        (0, 1, True),
        (1, 1, True),
        (1, 1, False),
        (2, 1, True),
        (1, 2, True),
    )
    usage_cases = (
        (0, 0),
        (1, 0),
        (0, 1),
        (5, 5),
        (4, 5),
        (5, 4),
        (10, 5),
    )
    oscillation_cases = (0, 1, 2, 3, 4, 10, 25)

    eval_lines: list[str] = []
    expected: list[bool | int] = []
    for wall, max_wall in wall_cases:
        eval_lines.append(f"#eval tetherWallBudgetBreached {wall} {max_wall}")
        expected.append(kernel.wall_budget_breached(wall, max_wall))
    for sends, max_sends, include in send_cases:
        eval_lines.append(
            "#eval tetherSendBudgetBreached "
            f"{sends} {max_sends} {'true' if include else 'false'}"
        )
        expected.append(kernel.send_budget_breached(sends, max_sends, include))
    for observed, ceiling in usage_cases:
        eval_lines.append(f"#eval tetherUsageBudgetBreached {observed} {ceiling}")
        expected.append(kernel.usage_budget_breached(observed, ceiling))
    for count in oscillation_cases:
        eval_lines.append(f"#eval tetherOscillationRepeated {count}")
        expected.append(kernel.oscillation_repeated(count))
    retry_cases = ((0, 0), (0, 1), (1, 1), (1, 2), (5, 6), (6, 5))
    denom_cases = ((0, 0), (1, 0), (0, 1), (5, 7), (13, 21), (100, 1))
    osc_count_cases = ((0, 0), (1, 0), (0, 1), (2, 3), (13, 21), (100, 1))
    for attempt, max_attempts in retry_cases:
        eval_lines.append(f"#eval tetherRetryAllowed {attempt} {max_attempts}")
        expected.append(kernel.retry_allowed(attempt, max_attempts))
    for killed, survived in denom_cases:
        eval_lines.append(f"#eval tetherKillRateDenominator {killed} {survived}")
        expected.append(kernel.kill_rate_denominator(killed, survived))
    for previous, next_count in osc_count_cases:
        eval_lines.append(f"#eval tetherOscillationCount {previous} {next_count}")
        expected.append(kernel.oscillation_count(previous, next_count))

    source = INVARIANTS_PATH.read_text(encoding="utf-8")
    script = tmp_path / "TetherInvariantsDifferential.lean"
    script.write_text(
        source.rstrip("\n") + "\n\n" + "\n".join(eval_lines) + "\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [lean_path, str(script)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )
    assert result.returncode == 0, (
        f"lean failed: rc={result.returncode}\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )

    ansi = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
    actual: list[bool | int] = []
    for raw_line in ansi.sub("", result.stdout).splitlines():
        line = raw_line.strip()
        if line in ("true", "false"):
            actual.append(line == "true")
        elif re.fullmatch(r"-?\d+", line):
            actual.append(int(line))

    assert len(actual) == len(expected), (
        f"lean bool count mismatch: expected {len(expected)}, got {len(actual)}\n"
        f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    mismatches = [
        f"case {index}: lean={lean_value} python={python_value}"
        for index, (lean_value, python_value) in enumerate(zip(actual, expected))
        if lean_value != python_value
    ]
    assert not mismatches, "Lean/Python differential mismatches:\n" + "\n".join(
        mismatches
    )


def test_qed_tether_invariants_pytest() -> None:
    qed = _require_qed()
    command = [
        sys.executable,
        "-m",
        "pytest",
        "test_tether_invariants.py",
        "-q",
        "-p",
        "no:cacheprovider",
    ]
    result = subprocess.run(
        command,
        cwd=qed,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0 and "passed" in result.stdout, (
        f"command failed: {command}\n"
        f"returncode={result.returncode}\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )


def test_qed_tether_invariants_axiom_audit() -> None:
    qed = _require_qed()
    command = [
        sys.executable,
        "axiom_audit.py",
        "TetherInvariants.lean",
        "--repo-root",
        ".",
    ]
    result = subprocess.run(
        command,
        cwd=qed,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, (
        f"command failed: {command}\n"
        f"returncode={result.returncode}\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )
