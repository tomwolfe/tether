#!/usr/bin/env python3
"""Fail-closed total-complexity accounting for two-repository evidence.

Counts exact ``str.splitlines()`` lines of existing UTF-8 files at the live
tether and QED trees, grouped into deterministic categories.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

SCHEMA = "complexity-accounting/v3"
CATEGORY_NAMES = (
    "core",
    "scripts",
    "tools",
    "tests",
    "equivalence_registries",
    "mission_files",
)
_QED_CORE_FILES = (
    "parser.py",
    "agentic_pipeline.py",
    "tactic_selection.py",
    "lean_invocation.py",
    "lean_audit.py",
    "axiom_audit.py",
    "claim_binding.py",
    "artifact_guard.py",
)
_QED_ROOT_TEST_FILES = (
    "run_tests.py",
    "run_killrate.py",
    "conftest.py",
)


class ComplexityAccountingError(RuntimeError):
    """A fail-closed complexity accounting error."""


def _recursive_files(base: Path, suffix: str, label: str) -> list[Path]:
    if not base.is_dir():
        return []
    found: list[Path] = []

    def _onerror(exc: OSError) -> None:
        raise ComplexityAccountingError(
            f"{label}: cannot scan {base}: {exc}"
        ) from exc

    try:
        for dirpath, dirnames, filenames in os.walk(
            base, onerror=_onerror
        ):
            dirnames.sort()
            for name in sorted(filenames):
                if not name.endswith(suffix):
                    continue
                candidate = Path(dirpath) / name
                if candidate.is_file():
                    found.append(candidate)
    except ComplexityAccountingError:
        raise
    except OSError as exc:
        raise ComplexityAccountingError(
            f"{label}: cannot scan {base}: {exc}"
        ) from exc
    return sorted(found, key=str)


def _glob_files(base: Path, pattern: str, label: str) -> list[Path]:
    if not base.is_dir():
        return []
    try:
        found = [path for path in base.glob(pattern) if path.is_file()]
    except OSError as exc:
        raise ComplexityAccountingError(
            f"{label}: cannot scan {base}: {exc}"
        ) from exc
    return sorted(found, key=str)


def _named_files(
    base: Path, names: tuple[str, ...], label: str
) -> list[Path]:
    if not base.is_dir():
        return []
    found: list[Path] = []
    for name in names:
        candidate = base / name
        try:
            if candidate.is_file():
                found.append(candidate)
        except OSError as exc:
            raise ComplexityAccountingError(
                f"{label}: cannot inspect {candidate}: {exc}"
            ) from exc
    return sorted(found, key=str)


def _category_paths(
    tether_root: Path,
    qed_root: Path,
    category: str,
) -> list[Path]:
    if category == "core":
        paths = _recursive_files(
            tether_root / "src" / "tether", ".py", "core tether"
        )
        paths.extend(
            _named_files(qed_root, _QED_CORE_FILES, "core QED")
        )
    elif category == "scripts":
        paths = _recursive_files(
            tether_root / "scripts", ".py", "scripts tether"
        )
        paths.extend(
            _recursive_files(
                qed_root / "scripts", ".py", "scripts QED"
            )
        )
    elif category == "tools":
        paths = _recursive_files(
            tether_root / "tools", ".py", "tools tether"
        )
        paths.extend(
            _recursive_files(qed_root / "tools", ".py", "tools QED")
        )
    elif category == "tests":
        paths = _recursive_files(
            tether_root / "tests", ".py", "tests tether"
        )
        paths.extend(
            _glob_files(qed_root, "test_*.py", "tests QED")
        )
        paths.extend(
            _named_files(
                qed_root, _QED_ROOT_TEST_FILES, "tests QED"
            )
        )
    elif category == "equivalence_registries":
        paths = _glob_files(
            tether_root,
            "*equivalents.json",
            "equivalence registries tether",
        )
        paths.extend(
            _glob_files(
                qed_root,
                "*equivalents.json",
                "equivalence registries QED",
            )
        )
    elif category == "mission_files":
        paths = _glob_files(
            tether_root / "missions", "*.yaml", "missions tether"
        )
        paths.extend(
            _glob_files(
                qed_root / "missions", "*.yaml", "missions QED"
            )
        )
    else:  # pragma: no cover - internal invariant
        raise ComplexityAccountingError(f"unknown category {category!r}")
    return sorted(set(paths), key=str)


def _count_lines(path: Path, category: str) -> int:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ComplexityAccountingError(
            f"category {category}: cannot read {path}: {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ComplexityAccountingError(
            f"category {category}: invalid UTF-8 in {path}: {exc}"
        ) from exc
    return len(text.splitlines())


def compute_complexity_accounting(
    tether_root: Path, qed_root: Path
) -> dict[str, Any]:
    """Compute fail-closed v3 total-complexity accounting for live trees."""
    tether = Path(tether_root)
    qed = Path(qed_root)
    categories: dict[str, dict[str, int]] = {}
    for category in CATEGORY_NAMES:
        paths = _category_paths(tether, qed, category)
        lines = sum(_count_lines(path, category) for path in paths)
        categories[category] = {"files": len(paths), "lines": lines}
    total_lines = sum(entry["lines"] for entry in categories.values())
    return {
        "schema": SCHEMA,
        "categories": categories,
        "core_lines_of_code": categories["core"]["lines"],
        "total_lines": total_lines,
    }
