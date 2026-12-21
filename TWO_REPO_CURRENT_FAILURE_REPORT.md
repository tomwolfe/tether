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

- Tether HEAD (live state measured before this report commit): `a85d1587813c4151617ac4682cb1696be2c0b83e` — clean (`git status --porcelain` empty).
- QED HEAD (live state measured before this report commit): `63ba4b929e1f4ac8b14229a9fdb88ddad59e0d04` — clean (`git status --porcelain` empty).
- Later mission/report commits advance the tether host HEAD only; the QED HEAD above remains the referenced QED live state.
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
| 2 | `semantic_mismatch_count` | null (unmeasured) | null (unmeasured: Phase 2 Lean-elaborated statement oracle binding + adversarial unit tests implemented and passing; sealed holdout generator code and seed hash commitment now exist, but the raw sealed seed was NOT revealed and no holdout corpus was generated or verified yet, so never zero) |
| 3 | `unreproducible_gate_count` | 1 | 0 (measured from a fresh clone of only `tether/` and `QED/` with no prior `.tether` state at the live HEADs above; all five gates passed; historical manifest still fails closed) |
| 4 | `surviving_non_equivalent_mutants` | null (unmeasured) | null (unmeasured under operator set v2) |
| 5 | `stale_or_contradictory_claims` | 12 | 0 |
| 6 | `sibling_repo_dependencies` | Phase 0: 2 | 0 (no `ProjectAurelius`/`VeriTrial`/`DRIFT`/`Emergentia` tokens remain in declared Tether/QED core modules) |
| 7 | `human_rescue_events` | 19 historical (18 salvage + 1 bootstrap) | 0 this pass; historical 19 disclosed separately |
| 8 | `utility_deficit` | null (unmeasured) | null (unmeasured: sealed holdout generator code and seed hash commitments exist for QED semantic/utility and Tether fault matrix, but the raw sealed seeds were NOT revealed and no holdout corpus was generated or verified yet; per-shape utility floor still unmet) |
| 9 | `median_sends_to_success` | null | 2.0 over 32 genuine successful current missions excluding salvage (`[2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,3,3,3,3,3,3]`; 26 sends of 2 and 6 sends of 3) |
| 10 | `core_lines_of_code` | 14,886 | 15,649 (Tether 10,731 + QED 4,918) |

Current `stale_or_contradictory_claims`: 0 current stale/contradictory claims
identified after refreshing this report with genuine missions
qed-20a/qed-20b/two-repo-05a (plus prior two-repo-01q/01r/01s/01t, qed-18a/qed-18b/qed-18c/qed-19a, 04b/04c,
qed-17a/17c/17d, 01e/01f and genuine QED missions 16a/16c) (the three prior
items fixed by 01d remain fixed: generator computes the objective and rejects
manifest-supplied objective fields, current missions includes 01c, 01d, 01e,
01f, qed-16a, qed-16c, two-repo-04b-remove-sibling-refs-tether,
two-repo-04c-remove-sibling-refs-qed, two-repo-04a-pure-core-extraction,
qed-17a-claim-binding-tests, qed-17c-claim-binding-residual-closure,
qed-17d-claim-binding-registry-complete,
qed-18a-axiom-audit-survivor-tests,
qed-18b-axiom-audit-residual-closure,
qed-18c-axiom-audit-registry-complete,
qed-19a-parser-docstring-tests,
two-repo-01q-objective-evidence-generator,
two-repo-01r-session-checkpoint-optional,
two-repo-01s-report-cache-path-allowlist,
two-repo-01t-report-effective-sandbox-config,
qed-20a-sealed-holdout-generator,
qed-20b-sealed-generator-raw-seed-derivation,
two-repo-05a-sealed-fault-matrix-generator, and the baseline banner no longer
points to the quarantined final report).

