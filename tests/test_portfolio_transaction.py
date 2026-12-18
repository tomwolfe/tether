"""Cross-repo transaction wrapper: pre-run HEADs, rollback on failure/timeout."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "portfolio_transaction.py"
REPOS = ["DRIFT", "Emergentia", "QED", "tether", "VeriTrial", "ProjectAurelius"]


def _load():
    spec = importlib.util.spec_from_file_location("portfolio_transaction", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(repo: Path, *args: str):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def _repo(path: Path):
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init")
    _git(path, "config", "user.email", "t@t.t")
    _git(path, "config", "user.name", "t")
    (path / "f.txt").write_text("v1\n")
    _git(path, "add", ".")
    _git(path, "commit", "-m", "init")


def _workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    for name in REPOS:
        _repo(ws / name)
    return ws


def _fake_tether(tmp_path: Path, body: str) -> Path:
    script = tmp_path / "fake_tether.py"
    script.write_text(body, encoding="utf-8")
    wrapper = tmp_path / "fake-tether"
    wrapper.write_text(
        "#!/bin/sh\nexec \"" + os.sys.executable + "\" \"" + str(script) + "\" \"$@\"\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return wrapper


def test_success_records_all_pre_heads_and_does_not_rollback(tmp_path):
    mod = _load()
    ws = _workspace(tmp_path)
    pre = {n: _git(ws / n, "rev-parse", "HEAD") for n in REPOS}
    binp = _fake_tether(tmp_path, "import sys; sys.exit(0)\n")
    record = mod.run_transaction(
        ws, [("QED", "portfolio/missions/qed-release-gate.yaml")],
        tether_bin=str(binp), timeout_seconds=30,
    )
    assert record["status"] == "success"
    assert record["pre_heads"] == pre
    assert record["required_model"] == "opencode-go/deepseek-v4.1-flash"
    assert record["rollback"]["performed"] is False
    out = ws / "portfolio" / "transactions" / f"{record['id']}.json"
    assert out.is_file()
    assert json.loads(out.read_text())["status"] == "success"


def test_failure_resets_affected_repo_to_pre_head(tmp_path):
    mod = _load()
    ws = _workspace(tmp_path)
    qed = ws / "QED"
    pre = _git(qed, "rev-parse", "HEAD")
    # Mission makes tracked edit + untracked file in QED, then fails.
    binp = _fake_tether(tmp_path, (
        "import pathlib, sys\n"
        f"repo = pathlib.Path({str(qed)!r})\n"
        "(repo/'f.txt').write_text('MUTATED\\n')\n"
        "(repo/'new.txt').write_text('untracked\\n')\n"
        "sys.exit(7)\n"
    ))
    record = mod.run_transaction(
        ws, [("QED", "portfolio/missions/qed-release-gate.yaml")],
        tether_bin=str(binp), timeout_seconds=30,
    )
    assert record["status"] == "rolled_back"
    assert record["failure_kind"] == "regression"
    assert record["rollback"]["performed"] is True
    assert record["rollback"]["affected_repos"] == ["QED"]
    assert record["rollback"]["restored"]["QED"]["restored_to_pre_head"] is True
    assert _git(qed, "rev-parse", "HEAD") == pre
    assert (qed / "f.txt").read_text() == "v1\n"
    assert not (qed / "new.txt").exists()
    assert _git(qed, "status", "--porcelain") == ""


def test_timeout_is_classified_and_rolled_back(tmp_path):
    mod = _load()
    ws = _workspace(tmp_path)
    vers = ws / "VeriTrial"
    pre = _git(vers, "rev-parse", "HEAD")
    binp = _fake_tether(tmp_path, (
        "import pathlib, time, sys\n"
        f"repo = pathlib.Path({str(vers)!r})\n"
        "(repo/'f.txt').write_text('MUTATED\\n')\n"
        "time.sleep(5)\n"
    ))
    record = mod.run_transaction(
        ws, [("VeriTrial", "portfolio/missions/veritrial-release-gate.yaml")],
        tether_bin=str(binp), timeout_seconds=1,
    )
    assert record["failure_kind"] == "infrastructure_timeout"
    assert record["status"] == "rolled_back"
    assert record["missions"][0]["timed_out"] is True
    assert _git(vers, "rev-parse", "HEAD") == pre
    assert (vers / "f.txt").read_text() == "v1\n"


def test_dirty_preflight_fails_closed_without_running(tmp_path):
    mod = _load()
    ws = _workspace(tmp_path)
    (ws / "DRIFT" / "dirty.txt").write_text("x\n")
    binp = _fake_tether(tmp_path, "import sys; sys.exit(0)\n")
    record = mod.run_transaction(
        ws, [("DRIFT", "portfolio/missions/drift-release-gate.yaml")],
        tether_bin=str(binp), timeout_seconds=30,
    )
    assert record["status"] == "failed_preflight_dirty"
    assert record["failure_kind"] == "dirty_tree"
    assert record["missions"] == []
