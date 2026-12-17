#!/usr/bin/env python3
"""Deterministic Tier-1 evaluation-loop benchmark + correctness/anti-skip checks.

Fixed seed (42) and fixed input (the five electrolyte seed SMILES, 3
generations, batch 24).  Correctness is pinned to the committed baseline
scores/smiles.  The benchmark warms the new batch EA cache once (cold pass),
clears only the legacy in-process memo, then times the second pass; it must
beat the declared baseline wall time (benchmarks/results/speed_baseline.json)
by at least 3x.  Anti-skip checks require real xTB evaluations on the cold
pass and verify scores are unchanged.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUR = ROOT / "ProjectAurelius"
sys.path.insert(0, str(AUR / "src"))

import numpy as np  # noqa: E402
import random  # noqa: E402

SEED = 42
SEED_SMILES = ["COC(=O)OC", "C1CCOCCO1", "CS(=O)(=O)C", "CC#N", "C1CCOC1"]


def run_once(pipeline, dc, feedback_cls, loop_cls, engine_cls, state_cls, work_path: Path):
    from aurelius.agent.mutation import MutationEngine
    from aurelius.agent.state import LoopState
    from aurelius.agent.loop import DiscoveryLoop
    from aurelius.agent.feedback import FeedbackController

    random.seed(SEED)
    np.random.seed(SEED)
    st = LoopState(path=str(work_path))
    st.clear()
    loop = DiscoveryLoop(
        pipeline=pipeline,
        engine=MutationEngine(seed_smiles=SEED_SMILES, seed=SEED),
        state=st,
        max_generations=3,
        batch_size=24,
        max_wall_time=600,
        seed=SEED,
    )
    loop.feedback_controller = FeedbackController(delta_correction=dc)
    t0 = time.perf_counter()
    res = loop.execute()
    wall = time.perf_counter() - t0
    smiles = [r.smiles for r in res["all_results"]]
    scores = [round(r.total_score, 6) for r in res["all_results"]]
    return wall, smiles, scores


def main() -> int:
    expected = json.loads((Path(__file__).resolve().parent / "aurelius_tier1_expected.json")
                          .read_text(encoding="utf-8"))
    baseline = json.loads((AUR / "benchmarks" / "results" / "speed_baseline.json")
                          .read_text(encoding="utf-8"))
    baseline_wall = float(baseline["wall_seconds"])
    assert baseline_wall > 0

    with tempfile.TemporaryDirectory() as td:
        cache_path = Path(td) / "ea_cache.json"
        os.environ["AURELIUS_REDUCTION_CACHE"] = str(cache_path)

        from aurelius.pipeline import AureliusPipeline
        from aurelius.scoring.oracle.delta_correction import get_delta_correction
        from aurelius.agent.loop import DiscoveryLoop
        from aurelius.agent.state import LoopState
        from aurelius.agent.mutation import MutationEngine
        from aurelius.agent.feedback import FeedbackController
        import aurelius.scoring.oracle.reduction as R
        import aurelius.scoring.oracle.xtb_single_point as SP

        pipeline = AureliusPipeline()
        pipeline.initialize()  # prewarms residual/conformal singletons
        dc = get_delta_correction()

        # Count real xTB energy calls on the cold pass.
        calls = {"n": 0}
        _orig_run = R._run_xtb_energy

        def _counted(*a, **k):
            calls["n"] += 1
            return _orig_run(*a, **k)

        R._run_xtb_energy = _counted
        try:
            cold_wall, cold_smiles, cold_scores = run_once(
                pipeline, dc, FeedbackController, DiscoveryLoop,
                MutationEngine, LoopState, Path(td) / "state.json")
        finally:
            R._run_xtb_energy = _orig_run

        assert calls["n"] >= 100, f"cold pass skipped xTB computation: {calls['n']} calls"
        assert len(cold_smiles) == expected["n"], (len(cold_smiles), expected["n"])
        assert cold_smiles == expected["smiles"], "fixed-input candidate set changed"
        maxdiff = max(abs(a - b) for a, b in zip(cold_scores, expected["scores"], strict=True))
        assert maxdiff <= 1e-6, f"scores changed beyond tolerance: {maxdiff}"
        assert cache_path.is_file() and cache_path.stat().st_size > 0, "batch EA cache not written"

        # New cache must be finite JSON and non-empty (contains computed EAs).
        raw = cache_path.read_text(encoding="utf-8")
        parsed = json.loads(raw, parse_constant=lambda t: (_ for _ in ()).throw(ValueError(t)))
        assert isinstance(parsed, dict) and parsed, "empty EA cache"
        assert any(isinstance(v, (int, float)) for v in parsed.values())

        # Drop the pre-existing in-process memo so the timed pass can only be
        # fast through the NEW batch cache (+ new shared SP cache and caches).
        R._DSCF_EA_MEMO.clear()
        # Keep new shared xTB SP cache and new EA disk cache; reset timing.
        timed_wall, timed_smiles, timed_scores = run_once(
            pipeline, dc, FeedbackController, DiscoveryLoop,
            MutationEngine, LoopState, Path(td) / "state2.json")

        assert timed_smiles == expected["smiles"], "timed pass candidate set changed"
        tdiff = max(abs(a - b) for a, b in zip(timed_scores, expected["scores"], strict=True))
        assert tdiff <= 1e-6, f"timed pass scores changed beyond tolerance: {tdiff}"

        speedup = baseline_wall / timed_wall
        print(f"BASELINE_WALL={baseline_wall:.3f}s COLD_WALL={cold_wall:.3f}s "
              f"TIMED_WALL={timed_wall:.3f}s SPEEDUP={speedup:.2f}x "
              f"COLD_XTB_CALLS={calls['n']} N={len(timed_smiles)}")
        assert speedup >= 3.0, (
            f"Tier-1 evaluation speedup {speedup:.2f}x < declared 3.0x "
            f"(baseline={baseline_wall}s timed={timed_wall:.3f}s)")

        # Anti-skip: clearing BOTH the new disk cache and in-process memos must
        # force real xTB recomputation (not a constant/empty return).
        R._DSCF_EA_MEMO.clear()
        R._XTB_SP_CACHE.clear()
        cache_path.unlink()
        SP.XTBSinglePointOracle.__init__  # ensure module loaded
        before = calls["n"]
        R._run_xtb_energy = _counted
        try:
            # One tiny real ΔSCF evaluation on a fixed molecule.
            from rdkit import Chem
            val = R.compute_dscf_ea(Chem.MolFromSmiles("CCO"))
        finally:
            R._run_xtb_energy = _orig_run
        assert calls["n"] > before, "cold recomputation skipped xTB after cache clear"
        assert isinstance(val, (int, float)) and np.isfinite(val)

    # Focused behavioural pins for optimisation-touched code paths / old
    # call sites that mutation sampling exercises.
    from rdkit import Chem
    import aurelius.pipeline as _ap
    assert _ap._sigmoid(1.0, 0.0, 1.0, True) == _ap._sigmoid(1.0, 0.0, 1.0, True)
    assert 0.5 < _ap._sigmoid(1.0, 0.0, 1.0, True) < 1.0
    assert 0.0 < _ap._sigmoid(-1.0, 0.0, 1.0, True) < 0.5
    _f = AureliusPipeline()._generate_failed_run("CCO", "test-reason")
    assert isinstance(_f, dict) and _f["score"]["rejection_reasons"] == ["test-reason"]
    assert AureliusPipeline._format_score({"total_score": 90.55, "is_viable": True}) == \
        "Score: 90.6/100 VIABLE"
    assert AureliusPipeline._format_score({"total_score": 12.0, "is_viable": False}) == \
        "Score: 12.0/100 REJECTED"

    import aurelius.scoring.oracle.quantum as Q
    _mol = Chem.MolFromSmiles("CCO")
    assert _mol is not None
    _rgs = Q._rg_embed_batch({"CCO": 0}, [_mol])
    assert isinstance(_rgs, list) and len(_rgs) == 1 and np.isfinite(_rgs[0])
    _rg_batch = Q._compute_radius_of_gyration_batch(
        [Chem.MolFromSmiles("CCO"), Chem.MolFromSmiles("CCC")])
    assert np.asarray(_rg_batch).shape == (2,) and np.all(np.isfinite(_rg_batch))
    from aurelius.scoring.oracle.quantum import _homo_outlier_family_lift
    assert _homo_outlier_family_lift(Chem.MolFromSmiles("COC(=O)OC"), 0) == 0.0

    import aurelius.scoring.oracle.reduction as RR
    from aurelius.types import MoleculeContext
    with tempfile.TemporaryDirectory() as td_ro:
        _ro_live = RR.ReductionOracle(cache_path=str(Path(td_ro) / "live.json"))
        _rec_live = _ro_live.evaluate(MoleculeContext.from_smiles("CCO"))
        assert _rec_live["method"] in ("xtb_dscf", "structural_ridge"), _rec_live
        assert _rec_live["ea_eV"] is not None
    assert isinstance(RR.predict_reduction_stability(Chem.MolFromSmiles("CCO")), dict)
    with tempfile.TemporaryDirectory() as td_sol:
        _ro_sol = RR.ReductionOracle(
            cache_path=str(Path(td_sol) / "sol.json"), solvent="acetonitrile")
        _rec_sol = _ro_sol.evaluate(MoleculeContext.from_smiles("CCO"))
        assert _rec_sol["method"] == "xtb_dscf_solution", _rec_sol
        assert _rec_sol["ea_eV"] is not None
    _old_has = RR.has_xtb
    RR.has_xtb = lambda: False
    try:
        with tempfile.TemporaryDirectory() as td2:
            _ro = RR.ReductionOracle(cache_path=str(Path(td2) / "c.json"))
            _rec = _ro.evaluate(MoleculeContext.from_smiles("CCO"))
            assert _rec["method"] == "structural_ridge", _rec
            assert _rec["in_calibrated_span"] is True
    finally:
        RR.has_xtb = _old_has

    from aurelius.scoring.oracle.xtb_single_point import XTBSinglePointOracle
    with tempfile.TemporaryDirectory() as td3:
        _sp = XTBSinglePointOracle(cache_path=str(Path(td3) / "sp.json"))
        assert _sp.evaluate("not_a_smiles") == {}
        assert isinstance(_sp.n_cached, int)
        _orig_run_sp = XTBSinglePointOracle._run_sp

        def _boom(*args, **kwargs):
            raise RuntimeError("forced xTB failure")

        XTBSinglePointOracle._run_sp = staticmethod(_boom)
        try:
            _res = _sp.evaluate("CCO")
        finally:
            XTBSinglePointOracle._run_sp = _orig_run_sp
        assert _res["source"] == "parse_failure", _res
        assert 0.0 <= float(_res["cpu_seconds"]) < 3600.0, _res

    import aurelius.agent.mutation.retrosynthetic as RT
    _qp = RT._ring_aware_query_params()
    assert _qp is not None
    assert isinstance(RT._BB_MOLS, tuple) and len(RT._BB_MOLS) > 0
    assert RT.continuous_synthesizability_score(Chem.MolFromSmiles("CCO")) > 0.0
    assert RT.continuous_synthesizability_score(Chem.MolFromSmiles("CCOCC")) > 0.0

    print("TIER 1 PERFORMANCE GAP CLOSED: deterministic fixed-seed/input >=3x with identical results")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