Unreproducible gate detail: running
`python3 scripts/two_repo_report.py --tether-root . --qed-root ../QED --manifest TWO_REPO_EVIDENCE_MANIFEST.json ...`
against the quarantined historical manifest still fails closed with
`manifest: unknown top-level field(s): 'baseline_objective', 'final_objective', 'historical_quarantined', 'quarantine_note'`
and writes no outputs. For the current live HEADs above, the measured
fresh-clone report was generated from a fresh clone of only `tether/` and `QED/`
with no prior `.tether` state by running
`python3 scripts/generate_objective_evidence.py --tether-root . --qed-root ../QED --out-dir .tether/evidence --out-json .tether/evidence/REPORT.json --out-md .tether/evidence/REPORT.md`
at those exact HEADs. All five gates passed (tether pytest, tether ruff, tether
mypy, QED pytest, cleanroom clone/toolchain check), and the computed report JSON
gave objective: `false_green_count` 0; `semantic_mismatch_count` null;
`unreproducible_gate_count` 0; `surviving_non_equivalent_mutants` null;
`stale_or_contradictory_claims` 0; `sibling_repo_dependencies` 0;
`human_rescue_events` 0; `utility_deficit` null; `median_sends_to_success` 2.0;
`core_lines_of_code` 15649. `unreproducible_gate_count` is now 0 for the
current live HEADs/measured fresh-clone report, while the stopping rule is still
NOT met because semantic, mutation, and utility components remain null and gaps
remain. The baseline vector is unchanged (false_green 19, semantic null,
unreproducible 1, surviving null, stale 12, sibling 2, rescue 19, utility null,
median null, LOC 14886).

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
| two-repo-01e-refresh-failure-report | `bd774606857b` | tether | success | approve | 2 | (report commit) |
| two-repo-01f-refresh-failure-report-qed16 | `b927bc509676` | tether | success | approve | 2 | (report commit) |
| qed-16a-lean-oracle-binding | `7a55339c100b` | QED | success | approve | 2 | `9cb99a0` |
| qed-16c-adversarial-unit-tests | `01704246ab98` | QED | success | approve | 2 | `313cc3a` |
| two-repo-03a-operator-v2-operators | `941f92824a0f` | tether | success | approve | 3 | `aebe9d3` |
| two-repo-03b-mutation-infrastructure | `29b230cc1b95` | tether | success | approve | 2 | `2fe6023` |
| two-repo-03c-mutation-parallel-coverage | `e1bba2d1909e` | tether | success | approve | 3 | `20ab911` |
| two-repo-04b-remove-sibling-refs-tether | `c4ba56145269` | tether | success | approve | 2 | `a0660da` |
| two-repo-04c-remove-sibling-refs-qed | `6b855ac07a28` | QED | success | approve | 2 | `abbfa28` |
| two-repo-04a-pure-core-extraction | `4932af7834c7` | tether | success | approve | 2 | `2a30f40` |
| qed-17a-claim-binding-tests | `d25b8a8d4be4` | QED | success | approve | 2 | `e58c24e` |
| qed-17c-claim-binding-residual-closure | `d06edb15035b` | QED | success | approve | 2 | `7def353` |
| qed-17d-claim-binding-registry-complete | `e74f8d624577` | QED | success | approve | 2 | `66b73d1` |
| qed-18a-axiom-audit-survivor-tests | `56d2728942b3` | QED | success | approve | 2 | `7b425e1` |
| qed-18b-axiom-audit-residual-closure | `4d6e41d5ab39` | QED | success | approve | 2 | `9963749` |
| qed-18c-axiom-audit-registry-complete | `edfe559cf64e` | QED | success | approve | 2 | `69dcf73` |
| qed-19a-parser-docstring-tests | `058a73a15d6e` | QED | success | approve | 2 | `8a81eae` |
| two-repo-01q-objective-evidence-generator | `d7eb0db71dae` | tether | success | approve | 2 | `f8d6450` (after review-rejected first attempt `d50bc6331f51`) |
| two-repo-01r-session-checkpoint-optional | `90e40186606e` | tether | success | approve | 2 | `5a2d946` |
| two-repo-01s-report-cache-path-allowlist | `3675de503b72` | tether | success | approve | 2 | `027d0d7` |
| two-repo-01t-report-effective-sandbox-config | `2381a2db30c6` | tether | success | approve | 2 | `0427315` |
| qed-20a-sealed-holdout-generator | `87170e44e872` | QED | success | approve | 2 | `ef67dcb` |
| qed-20b-sealed-generator-raw-seed-derivation | `f2e583124b90` | QED | success | approve | 2 | `63ba4b9` |
| two-repo-05a-sealed-fault-matrix-generator | `d615e146ccff` | tether | success | approve | 2 | `a85d158` |

