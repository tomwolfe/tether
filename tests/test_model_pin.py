"""Required-model metadata pin: fail closed on adapter/model mismatch."""
from __future__ import annotations

from pathlib import Path

from tether.adapters import resolve_adapter
from tether.mission import load_mission
from tether.models import TetherConfig
from tether.orchestrator import Orchestrator

MODEL = "opencode-go/deepseek-v4.1-flash"


def _mission(tmp_path: Path, required: str):
    p = tmp_path / "m.yaml"
    p.write_text(
        "mission:\n"
        "  name: model-pin-test\n"
        "  goal: smoke\n"
        f"required_model: {required}\n"
        "adapter: mock\n"
        "verification:\n"
        "  commands: []\n",
        encoding="utf-8",
    )
    return p


def test_mismatched_required_model_fails_without_send(tmp_path: Path) -> None:
    adapter = resolve_adapter("mock", {"mock": {"scenario": "success"}})
    adapter.settings["command"] = ["python3", "scripts/opencode_tty.py", MODEL, "{prompt}"]
    cfg = TetherConfig(audit_dir=".tether/sessions")
    mission = load_mission(_mission(tmp_path, "opencode-go/other-model"))
    report = Orchestrator(adapter, cfg, tmp_path).run(mission)
    assert report["status"] == "failed"
    assert report["required_model"] == "opencode-go/other-model"
    assert "model_pin_violation" in report
    assert report.get("plan", "") == ""


def test_matching_required_model_runs_and_records_pin(tmp_path: Path) -> None:
    adapter = resolve_adapter("mock", {"mock": {"scenario": "success"}})
    adapter.settings["command"] = ["python3", "scripts/opencode_tty.py", MODEL, "{prompt}"]
    cfg = TetherConfig(audit_dir=".tether/sessions")
    mission = load_mission(_mission(tmp_path, MODEL))
    report = Orchestrator(adapter, cfg, tmp_path).run(mission)
    assert report.get("model_pin_violation") is None
    assert report["status"] in ("completed", "success", "failed")
    assert report["required_model"] == MODEL
