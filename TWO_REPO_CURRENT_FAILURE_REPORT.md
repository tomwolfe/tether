# Bounded Two-Repository Failure Report — Tether / QED

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git
repositories with no sibling repositories and no prior `.tether` state. Any
minimum/closure language here is bounded to the finite audit universe and
threat model declared in `tether/TWO_REPO_OBJECTIVE_LEDGER.md` as amended;
no unrestricted global minimum is claimed.

Historical reports (`TWO_REPO_FINAL_REPORT.*`, `GLOBAL_MINIMUM_REPORT.md`,
`AURELIUS_GLOBAL_MINIMUM_*`, `TWO_REPO_BASELINE_RECOUNT.json`,
`SYSTEM_STATE.json`, `TWO_REPO_EVIDENCE_MANIFEST.json`) are visibly
quarantined as historical and are not current closure evidence.

## Live state at delivery

- Tether HEAD: `054531ba313462f05e5f49a3d28c7697abc7e935` — clean (`git status --porcelain` empty).
- QED HEAD: `c3f2f3633c93e59a53aff0907016c4b48e72c8f5` — clean (`git status --porcelain` empty; includes mission-contract commits only, no product oracle payload).
- Both `tether/tether.yaml` and `QED/tether.yaml` configure
  `scripts/opencode_tty.py opencode-go/deepseek-v4.1-flash` with
  `OPENCODE_MODEL: opencode-go/deepseek-v4.1-flash`.
- All current missions declare `required_model: opencode-go/deepseek-v4.1-flash`.

## Objective vector: before vs after this pass

Baseline is the Phase 0 fresh-two-repo-clone recount (historical measurement
record, `TWO_REPO_BASELINE_RECOUNT.json`). `null` means unmeasured, never zero.

| # | Component | Before (Phase 0 baseline) | After (this pass) |
|---|-----------|---------------------------|-------------------|
| 1 | `false_green_count` | 19 (historical, anti-gaming-invalid cited sessions) | 0 current closure claims (historical 19 disclosed separately) |
| 2 | `semantic_mismatch_count` | null (unmeasured) | null (unmeasured: no Lean-elaborated statement oracle) |
| 3 | `unreproducible_gate_count` | 1 | 1 (quarantined historical manifest fails closed; current `objective_evidence` artifacts/session evidence not materialized for a fresh two-repo clone; no current fresh-clone report generated) |
| 4 | `surviving_non_equivalent_mutants` | null (unmeasured) | null (unmeasured under operator set v2) |
| 5 | `stale_or_contradictory_claims` | 12 | 0 (the three prior items are fixed by 01d) |
| 6 | `sibling_repo_dependencies` | 2 | 2 (`tether/src/tether/orchestrator.py`, `QED/artifact_guard.py`) |
| 7 | `human_rescue_events` | 19 historical (18 salvage + 1 bootstrap) | 0 this pass; historical 19 disclosed separately |
| 8 | `utility_deficit` | null (unmeasured) | null (unmeasured; no sealed holdout corpus) |
| 9 | `median_sends_to_success` | null | 2.5 over 8 genuine successful current missions excluding salvage (`[2,2,2,2,3,3,3,3]`) |
| 10 | `core_lines_of_code` | 14,886 | 14,886 (Tether 10,183 + QED 4,703) |

Current `stale_or_contradictory_claims`: 0 current stale/contradictory claims
identified after 01d (the three prior items are fixed: generator now computes
objective and rejects manifest-supplied objective fields, current missions
includes 01c and 01d, and baseline banner no longer points to quarantined final
report).

Unreproducible gate detail: running
`python3 scripts/two_repo_report.py --tether-root . --qed-root ../QED --manifest TWO_REPO_EVIDENCE_MANIFEST.json ...`
against the quarantined historical manifest fails closed with
`manifest: unknown top-level field(s): 'baseline_objective', 'final_objective', 'historical_quarantined', 'quarantine_note'`
and writes no outputs. Current `objective_evidence` artifacts/session evidence are
not materialized for a fresh two-repo clone; no current fresh-clone report has
been generated.

## Genuine current-pass missions and preserved sessions

All agent and review sends used `opencode-go/deepseek-v4.1-flash` via
`scripts/opencode_tty.py`.