Evidence-preservation commits (not missions): tether `3f1f872` preserving
genuine session evidence for `two-repo-04a-pure-core-extraction` (session
`4932af7834c7`) and QED `bc20833` preserving genuine session evidence for
`qed-19a-parser-docstring-tests` (session `058a73a15d6e`), so a fresh clone
contains the cited session evidence.

Preserved failed sessions (no payload accepted; trees rolled back clean):
`ad16d1718721`, `d25aa37ca600` (01a); `1410e76424dd`, `9758bd2c089e` (01a2);
`d7322dbeac1a`, `7c115b0e4890`, `4ebc0b96e6e6`, `b2d7d414176a` (01b1);
`7cd54ed75a4d` (01b2 first attempt, empty patch/require_change violation);
`3fcd380801a0` (qed-16b-adversarial-semantic: execution timeout, empty
patch/require_change violation; tree clean);
`5a1883e7b292` (operator-v2 first attempt: sandbox violation when recovery
wrote `test_mutation_killrate.py` and `test_autoprobes.py` outside
`allowed_paths`; rolled back);
`9af2d4a4eea1` (qed-17 first attempt: execution timeout/incomplete, registry
check bug; rolled back);
`437635bb4121` (qed-17a first retry: review rejection because namespace test
did not kill `startswith` dot-literal; rolled back);
`d80cba56a74a` (qed-19a first attempt: review rejected test omitted
`split_pair` name; rolled back);
`dae67b23c386` (qed-19a second attempt: review rejected `AttributeError`
special-case for non-top-level nested helper; rolled back);
`d50bc6331f51` (01q first attempt: review rejected substring-based
claims-audit check; payload had to be restored to checkpoint; tree clean);
`05ac9ef41ccd` (two-repo-05a first attempt: review rejected deriving
parameters from public `seed_sha256` instead of the raw seed; rolled back
clean).

Earlier genuine QED mission `qed-16-lean-statement-oracle` was attempted three
times and did not succeed; evidence preserved and trees rolled back clean:
- `f3b3d6d7d423` failed write sandbox (`traces.json` outside `allowed_paths`);
- `3029f9a5b2f1` failed verification (2 mocked-Lean `test_pipeline` tests and
  a pure binding dict test);
- `5e306072de30` failed verification (3 semantic-binding tests due
  `build_statement_binding` invoking Lean and malformed oracle append) then
  exceeded mission wall budget during recovery.
These failed attempts are preserved as history only; the Lean-elaborated
oracle binding and focused adversarial unit tests were later implemented and
committed by genuine QED missions `qed-16a` (`9cb99a0`) and `qed-16c`
(`313cc3a`). `semantic_mismatch_count` remains null because no sealed/exhaustive
closure measurement artifact exists.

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
- `qed-16a-lean-oracle-binding` (`7a55339c100b`, QED, review approve,
  commit `9cb99a0`): real Lean `#check @target` elaborated statement hash
  bound with `input_ast_hash`, `binders`, `positivity_assumptions`,
  `generated_statement`, `proof_sha256`, and `axiom_report` in every success
  result/trace and recomputed in the final gate; pure
  `build_statement_binding`; mocked-Lean compatibility preserved;
  clean-room verification passed.
- `qed-16c-adversarial-unit-tests` (`01704246ab98`, QED, review approve,
  commit `313cc3a`): 225 lines of focused adversarial unit tests for binder
  order, implicit multiplication, declared/unknown macros, qualified
  application, denominator assumptions, and false truncating-reading
  statements; clean-room suites passed.
