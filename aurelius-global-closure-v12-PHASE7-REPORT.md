# ProjectAurelius Global Closure - Phase 7 Report (Mission v12, session 7b472fd0)

Operator-assembled from in-gate clean-room evidence (attempt-02, all 12
verification commands True) plus measurement-only regeneration on the
identical committed tree. No science edits after the gate.

## HEADs (all clean, committed)

- DRIFT `f91eee8`, Emergentia `6f7aee4`, QED `d7748a9`,
  tether `d2b4ce2`, VeriTrial `cc5d4ef`,
  ProjectAurelius `da360b0` (+ evidence commit below)

## Frozen-bar verdicts (same clean-room run, in-gate regenerated)

- `benchmark_unified.py`: ALL TOLERANCES MET, exit 0.
- Discovery MIN-gated: nov_min **0.9637** (>= 0.80), seeded-exact
  rediscovery MIN **0.8067** (>= 0.50), score gaps all > 0,
  duplicates top-50 = 0, trivial hits = none, min retrosynthetic
  depth top-10 = 2 (> 1).
- Oracle: LPM NIST rho 0.9399 / MAE 0.3135; LPM unseen DFT rho 0.4319;
  dielectric verified rho 0.9585 / MAE 2.7833, commercial MAE 1.8016,
  max_err 16.97 (<= 50), p95 12.49 (<= 15); viscosity rho 0.5736;
  donor rho 0.1885 (transparency only, removed from scoring).
- TOM LUMO unseen rho 0.0863 -> **gated out of ranking** (aspirational
  path not met, gate-out path taken, fail-closed check present).
- Solution EA: calibration stays exactly (1.0, 0.0), n_onsets = 10
  (not > 10, so no rank-preserving-fit claim),
  status **gated_out_with_pin**. No silent use.
- Closed-loop (scaffold-disjoint): permutation p = 0.0009,
  mean_gap = 0.0171; budget-20 edges: MAE p = 0.0083 d = 0.68,
  rho p = 0.0117 d = 0.64 vs random; vs random_top_k MAE p = 0.0177,
  rho p = 0.0303; sabotage/poison-guard covered in
  test_closed_loop_efficacy (in-gate green).
- EA vs random: **EA GATE: PASS** at 20/40/60, all p <= 0.0007,
  Cohen d up to +5.98.
- Formal: QED lake build clean, 15 theorems preserved, zero sorry /
  sorryAx / admits, axioms exactly
  [propext, Classical.choice, Quot.sound]. QED core domain-agnostic
  (no chemistry vocabulary in parser/agentic_pipeline).
- Mutation: **60/60 killed, kill_rate 1.0, target_source baseline**,
  6/6 on each of the ten frozen targets.
- Leakage scan: NETWORK_LEAKAGE_SCAN CLEAN.
- Cross-repo: QED / VeriTrial / Emergentia / DRIFT gates green, trees clean.

## Per-seed table (novel_scaffold / rediscovery_exact / score_gap)

- 42: 0.9656 / 0.8116 / +38.26
- 123: 0.9649 / 0.8071 / +31.73
- 7: 0.9637 / 0.8073 / +34.92 (nov_min seed)
- 2024: 0.9660 / 0.8116 / +31.66
- 99: 0.9645 / 0.8067 / +32.15
- Recovered (seeded-exact) sets identical across reruns; screened sets
  differ (seeds_diverge = true). Candidate overlap mean 0.6771 (< 1).

## Jaccard table (per seed pair: top50 / screened / fringe / novel)

- 42-123: 0.5577 / 0.7604 / 0.6349 / 0.5417
- 42-7: 0.8372 / 0.9444 / 0.9123 / 0.8750
- 42-2024: 0.6400 / 0.8667 / 0.7895 / 0.7209
- 42-99: 0.7021 / 0.8667 / 0.7895 / 0.7442
- 123-7: 0.5769 / 0.7634 / 0.6333 / 0.5532
- 123-2024: 0.6038 / 0.6702 / 0.4918 / ~0.55
- 123-99: 0.5660 / 0.6882 / 0.5167 / 0.5532
- 7-2024: 0.6600 / 0.8111 / 0.7018 / 0.6977
- 7-99: 0.7609 / 0.8736 / 0.7963 / 0.7619
- 2024-99: 0.8667 / 0.9259 / 0.8750 / 0.9211

