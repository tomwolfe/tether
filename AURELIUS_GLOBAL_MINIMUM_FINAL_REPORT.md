# ProjectAurelius Global-Minimum Closure Report (2026-12-17)

Control plane: Tether (`opencode` worker adapter, `command` independent reviewer adapter).
Model pin in every mission: `opencode-go/deepseek-v4.1-flash` (`required_model` enforced).
All missions ran with `clean_room: true`, `git_state_guard: true`, `sandbox_mode: enforce`,
mutation `fail_below: 1.0`, explicit budgets, and independent review.

## Gap 1 - Kernel signature
- Session: `8586482d98ae` (mission `aurelius-gap1-signature`), status success, attempt 1.
- Change: added `ProjectAurelius/src/aurelius/kernel_signature.py` with canonical
  body-minus-signature SHA-256 digest, fail-closed placeholder/tamper verification,
  and JSON-object load guard. `engine/aurelius_kernel.json` already carried the
  matching real hash (`sha256:a821333b...`); placeholder/missing/stale all raise.
- Verification: passed (`tools/verify_aurelius_signature_gap.py`); signature is not
  `placeholder`, matches canonical content hash, and changes when kernel content changes.
- Mutation: `6/6` killed, kill rate 1.0 (`target_source: changed`).
- Review: APPROVE (independent `command` adapter). Sandbox: `[]`.
- Commit: ProjectAurelius `0fd45a1`.
- Residual gap: none.

## Gap 2 - DFT cache NaN fail-closed
- Session: `612cea82a25b` (mission `aurelius-gap2-dft-cache`), status success, attempt 2
  after `reset_to_checkpoint` repair of an initial mutation survivor.
- Change: `dft_validator.py` recursive finite-value validation; `DFTValidator._load_cache`
  and `_read_geom_cache` now raise `ValueError` on NaN/Inf. `dft_cache.json` remains strict
  JSON `{}` with no fabricated values (no NaN row).
- Verification: passed (`tools/verify_aurelius_dft_cache_gap.py` + 86 focused pytest).
- Mutation: `3/3` killed, kill rate 1.0. Review: APPROVE. Sandbox: `[]`.
- Commit: ProjectAurelius `8484276`.
- Residual gap: none.

## Gap 3 - Tier 1 evaluation performance
- Session: `d9266b142a41` (mission `aurelius-gap3-tier1-perf`), status success, attempt 1
  after earlier attempts were repaired for weak mutation pins and a `_format_score`
  rounding semantic drift flagged by review (restored original `:.1f` semantics).
- Change: canonical-SMILES memoisation for precursor matching/coverage/BRICS/XYZ;
  numpy TOM batch for n<=200; shared raw xTB SP cache reused by SP gate; flattened
  parallel neutral+anion xTB batch with finite-only atomic disk EA cache (`AURELIUS_REDUCTION_CACHE`);
  pipeline singleton prewarm; single `cpu_seconds` assignment.
- Verification: passed deterministic fixed seed 42/input benchmark:
  baseline wall 5.200s, timed 0.549s, speedup 9.47x; cold pass real xTB calls 164;
  106/106 candidate smiles/scores identical (max diff 0 <= 1e-6); focused pytest 86 passed.
- Mutation: `15/15` killed, kill rate 1.0. Review: APPROVE. Sandbox: `[]`.
- Commit: ProjectAurelius `61ded8d` (plus `.gitignore` runtime cache hygiene `cfe4602`).
- Residual gap: none.

## Gap 4 - Fin 14 theorem fidelity
- Session: `4644b04b437b` (mission `aurelius-gap4-fin14-fidelity`), status success, attempt 2
  after test-failure repair (`reset_to_checkpoint`).
- Change: `export_pbpk_to_qed.py::assert_lemma_fidelity` applied to emitted lemmas
  (rejects bare `ka` and digit-suffixed/bare-stem Q/V hazards); `verify_formal_gate.py::_check_parse_fidelity`
  requires QED parser free variables == statement identifiers before Lean; G8 marked CLOSED.
- Verification: passed; Fin 14 export emits 25 lemmas with exact parse fidelity;
  `FORMAL GATE PASSED`, zero sorry, axioms exactly `[propext, Classical.choice, Quot.sound]`;
  VeriTrial bridge mutation fast suite passed.
- Mutation: `6/6` killed, kill rate 1.0. Review: APPROVE. Sandbox: `[]`.
- Commits: QED `8d21a48`, VeriTrial `53890db`.
- Residual gap: none.

## Final integrated gate
- Session: `ec4030834848` (mission `aurelius-global-minimum-final-gate`), status success.
- Clean-room copy: QED, VeriTrial, DRIFT, Emergentia, ProjectAurelius.
- Verification: 16/16 commands passed; 5/5 probes passed, including:
  all four gap helpers; ProjectAurelius pytest `-m "not slow"` green; `benchmark_unified.py`
  `ALL TOLERANCES MET`; EA vs random `gate_pass=True`; frozen protocol OK;
  global-minimum evidence OK; label-confound audit OK; `NETWORK_LEAKAGE_SCAN CLEAN`;
  QED Aurelius export axiom gate OK; QED 22/22 tests; QED axiom-audit tests;
  VeriTrial bridge tests; DRIFT scientific validation.
- Mutation: `3/3` killed, kill rate 1.0 (`target_source: baseline`).
- Review: APPROVE (independent `command` adapter). Sandbox `[]`; no git-state violations.
- SYSTEM_STATE ledger: re-audited (`--write`) and `--check` green after committing.

## Global-minimum verdict
All four named gaps are closed with direct clean-room verification evidence and
mutation kill rate 1.0; the final integrated gate is green on the committed tree;
no bar (novelty, rediscovery, EA gate, leakage scan, reproducibility/protocol)
regressed. The bounded global-minimum claim for the declared scope is SUPPORTED.