- `two-repo-03a-operator-v2-operators` (`941f92824a0f`, review approve,
  commit `aebe9d3`): implemented the exact ordered 11-operator set v2
  (`constant_perturbation`, `boundary_shift`, `swap_operands`,
  `statement_deletion`, `string_literal`, `slice_index`, `exception_handler`
  plus the existing 4), deterministic multi-operator sites, fresh-parse
  application, and valid Python mutants; updated mutation/docs/autoprobe/
  killrate tests and README descriptions; clean-room verification passed
  (full tether suite, ruff, mypy).
- `two-repo-03b-mutation-infrastructure` (`29b230cc1b95`, review approve,
  commit `2fe6023`): implemented timeout as its own
  `MutantResult`/`MutationSummary` status excluded from the `kill_rate`
  denominator (with exception and `"timed out"` detail), hash-keyed mutation
  cache (`file sha256 + operator + site + suite_hash`, fail-closed on missing
  `suite_hash`/malformed cache), per-entry equivalence registry JSON requiring
  file/site/operator/technical argument with wildcard rejection (no blanket
  suppression), per-operator counts, and tool timeout reporting; additive tests;
  clean-room verification passed (full tether suite, ruff, mypy).
- `two-repo-03c-mutation-parallel-coverage` (`e1bba2d1909e`, review approve,
  commit `20ab911`): implemented coverage-map loader (schema
  `coverage-map/v1`, fail-closed validation), deterministic
  `select_targeted_suites` preserving candidate order with full-suite fallback,
  isolated parallel mutation workers with per-worker temp copies (excluding
  `.git`/`.tether`), deterministic result ordering, restore-on-finally,
  timeout/skip/cache handling, `MutationSpec` `parallel_workers`, and
  `tools/mutation_killrate.py --coverage-map`; additive tests; clean-room
  verification passed (full tether suite, ruff, mypy).
- `two-repo-04b-remove-sibling-refs-tether` (`c4ba56145269`, review approve,
  commit `a0660da`): genericized orchestrator sibling examples/comments and
  removed hardcoded sibling marker tokens while preserving configured
  `workspace_repos` behavior; clean-room full tether suite, ruff, and mypy
  passed.
- `two-repo-04c-remove-sibling-refs-qed` (`6b855ac07a28`, QED, review approve,
  commit `abbfa28`): removed `ProjectAurelius` token from
  `artifact_guard.py` comment only; QED core suites/lean-compatible tests
  passed.
- `two-repo-04a-pure-core-extraction` (`4932af7834c7`, review approve,
  commit `2a30f40`): extracted pure review/budget helpers
  (`_resolved_adapter_model`, `_adapter_log_fields`, `_verdict_lines`,
  `_parse_review_verdict`, `_failure_signature`, `_OscillationDetector`,
  `_budget_breach`, `_budget_message`) from `orchestrator.py` into new pure
  module `src/tether/review_policy.py` (171 lines) with re-exports and
  `tests/test_review_policy.py`; `orchestrator.py` shrank by net ~152 lines
  (3253->3101 in this pass); clean-room full tether suite, ruff, and mypy
  passed.
- `qed-17a-claim-binding-tests` (`d25b8a8d4be4`, QED, review approve, commit
  `e58c24e`): operator-v2 full enumeration measurement after 17a on
  `claim_binding.py` against `test_axiom_audit.py` recorded 146/157 killed,
  7 timeout, 11 survivors; removed unused `_SECTION_RE` from `claim_binding.py`
  and added 184 lines of behavioral/docstring/namespace/claims tests to
  `test_axiom_audit.py`; clean-room QED core suites passed. Not declared closed:
  the 7 timeout mutants remain unresolved.
- `qed-17c-claim-binding-residual-closure` (`d06edb15035b`, QED, review
  approve, commit `7def353`): added 71 lines of tests killing line 91/179
  survivors and created a 6-entry per-entry equivalence registry; the final
  remeasurement after 17c killed 148/157 (94.27%), 7 timeout, 9 survivors, and
  all 9 survivor mutant rows map to 8 unique EXACT `(file,site,operator)` keys;
  clean-room QED core suites passed. The 7 timeout mutants remain a separate
  unresolved timeout class (not killed, not documented non-terminating), so
  `claim_binding` is not declared closed under the stopping rule.
