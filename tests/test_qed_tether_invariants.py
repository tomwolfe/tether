"""Phase E: gated QED proofs for Tether invariants."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QED_ROOT = ROOT.parent / "QED"
INVARIANTS_PATH = QED_ROOT / "TetherInvariants.lean"
EXPECTED_THEOREMS = (
    "tether_budget_accounting",
    "tether_retry_bounds",
    "tether_objective_vector_computation",
    "tether_kill_rate_arithmetic",
    "tether_retry_allowed_iff",
    "tether_retry_allowed_succ",
    "tether_kill_rate_denominator_ge_killed",
    "tether_budget_remaining_zero_when_spent_exceeds",
    "tether_oscillation_count_monotone",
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
