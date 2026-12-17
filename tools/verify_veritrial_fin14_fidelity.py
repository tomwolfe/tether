#!/usr/bin/env python3
"""Verify Fin 14 QED export theorem fidelity and formal-gate axioms."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VT = ROOT / "VeriTrial"
QED = ROOT / "QED"
sys.path.insert(0, str(VT / "scripts"))
sys.path.insert(0, str(VT / "src"))
sys.path.insert(0, str(QED))

from parser import parse_equation  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        lemmas = Path(td) / "fin14_lemmas.txt"
        proc = subprocess.run(
            [sys.executable, str(VT / "scripts" / "export_pbpk_to_qed.py"),
             "--out", str(lemmas), "--fin-n", "14", "--parametric", "--saturable"],
            cwd=str(VT), env={**__import__("os").environ, "PYTHONPATH": str(VT / "src")},
            capture_output=True, text=True,
        )
        assert proc.returncode == 0, f"Fin 14 export failed: {proc.stdout[-1000:]} {proc.stderr[-1000:]}"
        lines = [ln.strip() for ln in lemmas.read_text(encoding="utf-8").splitlines()
                 if ln.strip() and not ln.strip().startswith("--")]
        assert len(lines) == 25, f"expected 25 Fin 14 lemmas, got {len(lines)}"
        # Theorem fidelity: QED's parser must see EXACTLY the identifiers written
        # in each statement, with digits preserved (Q3 != Q4, Q12 kept intact).
        seen_vars: set[str] = set()
        for lemma in lines:
            node, free_vars = parse_equation(lemma)
            assert node is not None, f"lemma failed to parse: {lemma}"
            names = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", lemma))
            assert set(free_vars or []) == names, (
                f"parse fidelity failure: parsed={free_vars} names={sorted(names)} lemma={lemma}")
            seen_vars.update(free_vars or [])
        for required in ("Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12",
                         "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11", "V12",
                         "Kp3", "Kp12", "ka_rate"):
            assert required in seen_vars, f"missing Fin 14 variable {required}"
        assert "Q" not in seen_vars and "V" not in seen_vars, (
            "digit-suffixed identifiers collapsed onto bare stem")

        # The export ladder itself must carry a real, fail-closed identifier
        # fidelity guard (not merely a comment): bad inputs must be rejected.
        import export_pbpk_to_qed as ex
        from export_pbpk_to_qed import assert_lemma_fidelity
        assert_lemma_fidelity(lines)
        for bad in (
            "(Q3/Vc) + (Q/Vc) = 0",              # bare stem alongside indexed name
            "(-ka) + (ka) = 0",                   # bare ka splits into k * a
        ):
            try:
                assert_lemma_fidelity([bad])
            except ValueError:
                pass
            else:
                raise AssertionError(f"exporter fidelity guard accepted bad lemma: {bad}")
        assert ex.build_lemmas(
            VT / "src" / "insilico_trial" / "pbpk" / "model.py",
            fin_n=14, parametric=True, saturable=True) == lines

        trace = Path(td) / "fin14_traces.json"
        gate = subprocess.run(
            [sys.executable, str(VT / "scripts" / "verify_formal_gate.py"),
             str(lemmas), "--fin-n", "14", "--strict", "--saturable"],
            cwd=str(ROOT), env={**__import__("os").environ,
                                "PYTHONPATH": str(VT / "src"),
                                "QED_TRACE": str(trace)},
            capture_output=True, text=True,
        )
        out = gate.stdout + gate.stderr
        assert gate.returncode == 0, f"formal gate failed:\n{out[-3000:]}"
        assert "FORMAL GATE PASSED" in out, "FORMAL GATE PASSED marker missing"
        assert "sorry" not in out.lower() and "sorryAx" not in out, "sorry found in Fin 14 gate"
        payload = json.loads(trace.read_text(encoding="utf-8"))
        assert payload.get("verified") is True
        assert sorted(payload.get("axioms") or []) == [
            "Classical.choice", "Quot.sound", "propext"], payload.get("axioms")
        assert payload.get("n_lemmas") == len(lines)

        # The formal gate must itself enforce per-lemma QED parse fidelity and
        # fail closed on a collapsed variable statement.
        import verify_formal_gate as vfg
        vfg._check_parse_fidelity(lines)
        for bad in (
            "(Q3/Vc) + (Q/Vc) = 0",              # bare stem alongside indexed name
            "(-ka) + (ka) = 0",                   # bare ka splits into k * a
        ):
            try:
                vfg._check_parse_fidelity([bad])
            except (ValueError, SystemExit):
                pass
            else:
                raise AssertionError(f"formal gate fidelity guard accepted bad lemma: {bad}")
        print("FIN 14 FIDELITY GAP CLOSED: 25 lemmas, exact parse fidelity, FORMAL GATE PASSED, axioms pinned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