- `qed-17d-claim-binding-registry-complete` (`e74f8d624577`, QED, review
  approve, commit `66b73d1`): added the two remaining entries (`93:19`
  `swap_operands` covering nested commutative additions and `93:29`
  `constant_perturbation` upper-mid binary-search argument), giving
  `claim_binding_equivalents.json` 8 exact entries; clean-room QED core suites
  passed. All 9 survivor mutant rows are covered by those 8 exact registry
  keys (0 non-equivalent survivors), but the 7 timeout mutants remain
  unresolved and the module is not declared closed.
- `qed-18a-axiom-audit-survivor-tests` (`56d2728942b3`, QED, review approve,
  commit `7b425e1`): initial operator-v2 full enumeration on `axiom_audit.py`
  against `test_axiom_audit.py` recorded 256/347 killed (73.78%), 0 timeout,
  91 survivors; added 579 lines of tests, and the measurement after 18a
  recorded 323/347 killed, 24 survivors.
- `qed-18b-axiom-audit-residual-closure` (`4d6e41d5ab39`, QED, review approve,
  commit `9963749`): added 385 lines of tests plus a 5-entry equivalence
  registry; the final re-measurement recorded 339/347 killed (97.69%), 0
  timeout, 8 survivors.
- `qed-18c-axiom-audit-registry-complete` (`edfe559cf64e`, QED, review approve,
  commit `69dcf73`): completed `axiom_audit_equivalents.json` to 8 exact
  entries covering all 8 survivor unique keys (including three redundant
  leading-quote regex entries).
- Parser operator-v2 parallel survey measurement (before qed-19a): 1579
  mutants, 1242 killed, 325 survivors, 12 timeout, kill rate 0.7926, measured
  with 8 isolated shadow workers against `test_semantic_closure.py` +
  `test_parser_mutation.py`. `qed-19a-parser-docstring-tests`
  (`058a73a15d6e`, QED, review approve, commit `8a81eae`) added a 66-name
  explicit top-level docstring-presence test (79 lines) to
  `test_semantic_closure.py` killing docstring deletion/empty mutants;
  clean-room QED suites passed. Parser survivors/timeouts remain open because
  the survey was not re-run after qed-19a.
- `two-repo-01q-objective-evidence-generator` (`d7eb0db71dae`, review approve,
  commit `f8d6450` after review-rejected first attempt `d50bc6331f51`): added
  `scripts/generate_objective_evidence.py` runtime manifest/evidence generator;
  `scripts/two_repo_report.py` supports utility-corpus `measured:false` => null;
  added evidence seed JSON files and tests; clean-room full suite, ruff, and
  mypy passed.
- `two-repo-01r-session-checkpoint-optional` (`90e40186606e`, review approve,
  commit `5a2d946`): checkpoint head is omitted when behind live HEAD; malformed
  heads still fail closed.
- `two-repo-01s-report-cache-path-allowlist` (`3675de503b72`, review approve,
  commit `027d0d7`): report validator allows only the four exact template cache
  patterns.
- `two-repo-01t-report-effective-sandbox-config` (`2381a2db30c6`, review approve,
  commit `0427315`): `sandbox_mode` is validated from `resolved-config.json` when
  `mission.json` omits it; warn/malformed fail closed.
- Fresh-clone report generation now succeeds and cites the two committed genuine
  session evidence dirs (`two-repo-04a-pure-core-extraction` session
  `4932af7834c7`, `qed-19a-parser-docstring-tests` session `058a73a15d6e`).
- `qed-20a-sealed-holdout-generator` (`87170e44e872`, QED, review approve,
  commit `ef67dcb`): added `sealed_holdout_generator.py` (deterministic
  sealed semantic + per-shape utility corpus for all 9 declared shapes and 6
  adversarial classes), `HOLDOUT_SEED_HASHES.json` (only SHA-256 commitment
  for generator `qed_semantic_utility_v1`), and `test_holdout_generator.py`;
  clean-room QED suites passed.
