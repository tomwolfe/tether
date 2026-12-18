#!/usr/bin/env python3
"""Cross-repository transaction wrapper for the six-repo portfolio.

The wrapper records the pre-run HEAD and cleanliness of every repository,
runs one Tether mission per repository with ``--project-dir <repo>``, and on
any mission failure (or infrastructure timeout) resets every affected
repository to its pre-run HEAD.  A machine-readable record is always written
to ``portfolio/transactions/<id>.json``.

Usage:
    python3 tether/tools/portfolio_transaction.py \
        --workspace /Users/tom/Documents/apps \
        --mission QED=portfolio/missions/qed-release-gate.yaml \
        --mission VeriTrial=portfolio/missions/veritrial-release-gate.yaml

If no ``--mission`` flags are given, the release-gate missions declared in
``portfolio/manifest.yaml`` are used for all six repositories.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPOS = [
    "DRIFT",
    "Emergentia",
    "QED",
    "tether",
    "VeriTrial",
    "ProjectAurelius",
]
REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"


def _git(repo: Path, *args: str) -> Tuple[int, str, str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        shell=False,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def head_of(repo: Path) -> str:
    rc, out, err = _git(repo, "rev-parse", "HEAD")
    if rc != 0:
        raise RuntimeError(f"cannot resolve HEAD for {repo}: {err}")
    return out


def status_of(repo: Path) -> List[str]:
    rc, out, _ = _git(repo, "status", "--porcelain")
    if rc != 0:
        return ["<status unavailable>"]
    return [line for line in out.splitlines() if line.strip()]


def snapshot_workspace(workspace: Path) -> Dict[str, Dict[str, Any]]:
    snap: Dict[str, Dict[str, Any]] = {}
    for name in REPOS:
        repo = workspace / name
        if not repo.is_dir():
            raise RuntimeError(f"workspace repository missing: {repo}")
        snap[name] = {
            "head": head_of(repo),
            "status": status_of(repo),
            "clean": status_of(repo) == [],
        }
    return snap


def rollback_repo(repo: Path, pre_head: str) -> Dict[str, Any]:
    """Reset *repo* to *pre_head* and remove transaction-created untracked files."""
    commands: List[Dict[str, Any]] = []
    for args in (["reset", "--hard", pre_head], ["clean", "-fd"]):
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            shell=False,
        )
        commands.append({
            "command": ["git", "-C", str(repo), *args],
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip()[-1000:],
            "stderr": proc.stderr.strip()[-1000:],
        })
    rc, out, err = _git(repo, "rev-parse", "HEAD")
    return {
        "head": out if rc == 0 else None,
        "restored_to_pre_head": rc == 0 and out == pre_head,
        "commands": commands,
    }


def _default_runner(cmd: List[str], cwd: Path, timeout: int) -> Dict[str, Any]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        return {
            "exit_code": proc.returncode,
            "timed_out": False,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "exit_code": 124,
            "timed_out": True,
            "stdout": (exc.stdout or "") if isinstance(exc.stdout, str) else "",
            "stderr": "timeout",
        }
    except OSError as exc:
        return {
            "exit_code": 127,
            "timed_out": False,
            "stdout": "",
            "stderr": str(exc),
        }


def _load_default_missions(workspace: Path) -> List[Tuple[str, str]]:
    import yaml

    manifest_path = workspace / "portfolio" / "manifest.yaml"
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    missions: List[Tuple[str, str]] = []
    for name in REPOS:
        repo_cfg = ((data.get("repos") or {}).get(name) or {})
        gate = repo_cfg.get("release_gate")
        if not gate:
            raise RuntimeError(
                f"manifest has no repo entry/release_gate for {name!r}")
        missions.append((name, str(gate)))
    return missions


def run_transaction(
    workspace: Path,
    missions: List[Tuple[str, str]],
    *,
    tether_bin: str = "tether",
    transactions_dir: Optional[Path] = None,
    timeout_seconds: int = 3600,
    transaction_id: Optional[str] = None,
    runner: Optional[Callable[[List[str], Path, int], Dict[str, Any]]] = None,
    allow_dirty: bool = False,
) -> Dict[str, Any]:
    workspace = Path(workspace).resolve()
    transactions_dir = (
        Path(transactions_dir)
        if transactions_dir is not None
        else workspace / "portfolio" / "transactions"
    )
    transactions_dir.mkdir(parents=True, exist_ok=True)
    tx_id = transaction_id or (
        _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "-" + uuid.uuid4().hex[:8]
    )
    runner = runner or _default_runner
    started = _dt.datetime.now(_dt.timezone.utc).isoformat()

    pre = snapshot_workspace(workspace)
    dirty = [name for name, row in pre.items() if not row["clean"]]
    record: Dict[str, Any] = {
        "schema": "portfolio-transaction/v1",
        "id": tx_id,
        "workspace": str(workspace),
        "started_at": started,
        "finished_at": None,
        "required_model": REQUIRED_MODEL,
        "adapter": "opencode",
        "pre_heads": {name: row["head"] for name, row in pre.items()},
        "pre_clean": {name: row["clean"] for name, row in pre.items()},
        "missions": [],
        "rollback": {
            "performed": False,
            "affected_repos": [],
            "restored": {},
        },
        "status": "running",
        "failure_kind": None,
        "error": None,
    }
    if dirty and not allow_dirty:
        record["status"] = "failed_preflight_dirty"
        record["failure_kind"] = "dirty_tree"
        record["error"] = f"dirty working tree(s): {dirty}"
        record["finished_at"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
        out = transactions_dir / f"{tx_id}.json"
        out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        record["record_path"] = str(out)
        return record

    seen: set[str] = set()
    failure_kind: Optional[str] = None
    for repo_name, mission in missions:
        if repo_name not in pre:
            failure_kind = "invalid_repo"
            record["error"] = f"unknown repository in mission list: {repo_name}"
            break
        if repo_name in seen:
            failure_kind = "duplicate_repo"
            record["error"] = f"multiple missions for one repo: {repo_name}"
            break
        seen.add(repo_name)
        repo = workspace / repo_name
        mission_path = Path(mission)
        if not mission_path.is_absolute():
            candidate = workspace / mission_path
            mission_path = candidate if candidate.exists() else mission_path
        cmd = [
            tether_bin,
            "run",
            str(mission_path),
            "--project-dir",
            str(repo),
            "--adapter",
            "opencode",
        ]
        result = runner(cmd, workspace, timeout_seconds)
        timed_out = bool(result.get("timed_out"))
        exit_code = int(result.get("exit_code", 1))
        if timed_out:
            status = "infrastructure_timeout"
            kind = "infrastructure_timeout"
        elif exit_code == 0:
            status = "success"
            kind = None
        else:
            status = "failed"
            kind = "regression"
        record["missions"].append({
            "repo": repo_name,
            "mission": str(mission),
            "command": cmd,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "status": status,
            "failure_kind": kind,
            "stdout_tail": (result.get("stdout") or "")[-2000:],
            "stderr_tail": (result.get("stderr") or "")[-2000:],
        })
        if kind is not None:
            failure_kind = kind
            break

    post_before_rollback = snapshot_workspace(workspace)
    record["post_heads_before_rollback"] = {
        name: row["head"] for name, row in post_before_rollback.items()
    }
    affected = [
        name for name in REPOS
        if post_before_rollback[name]["head"] != pre[name]["head"]
        or post_before_rollback[name]["status"] != pre[name]["status"]
    ]
    if failure_kind is not None:
        record["failure_kind"] = failure_kind
        if affected:
            record["rollback"]["performed"] = True
            record["rollback"]["affected_repos"] = affected
            all_ok = True
            for name in affected:
                rb = rollback_repo(workspace / name, pre[name]["head"])
                record["rollback"]["restored"][name] = rb
                all_ok = all_ok and rb["restored_to_pre_head"]
            record["post_heads"] = {
                name: head_of(workspace / name) for name in REPOS
            }
            record["status"] = "rolled_back" if all_ok else "rollback_failed"
            if not all_ok:
                record["failure_kind"] = "rollback_failed"
        else:
            record["post_heads"] = {
                name: row["head"] for name, row in post_before_rollback.items()
            }
            record["status"] = "failed_no_changes"
    else:
        record["post_heads"] = {
            name: row["head"] for name, row in post_before_rollback.items()
        }
        record["status"] = "success"
        record["failure_kind"] = None

    record["finished_at"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
    out = transactions_dir / f"{tx_id}.json"
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    record["record_path"] = str(out)
    return record


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path,
                    default=Path(__file__).resolve().parents[2])
    ap.add_argument("--mission", action="append", default=[],
                    help="REPO=MISSION_PATH; repeatable")
    ap.add_argument("--tether-bin", default="tether")
    ap.add_argument("--transactions-dir", type=Path, default=None)
    ap.add_argument("--timeout-seconds", type=int, default=3600)
    ap.add_argument("--transaction-id", default=None)
    ap.add_argument("--allow-dirty", action="store_true")
    args = ap.parse_args(argv)
    workspace = args.workspace.resolve()
    if args.mission:
        missions: List[Tuple[str, str]] = []
        for item in args.mission:
            if "=" not in item:
                print(f"invalid --mission {item!r}; expected REPO=PATH",
                      file=sys.stderr)
                return 2
            repo, path = item.split("=", 1)
            missions.append((repo, path))
    else:
        missions = _load_default_missions(workspace)
    record = run_transaction(
        workspace,
        missions,
        tether_bin=args.tether_bin,
        transactions_dir=args.transactions_dir,
        timeout_seconds=args.timeout_seconds,
        transaction_id=args.transaction_id,
        allow_dirty=args.allow_dirty,
    )
    print(json.dumps({
        "id": record["id"],
        "status": record["status"],
        "failure_kind": record["failure_kind"],
        "record_path": record.get("record_path"),
        "rollback": record["rollback"],
    }, indent=2, sort_keys=True))
    return 0 if record["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