| Mission | Session | Repo | Status | Review | Sends | Commit |
|---------|---------|------|--------|--------|-------|--------|
| two-repo-00-phase0-ledger | `fe6f5cb86884` | tether | success | approve | 3 | `7054675` |
| two-repo-02-hygiene | `58f77d7e8053` | tether | success | approve | 3 | `cdd1c9a` |
| two-repo-01a-wrapper-fail-closed | `9553d2bef3bf` | tether | success | approve | 3 | `2f916be` |
| two-repo-01a2-wrapper-prompt-classification | `6d7ebc067c1e` | tether | success | approve | 3 | `a0df207` |
| two-repo-01b1-report-salvage-paths | `2f3b1a7fea2f` | tether | success | approve | 2 | `ecc22dd` |
| two-repo-01b2-report-mission-safeguards | `181e4ff83c2a` | tether | success | approve | 2 | `df89d1d` |
| two-repo-01c-phase0-ledger-quarantine | `64b23256dbf7` | tether | success | approve | 2 | `0857305` |
| two-repo-01d-report-computed-objective | `904f2811877d` | tether | success | approve | 2 | `969b529` |

Preserved failed sessions (no payload accepted; trees rolled back clean):
`ad16d1718721`, `d25aa37ca600` (01a); `1410e76424dd`, `9758bd2c089e` (01a2);
`d7322dbeac1a`, `7c115b0e4890`, `4ebc0b96e6e6`, `b2d7d414176a` (01b1);
`7cd54ed75a4d` (01b2 first attempt, empty patch/require_change violation).

Genuine QED mission `qed-16-lean-statement-oracle` was attempted three times
and did not succeed; evidence preserved and trees rolled back clean:
- `f3b3d6d7d423` failed write sandbox (`traces.json` outside `allowed_paths`);
- `3029f9a5b2f1` failed verification (2 mocked-Lean `test_pipeline` tests and
  a pure binding dict test);
- `5e306072de30` failed verification (3 semantic-binding tests due
  `build_statement_binding` invoking Lean and malformed oracle append) then
  exceeded mission wall budget during recovery.
No genuine oracle payload is committed; the Phase 2 semantic oracle gap is
unchanged and `semantic_mismatch_count` remains null.

Work completed this pass:
- `two-repo-01b2-report-mission-safeguards` (`181e4ff83c2a`, review approve):
  report generator now fails closed on weakened cited mission contracts
  (`forbidden_paths`, `sandbox_mode: enforce`, `git_state_guard`, `clean_room`,
  review flags, required model, adapter env model/timeout bounds) and rejects
  duplicate/unknown manifest identifiers/keys. Clean-room verification: 1013
  passed, 47 skipped; ruff and targeted holdout tests passed.
- `two-repo-01c-phase0-ledger-quarantine` (`64b23256dbf7`, review approve):
  ledger amendments (pass-scoped rescue with historical disclosure,
  `utility_deficit` required, generator must compute objective) and visible
  quarantine of the historical reports/manifest/SYSTEM_STATE.
- `two-repo-01d-report-computed-objective` (`904f2811877d`, review approve):
  generator now computes all 10 objective components from live Git/session data
  plus hash-pinned evidence artifacts (baseline, mutation registry, utility
  corpus, rescue ledger, semantic closure, gate evidence, claims audit),
  rejects manifest `baseline_objective`/`final_objective` truth, fails closed
  on missing/malformed/hash-mismatched artifacts and `expected_objective`
  disagreement, with new negative tests; clean-room verification passed.

## Mutation kill-rates and survivors

No operator-set-v2 mutation enumeration or registry exists. Therefore:
- operator-v2 kill-rates by module/operator: **all unmeasured (null)**;
- operator-v2 surviving mutants: **unmeasured (null)**;
- `survivors` registry with file/site/operator/technical argument: absent;
- timeout result class, parallel isolated workers, suite-hash caching: absent.

Historical 4-operator (`negate_compare`, `flip_bool`, `arithmetic`,
`break_return`) measurements only — not closure evidence and not renewed:
- `QED/parser.py`: 524/549 killed, 25 surviving (unresolved).
- `QED/claim_binding.py`: 34/35 killed, 1 surviving documented equivalent.
- `QED/axiom_audit.py`: 60/62 killed, 2 surviving documented equivalent.
- `QED/artifact_guard.py`: 7/7 killed.
- `QED/agentic_pipeline.py` and all declared Tether core modules: unmeasured.