- `qed-20b-sealed-generator-raw-seed-derivation` (`f2e583124b90`, QED, review
  approve, commit `63ba4b9`): fixed derivation to use
  `HMAC-SHA256(raw_seed, label)` so the public hash cannot regenerate the
  corpus, with sealing tests; clean-room QED suites passed.
- `two-repo-05a-sealed-fault-matrix-generator` (`d615e146ccff`, tether, review
  approve, commit `a85d158`): added `tools/generate_holdout_fault_matrix.py`
  (15 declared fault classes, >=2 deterministic cases each),
  `tools/HOLDOUT_FAULT_SEED_HASHES.json` (hash commitment only), and
  `tests/test_holdout_fault_generator.py` using `HMAC-SHA256(raw_seed, label)`;
  clean-room tether full suite/ruff/mypy passed. Raw sealed seeds are stored
  outside both repos and must be revealed only at saturation; generators fail
  closed on missing/wrong seed.

**AXIOM_AUDIT MODULE IS CLOSED under operator-v2 full enumeration**: 347
mutants enumerated, 339 killed, 8 individually documented technically
equivalent entries, 0 non-equivalent survivors, 0 timeout. This module-level
closure does not change the overall NOT CLOSED status or close any other
module.

`claim_binding` remains not closed: 148/157 killed, 7 timeout, 9 survivors
mapped to 8 exact equivalence entries in `claim_binding_equivalents.json`; its
7 timeout mutants are still unresolved, so `claim_binding` is not declared
closed yet.

## Mutation kill-rates and survivors

Operator set v2 is implemented by 03a, 03b implements timeout-as-own-status,
the hash-keyed mutation cache, the per-entry equivalence registry, and
per-operator counts, and 03c implements coverage-targeted suite selection and
isolated parallel workers. Operator-v2 measurements exist for
`QED/claim_binding.py`, `QED/axiom_audit.py`, and a pre-qed-19a parallel
survey of `QED/parser.py`; `parser.py` is not closed and its survey has not
been re-run after qed-19a.
`claim_binding.py` against `test_axiom_audit.py` was measured after qed-17a at
146/157 killed, 7 timeout, 11 survivors; the final re-measurement after
qed-17c killed 148/157 (94.27%), 7 timeout, 9 survivors, with all 9 survivor
mutant rows mapped to 8 unique EXACT `(file,site,operator)` keys in
`claim_binding_equivalents.json` (6 entries by qed-17c plus the 2 remaining
entries by qed-17d), giving 0 non-equivalent `claim_binding` survivors after
exact registry accounting. The 7 timeout mutants remain a separate unresolved
timeout class (not killed, not documented non-terminating) and `claim_binding`
is not declared closed.
`parser.py` was surveyed in parallel under operator-v2 before qed-19a with 8
isolated shadow workers against `test_semantic_closure.py` +
`test_parser_mutation.py`, measuring 1579 mutants, 1242 killed, 325 survivors,
12 timeout, kill rate 0.7926. qed-19a added a 66-name explicit top-level
docstring-presence test (79 lines) to `test_semantic_closure.py` killing
docstring deletion/empty mutants; the survey was not re-run after qed-19a, so
the 325 survivors and 12 timeouts remain unresolved and `parser.py` is not
declared closed.
`axiom_audit.py` full enumeration measured 256/347 killed (73.78%), 0 timeout,
91 survivors initially; after qed-18a (579 lines of tests) 323/347 killed, 24
survivors; and after qed-18b (385 lines of tests plus a 5-entry registry) the
final re-measurement recorded 339/347 killed (97.69%), 0 timeout, 8 survivors.
qed-18c completed `axiom_audit_equivalents.json` to 8 exact entries covering
all 8 survivor unique keys (including three redundant leading-quote regex
entries), leaving 0 non-equivalent survivors. **AXIOM_AUDIT MODULE IS CLOSED
under operator-v2 full enumeration**: 347 mutants enumerated, 339 killed, 8
individually documented technically equivalent entries, 0 non-equivalent
survivors, 0 timeout. No full operator-v2 enumeration over all declared core
modules exists yet. Therefore:
- operator-v2 kill-rates by module/operator: `claim_binding` aggregate kill
  rate is 148/157 (94.27%) with 7 timeout and 9 exact-registry-covered
  survivors; `axiom_audit` aggregate kill rate is 339/347 (97.69%) with 0
  timeout, 8 documented equivalent survivors and 0 non-equivalent survivors
  (module closed under operator-v2 full enumeration); `parser.py` pre-qed-19a
  parallel survey aggregate has 1579 mutants, 1242 killed, 325 survivors,
  12 timeout, kill rate 0.7926, with survivors/timeouts unresolved because the
  survey was not re-run after qed-19a; per-operator breakdowns and all other
  modules are **unmeasured (null)**;
