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
    spec = importlib.util.spec_from_file_location("complexity_accounting_under_test", SCRIPT)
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


def test_all_categories_exact_lines_evidence_and_totals(tmp_path: Path):
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    for rel, content in {
        "src/tether/core.py": "one\n\nthree\n",
        "scripts/build.py": "s1\ns2\n",
        "tools/t.py": "t\n\n",
        "tests/test_a.py": "a\n\nb\n",
        "tests/nested/test_b.py": "c\n",
        "evidence/a.json": '{"a": 1, "b": [2, 3]}\n',
        "evidence/mutation_shards/cache.json": '{"ignored": true}\n',
        "manifest_equivalents.json": "{}\n",
        "nested/ignored_equivalents.json": "{}\n",
        "missions/m1.yaml": "name: m1\n\n",
        "missions/sub/ignored.yaml": "name: sub\n",
    }.items():
        _write_text(tether / rel, content)
    for rel, content in {
        "parser.py": "p\n",
        "agentic_pipeline.py": "a\nb\n",
        "axiom_audit.py": "x\n",
        "claim_binding.py": "",
        "artifact_guard.py": "g\n\n",
        "scripts/sub/run.py": "\n",
        "tools/u.py": "u\n",
        "test_q.py": "q\n",
        "run_tests.py": "r\nt\n",
        "run_killrate.py": "k\n",
        "conftest.py": "",
        "tests/test_nested_ignored.py": "ignored\n",
        "core_equivalents.json": "{}\n\n",
        "sub/ignored_equivalents.json": "{}\n",
        "missions/q1.yaml": "name: q1\n",
        "missions/ignored.yml": "name: yml\n",
    }.items():
        _write_text(qed / rel, content)

    accounting = MOD.compute_complexity_accounting(tether, qed)
    assert accounting == {
        "schema": "complexity-accounting/v4",
        "categories": {
            "core": {"files": 6, "lines": 9},
            "scripts": {"files": 2, "lines": 3},
            "tools": {"files": 2, "lines": 3},
            "tests": {"files": 6, "lines": 8},
            "equivalence_registries": {"files": 2, "lines": 3},
            "mission_files": {"files": 2, "lines": 3},
        },
        "tracked_evidence": {"files": 1, "bytes": 22, "records": 3},
        "total_files": 21,
        "core_lines_of_code": 9,
        "total_lines": 29,
    }
    assert list(accounting["categories"]) == list(MOD.CATEGORY_NAMES)
    assert accounting["core_lines_of_code"] == accounting["categories"]["core"]["lines"] and accounting["total_lines"] == sum(e["lines"] for e in accounting["categories"].values())
    assert MOD.compute_complexity_accounting(tether, qed) == accounting


def test_missing_directories_count_as_zero(tmp_path: Path):
    accounting = MOD.compute_complexity_accounting(tmp_path / "no-tether", tmp_path / "no-QED")
    assert accounting["schema"] == "complexity-accounting/v4"
    assert accounting["categories"] == {
        name: {"files": 0, "lines": 0} for name in MOD.CATEGORY_NAMES
    }
    assert accounting["tracked_evidence"] == {"files": 0, "bytes": 0, "records": 0} and accounting["total_files"] == 0
    assert accounting["core_lines_of_code"] == 0 and accounting["total_lines"] == 0
    empty_tether, empty_qed = tmp_path / "empty-tether", tmp_path / "empty-QED"
    empty_tether.mkdir()
    empty_qed.mkdir()
    assert MOD.compute_complexity_accounting(empty_tether, empty_qed) == accounting


def test_evidence_uses_only_git_tracked_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    (tether / ".git").mkdir(parents=True)
    qed.mkdir()
    _write_text(tether / "evidence" / "a.json", '{"a": 1}\n')
    _write_text(tether / "evidence" / "untracked.json", '{"b": 2}\n')
    monkeypatch.setattr(MOD, "_git_tracked_evidence", lambda root: ["evidence/a.json"])
    a = MOD.compute_complexity_accounting(tether, qed)
    assert a["tracked_evidence"] == {"files": 1, "bytes": 9, "records": 1}


def test_boundary_move_between_categories_preserves_total(tmp_path: Path):
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    tether.mkdir()
    qed.mkdir()
    source, target = tether / "scripts" / "moving.py", tether / "tools" / "moving.py"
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
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    qed.mkdir(parents=True)
    _write_bytes(tether / "tools" / "bad.py", b"\xff\xfe\n")
    with pytest.raises(MOD.ComplexityAccountingError, match="invalid UTF-8"):
        MOD.compute_complexity_accounting(tether, qed)


def test_invalid_evidence_fails_closed(tmp_path: Path):
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    qed.mkdir(parents=True)
    _write_bytes(tether / "evidence" / "bad.json", b"\xff\n")
    with pytest.raises(MOD.ComplexityAccountingError, match="evidence: invalid UTF-8"):
        MOD.compute_complexity_accounting(tether, qed)
    _write_text(tether / "evidence" / "bad.json", "{")
    with pytest.raises(MOD.ComplexityAccountingError, match="evidence: invalid JSON"):
        MOD.compute_complexity_accounting(tether, qed)


def test_unreadable_file_fails_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    tether, qed = tmp_path / "tether", tmp_path / "QED"
    qed.mkdir(parents=True)
    target = tether / "scripts" / "locked.py"
    _write_text(target, "VALUE = 1\n")
    original_read_bytes = Path.read_bytes
    def _read_bytes(self: Path) -> bytes:
        if self == target:
            raise PermissionError("permission denied")
        return original_read_bytes(self)
    monkeypatch.setattr(Path, "read_bytes", _read_bytes)
    with pytest.raises(MOD.ComplexityAccountingError, match="cannot read"):
        MOD.compute_complexity_accounting(tether, qed)