## Utility deficit by shape/class

`utility_deficit` is **null (unmeasured)**. No sealed holdout generators for
declared QED statement shapes or the Tether fault/repair matrix are present as
current closure evidence; the floor (at least one verified holdout proof per
declared QED shape) is not met or measured. Existing
`tests/test_two_repo_holdout_faults.py` and the historical two-seed runs are
historical fixtures only and are not accepted as the sealed utility corpus.

## Rescue events

- This pass: 0 (`human_rescue_events` pass-scoped = 0).
- Historical rescue disclosed separately: 19 = 18 salvage copy-in sessions +
  1 documented bootstrap repair of `scripts/opencode_tty.py` outside a mission.
- Salvage-derived QED Phase 2/3/4 work (listed in
  `salvage_excluded_missions`) is excluded from closure evidence and must be
  redone as genuine missions.

## Exact residual gaps

- **Phase 1 (measurement integrity) incomplete**: report-generator computation
  and its fail-closed tests are implemented by 01d, but current-pass evidence
  artifacts conforming to the new `objective_evidence` schema are not yet
  produced/committed and the quarantined historical manifest cannot drive a
  current report (hence `unreproducible_gate_count=1`).
- **Phase 2 (QED Lean-oracle semantic closure) not done**: no Lean-elaborated
  statement oracle (`#check` / environment pretty-print hash bound to input AST
  hash, inferred type, binders, positivity assumptions, proof source hash,
  axiom report); no adversarial Nat/coercion/binder/implicit-mult/declared-macro/
  qualified-application/denominator/truncating-false-statement corpus.
  `semantic_mismatch_count` remains null.
- **Phase 3 (mutation infrastructure) not done**: operator set v2 missing
  `constant_perturbation`, `boundary_shift`, `swap_operands`,
  `statement_deletion`, `string_literal`, `slice_index`, `exception_handler`;
  no full enumeration, coverage-targeted suites, isolated parallel workers,
  caching, timeout class, or per-entry equivalence registry.
- **Phase 4 (pure-core extraction + survivor closure) not done**: no extraction
  from orchestrator/cli or parser/agentic_pipeline; no survivor closure for
  claim_binding/axiom_audit/parser/agentic_pipeline or any Tether core module;
  no module/operator kill-rate reports; sibling dependencies remain in
  `tether/src/tether/orchestrator.py` and `QED/artifact_guard.py`.
- **Phase 5 (utility holdout) not done**: no sealed holdout generators/corpus,
  no verified holdout proof per declared QED shape, no gated Tether
  arithmetic invariant with axiom audit.
- **Phase 6 (subtraction) not done**: no deletion/simplification attempts;
  core LOC 14,886 not reduced.
- **Phase 7 (saturation + final gate) not done**: no fresh seeded saturation
  passes with independent generators; no fresh-clone final two-repo gate
  producing a current evidence report (generator fails closed as above).
- **Stopping rule**: conditions 1–4 all unmet; closure is not claimed and no
  closure review is requested.

## Next smallest mission

Phase 2 is split into two smaller missions, starting with
`qed-16a-lean-oracle-binding` (QED, narrow paths `agentic_pipeline.py`,
`test_semantic_binding.py`, `test_semantic_closure.py`, `test_pipeline.py`):
- keep `build_statement_binding` pure (no Lean subprocess by default; accept
  optional precomputed oracle data and unit-test pure fields);
- add a separate Lean oracle helper that writes
  `original.rstrip() + "\n\n#check @" + target + "\n"` on its own line, parses
  the target pretty-printed type, hashes it, and binds `input_ast_hash`,
  `binders`, `positivity_assumptions`, `generated_statement`,
  `lean_elaborated_statement`, `lean_elaborated_statement_hash`,
  `proof_sha256`, and `axiom_report` in every success result/trace;
- final run gate recomputes and rejects mismatches;
- update every mocked-Lean test in `test_pipeline.py` to return valid
  `qed_goal : ...` output for the oracle file without weakening assertions;
- then `qed-16b` adds the full adversarial semantic suite and real-Lean
  round-trip.
Do not edit source by hand outside missions.
No product edits were made outside missions this pass.