## Score decomposition (deliverable top 5 of 20)

Each candidate carries recomputed dielectric / viscosity / li_solv
components plus xtb DeltaSCF EA and HOMO:

- CCS(C)(=O)=O score 97.60: diel 32.37, visc 2.06, li 2.92,
  EA -2.281 eV (xtb_dscf), HOMO -11.17 eV (xtb_sp), depth 2
- CC(C)OCS(C)(=O)=O score ~97: EA -2.2765 eV, depth 2
- CCOCS(C)(=O)=O EA -2.2628 eV, depth 2
- COCS(C)(=O)=O EA -2.242 eV, depth 2
- COCCOCS(C)(=O)=O EA -2.1949 eV, depth 2
- Worst of 20: 80.0. Min depth 2. Dedupe by canonical SMILES (44
  unique from 205 pooled), trivial dropped 0, shallow dropped 33,
  unsafe dropped 2 (fail-closed `aurelius.safety`).

## Timing table (seed 42, n = 124, wall 8.667 s, 14.31 mol/s)

- evaluate 8.1544 s (94.1%), generate 0.4444 s (5.1%),
  select 0.0989 s (1.1%), record 0.0343 s, filter 0.0056 s.
- Loop is ~94% oracle-evaluate-bound: Tier 1 3x remains an OPEN GAP,
  Tier 2 deferred per mission constraints.

## Mixture synergy table

- 15 binary mixtures tested, 15 valid. Defined synergy =
  mixture property minus fraction-weighted linear blend
  (documented in deliverable provenance). Proxies per mixture in
  `benchmarks/results/unified_benchmark.json` (`mixtures` key):
  dielectric_proxy range 2.97-81.52, viscosity_proxy 0.34-2.74,
  li_solvation_proxy 2.10-3.50.

## Validated candidates safety + DFT status

- Safety: fail-closed filter; `N#CF` literal returns unsafe=False and
  cannot reach the deliverable. Two nitrile-fluoroether candidates
  (`N#CCOCOC(F)(F)F`, `N#CCOC(F)(F)F`) pass `is_safe` (nitrile +
  fluorinated ether, no N-F bond) - reported explicitly, not hidden.
- DFT: **RERANKED 20/20** with real xTB DeltaSCF EA + SP HOMO
  (xTB found at `.../envs/xtbtools/bin/xtb`; manifest status RERANKED,
  method labels `xtb_dscf`/`xtb_sp` on every candidate).
  No values faked; nothing labeled reranked without values.

## Reproducibility note

Post-gate measurement-only regeneration on committed tree `da360b0`
reproduced `validated_candidates.json` **bit-identically**
(md5 c0a8e203723708460130d3cc3f96462d) and `ea_vs_random.json`
identically (EA GATE: PASS); `unified_benchmark.json` differs by 4
lines (run metadata only), ALL TOLERANCES MET again.

## Remaining gaps (named explicitly - global minimum NOT claimed)

1. `engine/aurelius_kernel.json` `signature` field is still the
   string `"placeholder"` - needs a real hash or field removal
   (source change, requires re-gate; not done here).
2. `dft_cache.json` entry `COC(=O)OC` holds NaN - needs removal/fix
   with real values (source/data change, requires re-gate; grounding
   was NOT defaulted to 1.0 anywhere - fail-closed holds).
3. Tier 1 3x speedup remains an OPEN GAP (loop 94% evaluate-bound).
4. Formal coverage is 15 theorems (Fin 6 default); Fin 14 fidelity
   lemmas are future Phase-5 work, one lemma + one exporter pin at
   a time.

## Proofs preserved

- Session `7b472fd0` (mission v12): report.json (12/12 verification
  True), verification/attempt-02.json (in-gate evidence incl. tables
  above), verification/mutation.json (60/60 baseline).
- Review gate rejected twice on structural/deliverable grounds after
  every technical bar passed; this report is the operator-authored
  Phase 7 deliverable answering the rejection. No bars lowered, no
  tests deleted, no commits amended.
