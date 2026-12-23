"""Fail-closed tests for scripts/complexity_accounting.py."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

TETHER_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = TETHER_ROOT / "scripts" / "complexity_accounting.py"


def _load_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "complexity_accounting_under_test", SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def test_all_six_categories_exact_lines_and_totals(tmp_path: Path):
    tether = tmp_path / "tether"
    qed = tmp_path / "QED"

    # core: tether src/tether/**/*.py plus the five QED core modules.
    _write_text(tether / "src" / "tether" / "core.py", "one\n\nthree\n")
    _write_text(qed / "parser.py", "p\n")
    _write_text(qed / "agentic_pipeline.py", "a\nb\n")
    _write_text(qed / "axiom_audit.py", "x\n")
    _write_text(qed / "claim_binding.py", "")
    _write_text(qed / "artifact_guard.py", "g\n\n")

    # scripts: recursive in both repositories.
    _write_text(tether / "scripts" / "build.py", "s1\ns2\n")
    _write_text(qed / "scripts" / "sub" / "run.py", "\n")

    # tools: recursive in both repositories.
    _write_text(tether / "tools" / "t.py", "t\n\n")
    _write_text(qed / "tools" / "u.py", "u\n")

    # tests: tether recursive tests plus QED root test files only.
    _write_text(tether / "tests" / "test_a.py", "a\n\nb\n")
    _write_text(tether / "tests" / "nested" / "test_b.py", "c\n")
    _write_text(qed / "test_q.py", "q\n")
    _write_text(qed / "run_tests.py", "r\nt\n")
    _write_text(qed / "run_killrate.py", "k\n")
    _write_text(qed / "conftest.py", "")
    _write_text(qed / "tests" / "test_nested_ignored.py", "ignored\n")

    # equivalence_registries: root-only *equivalents.json in both repos.
    _write_text(tether / "manifest_equivalents.json", "{}\n")
    _write_text(
        tether / "nested" / "ignored_equivalents.json", "{}\n"
    )
    _write_text(qed / "core_equivalents.json", "{}\n\n")
    _write_text(qed / "sub" / "ignored_equivalents.json", "{}\n")

    # mission_files: root missions/*.yaml only.
    _write_text(tether / "missions" / "m1.yaml", "name: m1\n\n")
    _write_text(
        tether / "missions" / "sub" / "ignored.yaml", "name: sub\n"
    )
    _write_text(qed / "missions" / "q1.yaml", "name: q1\n")
    _write_text(qed / "missions" / "ignored.yml", "name: yml\n")

    accounting = MOD.compute_complexity_accounting(tether, qed)
    assert accounting == {
        "schema": "complexity-accounting/v3",
        "categories": {
            "core": {"files": 6, "lines": 9},
            "scripts": {"files": 2, "lines": 3},
            "tools": {"files": 2, "lines": 3},
            "tests": {"files": 6, "lines": 8},
            "equivalence_registries": {"files": 2, "lines": 3},
            "mission_files": {"files": 2, "lines": 3},
        },
        "core_lines_of_code": 9,
        "total_lines": 29,
    }
    assert list(accounting["categories"]) == list(MOD.CATEGORY_NAMES)
    assert accounting["core_lines_of_code"] == (
        accounting["categories"]["core"]["lines"]
    )
    assert accounting["total_lines"] == sum(
        entry["lines"] for entry in accounting["categories"].values()
    )
    assert MOD.compute_complexity_accounting(tether, qed) == accounting


def test_missing_directories_count_as_zero(tmp_path: Path):
    missing_tether = tmp_path / "no-tether"
    missing_qed = tmp_path / "no-QED"
    accounting = MOD.compute_complexity_accounting(
        missing_tether, missing_qed
    )
    assert accounting["schema"] == "complexity-accounting/v3"
    assert accounting["categories"] == {
        name: {"files": 0, "lines": 0} for name in MOD.CATEGORY_NAMES
    }
    assert accounting["core_lines_of_code"] == 0
    assert accounting["total_lines"] == 0

    empty_tether = tmp_path / "empty-tether"
    empty_qed = tmp_path / "empty-QED"
    empty_tether.mkdir()
    empty_qed.mkdir()
    assert MOD.compute_complexity_accounting(
        empty_tether, empty_qed
    ) == accounting


def test_boundary_move_between_categories_preserves_total(tmp_path: Path):
    tether = tmp_path / "tether"
    qed = tmp_path / "QED"
    tether.mkdir()
    qed.mkdir()
    source = tether / "scripts" / "moving.py"
    target = tether / "tools" / "moving.py"
    _write_text(source, "a\n\nb\n\n")

    before = MOD.compute_complexity_accounting(tether, qed)
    assert before["categories"]["scripts"] == {"files": 1, "lines": 4}
    assert before["categories"]["tools"] == {"files": 0, "lines": 0}
    assert before["total_lines"] == 4

    target.parent.mkdir(parents=True)
    source.rename(target)
    after = MOD.compute_complexity_accounting(tether, qed)
    assert after["categories"]["scripts"] == {"files": 0, "lines": 0}
    assert after["categories"]["tools"] == {"files": 1, "lines": 4}
    assert after["total_lines"] == before["total_lines"] == 4
    assert after["core_lines_of_code"] == before["core_lines_of_code"]


def test_non_utf8_file_fails_closed(tmp_path: Path):
    tether = tmp_path / "tether"
    qed = tmp_path / "QED"
    qed.mkdir(parents=True)
    _write_bytes(tether / "tools" / "bad.py", b"\xff\xfe\n")
    with pytest.raises(
        MOD.ComplexityAccountingError, match="invalid UTF-8"
    ):
        MOD.compute_complexity_accounting(tether, qed)


def test_unreadable_file_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    tether = tmp_path / "tether"
    qed = tmp_path / "QED"
    qed.mkdir(parents=True)
    target = tether / "scripts" / "locked.py"
    _write_text(target, "VALUE = 1\n")
    original_read_bytes = Path.read_bytes

    def _read_bytes(self: Path) -> bytes:
        if self == target:
            raise PermissionError("permission denied")
        return original_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", _read_bytes)
    with pytest.raises(
        MOD.ComplexityAccountingError, match="cannot read"
    ):
        MOD.compute_complexity_accounting(tether, qed)
