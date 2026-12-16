#!/usr/bin/env python3
"""Record pinned-commit and artifact hashes for an Aurelius clean-room run."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def head(repo: Path) -> str | None:
    p = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                       capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("/tmp/aurelius_cleanroom_hashes.json"))
    args = ap.parse_args()
    root = Path.cwd()
    qed = root.parent / "QED"
    aur = root.parent / "ProjectAurelius"
    paths = [
        qed / "AureliusExport.lean",
        qed / "axiom_audit.py",
        qed / "scripts" / "check_aurelius_export.py",
        qed / "test_axiom_audit.py",
        qed / "lean-toolchain",
        aur / "contracts" / "aurelius_contracts.json",
        aur / "scripts" / "check_aurelius_runtime_equivalence.py",
        aur / "src" / "aurelius" / "scoring" / "oracle" / "gc.py",
        aur / "src" / "aurelius" / "scoring" / "oracle" / "delta_correction.py",
        aur / "src" / "aurelius" / "scoring" / "oracle" / "reduction.py",
        aur / "src" / "aurelius" / "pipeline.py",
    ]
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        print("MISSING ARTIFACTS: " + ", ".join(missing))
        return 1
    try:
        lean = subprocess.run(
            ["lake", "env", "lean", "--version"], cwd=str(qed),
            capture_output=True, text=True, timeout=120,
        )
        lean_version = (lean.stdout or lean.stderr).strip()
    except Exception as exc:
        lean_version = f"unavailable: {exc}"
    pin = (qed / "lean-toolchain").read_text(encoding="utf-8").strip()
    payload = {
        "heads": {
            "tether": head(root),
            "QED": head(qed),
            "ProjectAurelius": head(aur),
            "DRIFT": head(root.parent / "DRIFT"),
            "Emergentia": head(root.parent / "Emergentia"),
            "VeriTrial": head(root.parent / "VeriTrial"),
        },
        "lean_toolchain_pin": pin,
        "lean_version": lean_version,
        "artifacts": {str(p): sha256(p) for p in paths},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    if pin.rsplit(":", 1)[-1].lstrip("v") not in lean_version:
        print("TOOLCHAIN PIN MISMATCH")
        return 1
    print("CLEANROOM HASHES RECORDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