- operator-v2 surviving mutants: **overall unmeasured (null)** because other
  modules lack full enumeration/registry artifacts; `claim_binding` has 0
  non-equivalent survivors after exact registry accounting, with 7 timeout
  mutants unresolved; `axiom_audit` has 0 non-equivalent survivors, 8
  documented equivalent entries, and 0 timeout; `parser.py` has a pre-qed-19a
  survey with 325 survivors and 12 timeout mutants unresolved, and its survey
  has not been re-run after qed-19a;
- `survivors` equivalence registry exists as a per-entry schema (file/site/
  operator/technical argument; wildcard rejection) and contains 8 exact
  `claim_binding` entries and 8 exact `axiom_audit` entries; no equivalent
  entries exist for other modules;
- full enumeration over every declared core module: absent.

Historical 4-operator (`negate_compare`, `flip_bool`, `arithmetic`,
`break_return`) measurements only — not closure evidence and not renewed:
- `QED/parser.py`: 524/549 killed, 25 surviving (unresolved).
- `QED/claim_binding.py`: 34/35 killed, 1 surviving documented equivalent.
- `QED/axiom_audit.py`: 60/62 killed, 2 surviving documented equivalent.
- `QED/artifact_guard.py`: 7/7 killed.
- `QED/agentic_pipeline.py` and all declared Tether core modules: unmeasured.

## Utility deficit by shape/class

`utility_deficit` is **null (unmeasured)**. Sealed generator code and seed
hash commitments now exist for QED semantic/utility (`qed-20a`/`qed-20b`) and
the Tether fault matrix (`two-repo-05a`), but the raw sealed seeds are
intentionally unrevealed, so no holdout corpus has been materialized or
executed, `utility_deficit` and `semantic_mismatch_count` remain null, and no
verified holdout proof per declared QED shape exists yet; the per-shape
utility floor is still unmet. Existing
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

- **Phase 1 (measurement integrity) incomplete**: report computation and its
  fail-closed tests are implemented by 01d, and the runtime manifest/evidence
  generator is implemented by 01q; fresh-clone report generation is now
  reproducible at the current HEADs (`unreproducible_gate_count=0`), while the
  quarantined historical manifest still fails closed. Only the two cited
  sessions are committed as evidence and additional session evidence may be
  added later; no other component is claimed closed.
- **Phase 2 (QED Lean-oracle semantic closure) incomplete**: core
  Lean-elaborated oracle binding (`#check @target` statement hash bound to
  input AST hash, binders, positivity assumptions, generated statement, proof
  hash, axiom report) and focused adversarial unit tests are now implemented
  and passing by genuine QED missions `qed-16a` and `qed-16c`. Sealed
  generator code and seed hash commitment now exist (`qed-20a`/`qed-20b`), but
  the raw seeds are intentionally unrevealed so no holdout corpus has been
  materialized/executed (so `semantic_mismatch_count` remains null, never
  zero); the broader
  `qed-16b-adversarial-semantic` real-Lean suite timed out with an empty patch
  (`3fcd380801a0`); split remaining adversarial real-Lean cases into smaller
  missions if needed.
