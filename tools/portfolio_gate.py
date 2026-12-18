#!/usr/bin/env python3
"""Read-only (or --write-scorecard) six-repo portfolio gate.

Validates:
  * six repository heads/cleanliness;
  * every claim in portfolio/claims.yaml against QED/claim_binding statement
    hashes and QED/axiom_audit axiom reports (allowed axioms only, no sorry);
  * generated evidence bundles under portfolio/evidence conform to
    portfolio/evidence.schema.json;
  * clean-room / mutation evidence references and frozen protocol hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPOS = ["DRIFT", "Emergentia", "QED", "tether", "VeriTrial", "ProjectAurelius"]
MODEL = "opencode-go/deepseek-v4.1-flash"


def _git(repo: Path, *args: str) -> tuple[int, str, str]:
    p = subprocess.run(["git", "-C", str(repo), *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_claims(path: Path) -> list[dict[str, Any]]:
    import yaml

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    claims = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(claims, list):
        raise ValueError(f"{path}: missing claims list")
    return claims


def _safe_name(source: str) -> str:
    return source.replace("/", "-").replace(".lean", "")


def _check_repos(workspace: Path) -> tuple[int, int, list[str]]:
    clean = 0
    problems: list[str] = []
    for name in REPOS:
        repo = workspace / name
        if not repo.is_dir():
            problems.append(f"{name}: missing repository")
            continue
        rc, out, _ = _git(repo, "status", "--porcelain")
        if rc != 0:
            problems.append(f"{name}: git status failed")
        elif out.splitlines():
            problems.append(f"{name}: dirty working tree")
        else:
            clean += 1
    return len(REPOS), clean, problems


def _audit_sources(
    workspace: Path, claims: list[dict[str, Any]], write: bool
) -> tuple[dict[str, Any], list[str], dict[str, Any]]:
    qed = workspace / "QED"
    if str(qed) not in sys.path:
        sys.path.insert(0, str(qed))
    from axiom_audit import ALLOWED_AXIOMS, audit_file  # type: ignore[import-not-found]
    from claim_binding import discover_statements  # type: ignore[import-not-found]

    by_source: dict[str, list[dict[str, Any]]] = {}
    for claim in claims:
        by_source.setdefault(str(claim["source"]), []).append(claim)

    problems: list[str] = []
    bundles: dict[str, Any] = {}
    per_claim: dict[str, dict[str, Any]] = {}
    violation_count = 0
    sorry_count = 0
    axiom_count = 0
    cache: dict[str, dict[str, Any]] = {}
    for source, src_claims in sorted(by_source.items()):
        src_path = workspace / source
        if not src_path.is_file():
            problems.append(f"missing source file: {source}")
            for c in src_claims:
                per_claim[c["claim_id"]] = {
                    "claim_id": c["claim_id"], "verified": False,
                    "axiom_ok": False, "statement_hash_ok": False,
                    "axioms": [], "error": "missing_source",
                }
            continue
        source_bytes = src_path.read_bytes()
        source_sha = hashlib.sha256(source_bytes).hexdigest()
        expected: dict[str, dict[str, Any]] = {}
        for c in src_claims:
            expected[str(c["theorem"])] = {
                "claim_id": c["claim_id"],
                "statement_hash": c["statement_hash"],
            }
            art_sha = c.get("artifact_sha256")
            if art_sha and art_sha != source_sha:
                problems.append(
                    f"{c['claim_id']}: artifact_sha256 stale {art_sha} != {source_sha}")
        if source not in cache:
            try:
                cache[source] = audit_file(
                    src_path, repo_root=qed,
                    expected_claims=expected, timeout=600,
                )
            except Exception as exc:
                cache[source] = {
                    "ok": False, "violations": [f"audit_error:{exc}"],
                    "reports": {}, "claim_bindings": [],
                    "statements": {}, "declarations": [],
                }
        result = cache[source]
        violations = list(result.get("violations") or [])
        for v in violations:
            problems.append(f"{source}: {v}")
            if "sorry" in v.lower() or "forbidden_source_tokens" in v:
                sorry_count += 1
            if "axiom" in v.lower() or "sorry_dependent" in v:
                axiom_count += 1
        violation_count += len(violations)
        bindings = {b["theorem"]: b for b in result.get("claim_bindings", [])}
        statements = result.get("statements") or {}
        reports = result.get("reports") or {}
        bundle_claims = []
        for c in src_claims:
            theorem = str(c["theorem"])
            binding = bindings.get(theorem, {})
            axioms = list(reports.get(theorem) or [])
            axiom_ok = theorem in reports and all(a in ALLOWED_AXIOMS for a in axioms)
            actual_hash = statements.get(theorem, {}).get("statement_hash")
            hash_ok = actual_hash == c.get("statement_hash")
            verified = bool(
                result.get("ok") and binding.get("statement_hash_ok") and hash_ok
                and axiom_ok
            )
            entry = {
                "claim_id": c["claim_id"],
                "repo": c["repo"],
                "source_location": c.get("source_location", source),
                "statement_hash": c.get("statement_hash"),
                "actual_statement_hash": actual_hash,
                "theorem": theorem,
                "axioms": axioms,
                "axiom_ok": bool(axiom_ok),
                "statement_hash_ok": bool(hash_ok),
                "verified": verified,
                "evidence_bundle": c.get("evidence_bundle", ""),
            }
            per_claim[c["claim_id"]] = entry
            bundle_claims.append(entry)
            if not verified:
                problems.append(f"{c['claim_id']}: claim not verified")
        bundle_rel = str(src_claims[0].get("evidence_bundle") or
                         f"portfolio/evidence/evidence-{_safe_name(source)}.json")
        bundle = {
            "schema": "portfolio-evidence/v1",
            "repo": src_claims[0]["repo"],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "kernel": {
                "name": "QED",
                "path": "QED/axiom_audit.py",
                "allowed_axioms": ["propext", "Classical.choice", "Quot.sound"],
            },
            "artifact": {"source": source, "sha256": source_sha},
            "claims": bundle_claims,
            "all_verified": all(x["verified"] for x in bundle_claims),
        }
        bundles[bundle_rel] = bundle
        if write:
            out = workspace / bundle_rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(bundle, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    summary = {
        "claims_total": len(claims),
        "claims_verified": sum(1 for x in per_claim.values() if x.get("verified")),
        "claims_stale": sum(1 for x in per_claim.values() if not x.get("statement_hash_ok")),
        "sorry_violations": sorry_count,
        "axiom_violations": axiom_count,
        "claim_violation_count": violation_count,
        "per_claim": per_claim,
        "bundles": bundles,
    }
    return summary, problems, bundles


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path,
                    default=Path(__file__).resolve().parents[2])
    ap.add_argument("--claims", type=Path, default=None)
    ap.add_argument("--scorecard", type=Path, default=None)
    ap.add_argument("--no-write", action="store_true",
                    help="read-only check; write nothing")
    ap.add_argument("--write-scorecard", action="store_true",
                    help="write evidence bundles and portfolio/scorecard.json")
    args = ap.parse_args(argv)
    workspace = args.workspace.resolve()
    claims_path = args.claims or (workspace / "portfolio" / "claims.yaml")
    scorecard_path = args.scorecard or (workspace / "portfolio" / "scorecard.json")
    write = bool(args.write_scorecard and not args.no_write)
    problems: list[str] = []
    repos_total, repos_clean, repo_problems = _check_repos(workspace)
    problems.extend(repo_problems)
    try:
        claims = _load_claims(claims_path)
    except Exception as exc:
        claims = []
        problems.append(f"claims registry invalid: {exc}")
    claim_summary, claim_problems, _bundles = _audit_sources(
        workspace, claims, write=write)
    problems.extend(claim_problems)

    # Frozen protocol / evidence package consistency.
    pa = workspace / "ProjectAurelius"
    protocol = pa / "audit" / "frozen_protocol.json"
    if protocol.is_file():
        frozen = _load_json(protocol)
        psha = frozen.get("protocol_sha256")
        try:
            proc = subprocess.run(
                [sys.executable, str(pa / "benchmarks" / "frozen_protocol.py"),
                 "--check"], cwd=str(pa), capture_output=True, text=True)
            if proc.returncode != 0 or "FROZEN PROTOCOL OK" not in proc.stdout:
                problems.append("frozen protocol check failed")
            if isinstance(psha, str) and psha not in (protocol.read_text(encoding="utf-8")):
                problems.append("protocol_sha256 missing from protocol file")
        except Exception as exc:
            problems.append(f"frozen protocol check error: {exc}")
    else:
        problems.append("missing ProjectAurelius/audit/frozen_protocol.json")

    cleanroom_ok = False
    cr_path = pa / "audit" / "cleanroom_evidence.json"
    if cr_path.is_file():
        try:
            cleanroom_ok = bool(_load_json(cr_path).get("ok"))
        except Exception:
            cleanroom_ok = False
        if not cleanroom_ok:
            problems.append("clean-room evidence not ok")
    else:
        problems.append("missing clean-room evidence")

    mutation_kill_rate = 0.0
    ce_path = pa / "audit" / "contract_evidence.json"
    if ce_path.is_file():
        try:
            report = ((_load_json(ce_path).get("mutation_suite") or {}).get("report") or {})
            mutation_kill_rate = float(report.get("kill_rate", 0.0) or 0.0)
            if not report.get("ok") or mutation_kill_rate < 1.0:
                problems.append("contract mutation suite did not achieve kill_rate 1.0")
        except Exception as exc:
            problems.append(f"contract evidence unreadable: {exc}")
    else:
        problems.append("missing contract_evidence.json")

    gate_exit = 0 if not problems else 1
    scorecard = {
        "repos_total": repos_total,
        "repos_clean": repos_clean,
        "claims_total": claim_summary["claims_total"],
        "claims_verified": claim_summary["claims_verified"],
        "claims_stale": claim_summary["claims_stale"],
        "sorry_violations": claim_summary["sorry_violations"],
        "axiom_violations": claim_summary["axiom_violations"],
        "clean_room_pass": bool(cleanroom_ok and repos_clean == repos_total
                                and claim_summary["claims_stale"] == 0),
        "mutation_kill_rate": mutation_kill_rate,
        "portfolio_gate_exit": gate_exit,
    }
    if write:
        scorecard_path.parent.mkdir(parents=True, exist_ok=True)
        scorecard_path.write_text(json.dumps(scorecard, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
    print(json.dumps(scorecard, indent=2, sort_keys=True))
    if problems:
        print("PORTFOLIO GATE FAILED: " + "; ".join(problems), file=sys.stderr)
        return 1
    print("PORTFOLIO GATE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