- **Phase 3 (mutation infrastructure) incomplete**: operator v2, timeout class,
  cache, equivalence registry, per-operator counts, coverage-targeted suite
  selection, and isolated parallel workers are now implemented by 03a/03b/03c;
  `claim_binding` has a measured operator-v2 result and an 8-entry exact
  equivalence registry, with 7 timeout mutants still unresolved, and
  `axiom_audit` is closed under operator-v2 full enumeration (347 mutants, 339
  killed, 8 individually documented technically equivalent entries, 0
  non-equivalent survivors, 0 timeout). `parser.py` has a pre-qed-19a
  operator-v2 survey (325 survivors, 12 timeout) and remains open pending
  re-measurement and closure. Remaining gaps are full operator-v2 closure
  enumeration over every other declared Tether/QED core module beyond
  `claim_binding`, `axiom_audit`, and surveyed `parser.py`, module/operator
  kill-rate reports for those modules, survivor closure/registry entries for
  every remaining surviving mutant, and full registry/utility artifacts for
  the computed objective (`surviving_non_equivalent_mutants` remains null).
- **Component 6 `sibling_repo_dependencies` now 0**: no
  `ProjectAurelius`/`VeriTrial`/`DRIFT`/`Emergentia` tokens remain in declared
  Tether/QED core modules after genuine missions 04b and 04c.
- **Phase 4 (pure-core extraction + survivor closure) not done**: pure-core
  extraction started with 04a (orchestrator mutable surface reduced; core LOC
  total 15,649 must be reduced in Phase 6 subtraction); QED `axiom_audit` is
  closed under operator-v2 full enumeration (347 mutants enumerated, 339
  killed, 8 individually documented technically equivalent entries, 0
  non-equivalent survivors, 0 timeout). `claim_binding` has 148/157 killed,
  7 timeout, and 9 survivors mapped to 8 exact equivalence entries, but its 7
  timeout mutants are still unresolved and the module is not declared closed.
  `parser.py` has an operator-v2 survey with 325 survivors and 12 timeouts
  before qed-19a and remains open pending re-measurement after qed-19a and
  remaining behavioral tests/registry; QED `agentic_pipeline.py` and ALL
  declared Tether core modules remain unmeasured under operator-v2 full
  enumeration. Phase 3 evidence artifacts, Phase 5 utility holdout, Phase 6
  subtraction (core LOC 15,649), and Phase 7 saturation/final gate remain
  undone.
- **Phase 5 (utility holdout) not done**: sealed generator code and seed hash
  commitments now exist for QED semantic/utility (`qed-20a`/`qed-20b`) and the
  Tether fault matrix (`two-repo-05a`), but the raw seeds are intentionally
  unrevealed, so no holdout corpus has been materialized/executed,
  `utility_deficit` and `semantic_mismatch_count` remain null, and no verified
  holdout proof per declared QED shape exists yet (per-shape utility floor
  still unmet); no gated Tether arithmetic invariant with axiom audit. Next
  phases (Phase 6 subtraction and Phase 7 saturation/final gate) are unchanged.
- **Phase 6 (subtraction) not done**: no deletion/simplification attempts;
  core LOC is 15,649 (Tether 10,731 + QED 4,918), so subtraction is needed,
  not reduced; core LOC must not grow in phase 6.
- **Phase 7 (saturation + final gate) not done**: no fresh seeded saturation
  passes with independent generators; fresh-clone report generation succeeds at
  the current HEADs, but no fresh-clone final two-repo saturation/final gate
  measurement exists and the stopping rule remains unmet.
- **Stopping rule**: conditions 1–4 all unmet; closure is not claimed and no
  closure review is requested.

## Next smallest mission

Priority (c) timeout-mutant resolution: resolve the 7 `claim_binding` and 12
`parser` timeout mutants by shrinking per-mutant suites via the coverage map
so timeouts become kills or prove non-termination; timeout is never counted as
killed without proof. All Phase 2–7 residual gaps remain open: Phase 3 evidence
artifacts, Phase 5 utility holdout, Phase 6 subtraction (core LOC 15,649), and
Phase 7 saturation/final gate remain undone, and the stopping rule is NOT met.

Objectives remain far from closure: remaining gaps above remain open, no
overall closure is claimed, and the bounded stopping rule is NOT met.

Do not edit source by hand outside missions.
No product edits were made outside missions this pass.
