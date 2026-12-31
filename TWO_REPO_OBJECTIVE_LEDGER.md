# Bounded Two-Repository Objective Ledger — Tether / QED

**Status:** Phase 0 freeze (2026-12-18)
**Bounded universe:** ONLY `tether/` and `QED/` as cloned from their own Git
repositories with no sibling repositories and no pre-existing `.tether`
session state. Language about a "minimum" in this ledger and any report
derived from it is bounded to this finite audit universe and the declared
threat model; it is not a claim about unrestricted global minimality.

This ledger is the single authoritative definition of the finite audit
universe, the lexicographic objective vector, the measurement rules, and the
stopping rule for the two-repository dogfooding pass. Historical reports and
six-repository portfolio artifacts are not current evidence for this ledger.

## 1. Finite audit universe

### 1.1 Tether core modules

Every Python module under `tether/src/tether/` is core. The finite Tether
core inventory is exactly the actual Python modules present under
`tether/src/tether/`; an entry that does not exist in that tree is a
phantom/stale claim and must not be listed as core.

- `__init__.py`, `__main__.py`
- `audit.py`, `cleanroom.py`, `cli.py`, `config.py`,
  `git_safety.py`, `kernel.py`, `manifest.py`, `mission.py`, `models.py`,
  `orchestrator.py`, `reliability.py`, `review_policy.py`,
  `verification.py`
- `adapters/__init__.py`, `adapters/base.py`, `adapters/command.py`,
  `adapters/experimental.py`, `adapters/mock.py`

Supporting executable tools in scope: `tether/scripts/opencode_tty.py`,
`tether/scripts/audit_system_state.py` (quarantined portfolio ledger helper;
must not be a core two-repo gate), `tether/tools/mutation_killrate.py`,
`tether/tools/run_in_repo.py`, `tether/tools/verify_guardrails.py`.

Out of core scope (downstream portfolio machinery): six-repository evidence
collectors/report generators, `tools/verify_*` domain verifiers,
`tools/portfolio_*`, and portfolio mission files. They must not be required
by core two-repository gates.

Phase 0 inventory correction note: section 1.1 was corrected from the live
tree (24 live modules under `tether/src/tether/`), including `kernel.py` and
`review_policy.py` and excluding previously deleted legacy modules. The
deleted `_oscillation_fixture.py` fixture is historical only and is not a
live module. Canonical-suite, module-coverage, and historical baseline rows
for deleted modules are historical only.

Phase B deletion note: the live `untracked_helper.py` dogfood fixture was deleted by genuine mission `two-repo-91b-phaseB-delete-untracked-helper-redo` together with its fixture test, mutation report, and evidence registry entries. The live core inventory excludes it; its historical baseline table row remains a baseline record only and no floor, suite, or bar is lowered.

### 1.2 QED core modules

- `parser.py` — declared grammar, tokenizer, macro expansion, AST, canonical
  form, statement-shape predicates.
- `agentic_pipeline.py` — type inference, Lean statement generation, tactic
  orchestration, final binding/run gates.
- `tactic_selection.py` — pure AST-driven tactic selection policy
  (StatementShape, GoalState, shape facts, plans, atomic-step composition).
- `lean_invocation.py` — isolated Lean compiler/process invocation (Lean
  discovery, Lake environment, oracle check, axiom report execution).
- `lean_audit.py` — isolated audit and axiom-report validation helpers
  (sorry detection, theorem-name discovery, trace/artifact writing).
- `axiom_audit.py` — generic fail-closed multi-theorem axiom audit.
- `claim_binding.py` — declaration discovery and statement hashing.
- `artifact_guard.py` — snapshot/restore of generated tracked artifacts.

Supporting tests/gates in scope: `test_pipeline.py`, `test_axiom_audit.py`,
`run_tests.py`, `run_killrate.py`, `conftest.py`, `check_sorry.py`,
`check_parser.py`, `check_type.py`, `check_tactic.py`,
`check_integration.py`, `check_qed02_revised.py`, `verify_pbpk_lemmas.py`.
Downstream domain exports (`AureliusExport.lean`, `VeriTrialExport.lean`,
`DriftExport.lean`, `EmergentiaExport.lean`, `Compartmental.lean`,
`scripts/check_fin14_exports.py`, `scripts/check_aurelius_export.py`, and
their missions) are quarantined from QED's core objective and must not be
required for a clean clone containing only `tether/` and `QED/`.

### 1.3 Current missions

Mission files are audited in both repositories. Any mission that is current
gate evidence must declare `required_model: opencode-go/deepseek-v4.1-flash`
and configure both agent and review commands through
`scripts/opencode_tty.py opencode-go/deepseek-v4.1-flash`. Mock adapters are
permitted only in deterministic unit/fault-injection tests, never as
real-agent closure evidence.

The current two-repository closure mission set is recorded in
`TWO_REPO_CURRENT_MISSIONS.json`. Everything else is classified as one of
`regression_fixture`, `historical_record`, `downstream_coupling`, or `dead`
in the baseline inventory and cannot support a current closure claim.

### 1.4 Documented mechanically checkable claims

- `tether/README.md`, `tether/docs/ADAPTERS.md`,
  `tether/docs/ARCHITECTURE.md`, `tether/docs/DOGFOODING.md`,
  `tether/docs/SECURITY.md`, and documentation tests in
  `tether/tests/test_docs.py`.
- `QED/README.md`, `QED/IMPLEMENTATION_SUMMARY.md`,
  `QED/IMPLEMENTATION_PLAN.md`, and QED's executable tests.
- Current authoritative reports generated from live Git HEADs and session
  evidence; conflicting historical sections must be visibly separated and
  never cited by current reports.

### 1.5 QED grammar productions and statement shapes

Declared expression grammar (consume whole input or fail closed):

- `expression := term (('+' | '-') term)*` (left associative)
- `term := factor (('*' | '/') factor)*` (left associative)
- `factor := primary ('^' primary)*` (left associative as implemented unless
  tightened; adjacency/implicit multiplication normalized at token level)
- `primary := number | variable | '(' expression ')' | '-' primary`
- Statement forms: equality, disequality (`!=`, `≠`), strict and non-strict
  ordered relations (`<`, `<=`, `>`, `>=`), ODE head `d<var>/dt = <rhs>`,
  quantified/implication AST nodes where declared by the parser, and bare
  expressions rejected or handled fail-closed by the pipeline.
- Token/identifier classes: multi-character identifiers (`k_rate`),
  digit-suffixed identifiers (`A_1`, `Q10`), `Nat.succ`-style dotted names,
  numeric literals, declared LaTeX-like macros, unknown macros rejected.
- Shapes used by tactic selection and type inference: reflexive, polynomial,
  field/rational, ordered/positivity, closed numeric, derivative/ODE,
  hypothesis/goal-state shaped, matrix/entry and conservation shapes where
  currently declared.

### 1.6 Adapter states and failure classes

- Adapter states: `completed`, `failed`, `cancelled`, `unavailable`; model
  resolution is from configured command/env; adapters are `mock`,
  `command`, `opencode` with `verified` capability metadata (mock is
  never closure evidence; unverified adapters are not claimed).
- Failure classes: `model_pin_violation`, verification command failure,
  artifact failure, assertion/probe failure, review rejection or malformed
  verdict, sandbox violation, git-state/guard violation, budget exceeded,
  clean-room materialization failure, transient provider failure with bounded
  retry, oscillation detection, and recovery exhaustion.
- Tether detection boundary: write-sandbox and git-state checks detect
  working-tree/gitignored/untracked/staged/history mutations and evidence
  inconsistencies inside the declared threat model. OS-level containment of
  a malicious local process or agent is explicitly out of scope.

### 1.7 Fault-injection classes

Current fault matrix covers, at minimum: recycled/stale evidence numbers,
dirty-by-design tree, weakened bars, stale ledger, wrong required model,
gitignored write under `sandbox_mode: enforce`, empty patch with green
commands (`require_change`), malformed/missing review verdict, untracked
files, staged changes, pre-committed payloads, surviving descendant
processes, transient provider errors, sandbox escapes inside the declared
file-write boundary, and evidence tampering. Holdout fault/probe cases are
generated independently from the fixing mission's visible examples.

### 1.8 Evidence artifacts allowed to support current claims

Only artifacts generated from actual Git HEADs and real session runs under
the required model, with clean trees at the cited commits, may support
current claims:

- `tether/.tether/sessions/<current-session>/report.json`, `events.jsonl`,
  `mission.json`, `resolved-adapter.json`, `patch.diff`, `untracked*.txt`,
  `responses/`, `prompts/` for cited current sessions;
- `.tether/sessions/...` current session artifacts in `QED`;
- script-generated baseline/final objective evidence and machine-readable
  inventories committed with exact HEADs;
- QED Lean gates and axiom audit JSON produced from the cited tree;
- mutation reports produced over the declared core modules with full
  enumeration (or an explicit documented equivalent-mutant entry per
  survivor).

Historical reports, older six-repo ledgers, untracked local files, and
gitignored helper artifacts are not current evidence.

## 2. Explicit non-goals and residual risks

- No OS-level containment of a malicious agent or process; detection stops at
  the auditable Git/filesystem/session/manifest boundary.
- No arbitrary LaTeX and no arbitrary Lean theorem proving; only the declared
  grammar/macros and tactic shapes are claimed.
- Unverified adapters (including any unverified preset) are not
  claimed as supported closure adapters.
- Downstream domain correctness outside `tether/` and `QED/` (e.g.
  ProjectAurelius, VeriTrial, DRIFT, Emergentia or other siblings) is out of
  scope; any accidental dependency is quarantined.
- Provider/network availability and toolchain installation are environmental
  assumptions; transient errors are retried boundedly and fail closed.
- Documented equivalent mutants are individually justified technical
  equivalences, not tolerated survivors.

## 3. Lexicographic objective vector

Minimize, in this exact priority order:

1. `false_green_count` — green claims/gates contradicted by actual behavior
   (including a QED proof of a semantically different statement).
2. `semantic_mismatch_count` — intended input AST vs generated/verified Lean
   statement mismatches.
3. `unreproducible_gate_count` — current gates that fail or cannot run from
   fresh clones of only `tether/` and `QED/` with no sibling/session state.
4. `surviving_non_equivalent_mutants` — surviving mutants over full-enumeration
   core mutation without an individually documented technical equivalence.
5. `stale_or_contradictory_claims` — current docs/reports/evidence disagreeing
   with live code, HEADs, models, verdicts, kill rates, or tree status.
6. `sibling_repo_dependencies` — references from core modules/tests/missions
   to sibling repositories (excluding explicitly quarantined non-core
   portfolio artifacts).
7. `human_rescue_events` — operator interventions to repair a gate outside a
   mission, including bootstrap repairs and salvage missions (see 4.4).
8. `utility_deficit` — genuine mission failure rate plus QED holdout proof
   failure rate broken down by declared statement shape (see 4.1).
9. `median_sends_to_success` — median agent+review sends among successful
   current closure missions, excluding salvage sessions. Median sends is
   reported, never optimized.
10. `core_lines_of_code` — total lines of declared Tether + QED core modules
    listed in sections 1.1 and 1.2. Core LOC must end at or below 14,886 with
    no exceptions and no utility justifications; full LOC accounting is
    defined in 4.7.

### 3.1 Hard constraints and Ledger v2 priority

`false_green`, `semantic_mismatch`, `unreproducible_gate`, `stale_claims`,
`sibling_dependencies`, and `human_rescues` are hard constraints at zero.
The utility floor is a gate that MUST pass before exhaustive survivor closure
begins. Then minimize surviving mutants, then total cost, then LOC.

This priority section strengthens the lexicographic vector above and does not
relax any existing bar, operator, statement shape, or stopping condition.

## 4. Measurement rules

### 4.1 Utility deficit and utility floor

`utility_deficit` is the genuine mission failure rate plus the QED holdout
proof failure rate, broken down by declared statement shape. `utility_deficit`
is a required objective component, not optional, and the utility floor per
declared statement shape/class must be met. The utility
floor can never be satisfied by rejecting everything or by shrinking scope:
every declared core statement shape must have at least one verified holdout
proof, and genuine mission success must be measured rather than hidden by
scope reduction.

### 4.2 Mutation operator set v2

Mutation operator set v2 keeps `negate_compare`, `flip_bool`, `arithmetic`,
and `break_return`, and adds `constant_perturbation`, `boundary_shift`,
`swap_operands`, `statement_deletion`, `string_literal`, `slice_index`, and
`exception_handler`. Mutation is full enumeration over every declared core
module with `timeout` as its own result class (not counted as killed unless
the mutant is proven non-terminating), caching keyed by file hash + operator
+ site + suite hash, isolated parallel workers, and a per-entry
equivalent-mutant registry with file, site, operator, and technical
equivalence argument for each entry (no blanket suppression). Sampled
mutation is not exhaustive.

### 4.3 Lean-oracle semantic rule

Semantic verification requires binding the input AST hash to a
Lean-elaborated statement oracle (Lean `#check` / environment pretty-print
hash), the inferred type, binders, positivity assumptions, proof source
hash, and axiom report. Reparsing generated text with QED's own parser is NOT
a sufficient Lean-elaborated oracle. Unmeasured is `null`, never zero.

### 4.4 Salvage/rescue counting

A mission whose goal copies pre-built files from outside the target repo
(e.g. `/private/var` or isolated temp paths) is salvage. Increment
`human_rescue_events`, mark the session salvage, exclude it from
`median_sends_to_success` and closure evidence, and redo the work as a
genuine mission before claiming closure. A bootstrap repair outside a
mission also increments `human_rescue_events`. Documented isolated pre-built
work counts as salvage.

`human_rescue_events` is pass-scoped: it counts only rescue/salvage events in
the current pass. Historical rescue events from earlier passes (including
prior salvage sessions and the documented wrapper bootstrap repair) are
disclosed separately as historical and are not silently zeroed or hidden.
Salvage/bootstrap work still cannot be closure evidence and must be redone as
a genuine mission.

### 4.5 Wrapper fail-closed rules

Retries count as sends. Review retry is permitted only when no verdict line
was emitted and never to change a verdict. Empty agent output, wrapper
timeout, and wrapper exception fail closed; retry-until-verdict is
disallowed. Every mission uses narrow explicit `allowed_paths` (never
`["**"]`), `forbidden_paths` `[".git/**", ".tether/**"]`, `sandbox_mode:
enforce`, `git_state_guard: true`, `clean_room: true`, `require_change: true`
unless an explicit no-change audit, review enabled and required, and
`retry_on_rejection: false`.

### 4.6 Measurement artifacts and fail-closed reporting

- Baseline is measured from fresh clones of only `tether/` and `QED/` in an
  isolated temporary directory without sibling repos or prior `.tether`
  state. No product fixes occur during baseline except a documented bootstrap
  failure preventing measurement.
- Current evidence requires exact required model
  `opencode-go/deepseek-v4.1-flash`, TTY-wrapper invocation, review verdict,
  matching cited HEADs, and clean trees at committed evidence.
- Mutation enumeration runs over every declared core module; kill rate is
  reported by module and operator; target narrowing or sampled subsets are
  not accepted as full closure.
- Report generators fail closed when cited session, HEAD, model, review
  verdict, kill rate, or artifact disagrees with underlying evidence.
- The report generator must compute the objective vector from live Git HEADs,
  session artifacts, mutation registry, and utility corpus; it must not accept
  an objective vector supplied by a manifest as truth. Manifest claims must be
  checked against computed evidence and disagreement fails closed. This
  requirement does not relax any existing rule.

### 4.7 Ledger v2 LOC accounting, cost, and mutation-kill rules

- LOC accounting includes core modules, tests, equivalence registries, and
  mission files. Exact line counts are taken from the cited Git objects:
  core modules are Tether `src/tether/**/*.py` plus the declared QED core
  modules in 1.2 present at the cited commit; tests are Tether
  `tests/**/*.py` plus QED `test_*.py`, `run_tests.py`, and `conftest.py`
  present at the cited commit; equivalence registries are
  `*equivalents.json` files present; mission files are `missions/*.yaml`
  files present. Core LOC must end at or below 14,886 with no exceptions and
  no utility justifications.
- Cost is total sends + wall time + rescues per objective improvement.
  Median sends is reported, never optimized.
- Mutants are killed by behavioral tests only. Docstring-presence tests count
  only where the docstring is itself the contract. A mutation kill that relies
  on anything other than behavioral tests does not count, except that when
  the docstring itself is the contract the docstring-presence test is the
  behavioral test of that contract.

## 5. Stopping rule

Stop with a successful bounded closure claim only when all of:

1. objective components 1 through 7 equal zero;
2. `utility_deficit` is a required objective component, not optional, and the
   utility floor per declared statement shape/class in 4.1 is met;
3. exhaustive operator-v2 core mutation is closed except individually
   documented equivalent mutants with technical equivalence arguments; and
4. two consecutive adversarial saturation passes with different seeds and
   different fault/statement generators find no new defect class and no
   objective improvement.

If any condition is unmet, the pass is not closed: preserve evidence, keep
trees clean or isolate uncommitted work, and report the residual failure
honestly with the objective vector, failing gates, session IDs, kill rates,
Git HEADs, and exact residual gaps.

## Ledger v3 addendum (Phase 1-4 measurement validity, semantics, subtraction, kernel binding)

**Status:** appended by genuine mission `two-repo-09b-ledger-v3-addendum`
(session `LEDGER_SESSION_PLACEHOLDER`, review approve). This addendum amends the
single authoritative ledger above. It only strengthens measurement, narrows
where accounting must be complete, and adds accounting; no objective component,
operator, statement shape, verification command, gate, utility floor, or
stopping condition is lowered, removed, or waived. All earlier bounding,
historical-quarantine, salvage, model-pin (`opencode-go/deepseek-v4.1-flash`
via `scripts/opencode_tty.py`), sandbox, clean-room, review, and per-mission
6-send cap rules remain in force.

### A. Phase 0 sealed-corpus commitments

- The operator script generated a CSPRNG raw seed with `secrets.token_hex(32)`
  and wrote it mode 0600 in the operator-only directory outside both repos
  (`/Users/tom/Documents/apps/.tether-operator/phase0-seed.txt`). The seed and
  generated corpora were never read, printed, searched, or passed to any
  mission agent. The operator directory is forbidden in every mission and
  never appears in `allowed_paths`.
- Committed SHA-256 seed commitment (identical for both sealed corpora, each
  with its own generator): `034edfcf9fe54594d234f80abac397a1bee3eaf6bb62bb50aca0393968f761bd`.
- Landed by genuine missions: `two-repo-09a-phase0-seed-commitment` (tether,
  session `b14558a115c0`, review approve, commit `004236c`) and
  `qed-23a-phase0-seed-commitment` (QED, session `6e49a3be4e6b`, review
  approve, commit `a6130ee`).
- Baseline sealed-corpus counts at generation: QED `qed_semantic_utility_v1`
  utility 9 shapes x 3 cases = 27 utility cases plus 16 semantic/adversarial
  cases (binder_order 2, digit_suffixed_identifier 3, implicit_multiplication 3,
  nat_truncation 3, symbolic_denominator 2, unknown_macro_fail_closed 3);
  Tether `tether_fault_matrix_v1` 15 fault classes x 2 cases = 30 cases.
  These counts are below the Phase 2 utility floors and must be raised by
  genuine generator missions before evaluation; the seed commitment stays the
  same and the same CSPRNG seed regenerates the extended corpus.

### B. Phase 1 canonical suite map and complexity accounting

**Canonical suite rule (frozen at baseline HEADs tether `004236c` and QED
`a6130ee`):** for each declared core module, the canonical mutation suite is
every test file that executes at least one covered line of that module in a
fresh-clone branch-coverage run where each candidate test file is run alone,
derived from coverage data and frozen below. Tether candidate files are
`tests/test_*.py`; QED candidate files are root `test_*.py`. The historical
`tests/test_oscillation_fixture.py` is excluded from ordinary runs by
`tests/conftest.py` and contains mutually exclusive assertions, so it is not a
passable suite and is excluded from every canonical suite; a module with no
covering passable test file (unmeasured) has an empty canonical suite and must
be reported unmeasured/null, never zero, never killed by a failing baseline.
Suite file order is a runner optimization only: suites may be executed in ascending baseline test-runtime order (fastest first) with `-x` fail-fast, and this never removes a suite from the frozen set or changes the mutant result. The frozen set of suite files for each module is exactly the table above; `-x` fail-fast is a runner optimization only and does not change the suite set.
Per-module line coverage is the full ordinary-suite branch coverage percentage
at the same baselines and is reported alongside every kill rate. Any change to
this frozen map requires a Ledger amendment that only adds modules or
strengthens coverage; it may not narrow a suite to improve a kill rate.

| Core module | Repo | Line coverage | Canonical suite files | Canonical suite (frozen) |
|---|---|---:|---:|---|
| `src/tether/__init__.py` | tether | 100.0% | 38 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_enumerate_mutations.py, tests/test_git_state_guard.py, tests/test_manifest_closure.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_mutation_killrate.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_transient_corpus.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_untracked_helper.py, tests/test_workspace.py |
| `src/tether/__main__.py` | tether | 0.0% | 0 | (empty: no passable covering test file; unmeasured) |
| `src/tether/_oscillation_fixture.py` | tether | 0.0% | 0 | (empty: no passable covering test file; unmeasured) |
| `src/tether/adapters/__init__.py` | tether | 87.9% | 32 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/adapters/base.py` | tether | 100.0% | 32 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/adapters/command.py` | tether | 70.9% | 32 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/adapters/experimental.py` | tether | 86.2% | 32 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/adapters/mock.py` | tether | 93.5% | 32 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/audit.py` | tether | 95.0% | 31 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_transient_corpus.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/autoprobes.py` | tether | 93.7% | 31 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/certify.py` | tether | 94.6% | 12 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_budgets.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py |
| `src/tether/cleanroom.py` | tether | 86.1% | 30 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/cli.py` | tether | 92.0% | 12 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_budgets.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py |
| `src/tether/config.py` | tether | 95.7% | 12 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_budgets.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py |
| `src/tether/conformance.py` | tether | 79.8% | 12 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_budgets.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py |
| `src/tether/context_files.py` | tether | 90.6% | 30 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/describe.py` | tether | 100.0% | 12 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_budgets.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py |
| `src/tether/git_safety.py` | tether | 86.5% | 30 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/manifest.py` | tether | 95.7% | 31 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_manifest_closure.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/mission.py` | tether | 91.5% | 23 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_review_gate.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py |
| `src/tether/models.py` | tether | 97.5% | 36 | tests/test_adapter_harness.py, tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_enumerate_mutations.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_mutation_killrate.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_reader_straggler.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_transient_corpus.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/orchestrator.py` | tether | 98.4% | 30 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/reliability.py` | tether | 100.0% | 31 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_transient_corpus.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/review_policy.py` | tether | 95.4% | 30 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `src/tether/untracked_helper.py` | tether | 100.0% | 1 | tests/test_untracked_helper.py |
| `src/tether/verification.py` | tether | 94.8% | 33 | tests/test_adapters_cli.py, tests/test_adapters_describe.py, tests/test_antigaming_fault_injection.py, tests/test_autoprobes.py, tests/test_autoprobes_mission.py, tests/test_budgets.py, tests/test_cleanroom.py, tests/test_cli_session_lookup.py, tests/test_conformance.py, tests/test_core.py, tests/test_docs.py, tests/test_enumerate_mutations.py, tests/test_git_state_guard.py, tests/test_model_pin.py, tests/test_multirepo_capture.py, tests/test_mutation.py, tests/test_mutation_killrate.py, tests/test_ops_pipeline.py, tests/test_orchestrator_mutation_pins.py, tests/test_orchestrator_survivor_closure.py, tests/test_orchestrator_survivor_closure_batch2.py, tests/test_orchestrator_survivor_closure_batch3.py, tests/test_recovery_integrity.py, tests/test_recovery_strategy.py, tests/test_redaction_lists.py, tests/test_review_gate.py, tests/test_review_policy.py, tests/test_safety.py, tests/test_scrub.py, tests/test_transient.py, tests/test_two_repo_holdout_faults.py, tests/test_two_repo_review_context.py, tests/test_workspace.py |
| `agentic_pipeline.py` | QED | 81.8% | 8 | test_adversarial_binder_order.py, test_adversarial_digit_suffixed_identifier.py, test_adversarial_implicit_multiplication.py, test_adversarial_nat_truncation.py, test_adversarial_symbolic_denominator.py, test_adversarial_unknown_macro_fail_closed.py, test_pipeline.py, test_semantic_binding.py |
| `artifact_guard.py` | QED | 89.3% | 15 | test_adversarial_binder_order.py, test_adversarial_digit_suffixed_identifier.py, test_adversarial_implicit_multiplication.py, test_adversarial_nat_truncation.py, test_adversarial_symbolic_denominator.py, test_adversarial_unknown_macro_fail_closed.py, test_axiom_audit.py, test_claim_binding_termination.py, test_holdout_generator.py, test_parser_mutation.py, test_parser_termination.py, test_pipeline.py, test_semantic_binding.py, test_semantic_closure.py, test_tether_invariants.py |
| `axiom_audit.py` | QED | 98.5% | 2 | test_axiom_audit.py, test_tether_invariants.py |
| `claim_binding.py` | QED | 98.1% | 2 | test_axiom_audit.py, test_tether_invariants.py |
| `parser.py` | QED | 98.4% | 15 | test_adversarial_binder_order.py, test_adversarial_digit_suffixed_identifier.py, test_adversarial_implicit_multiplication.py, test_adversarial_nat_truncation.py, test_adversarial_symbolic_denominator.py, test_adversarial_unknown_macro_fail_closed.py, test_axiom_audit.py, test_claim_binding_termination.py, test_holdout_generator.py, test_parser_mutation.py, test_parser_termination.py, test_pipeline.py, test_semantic_binding.py, test_semantic_closure.py, test_tether_invariants.py |

**Extended total-complexity accounting v3:** total complexity counts exact
lines from the cited Git objects across all of the following, with no
boundary exemption:
- core: Tether `src/tether/**/*.py` plus the five declared QED core modules
  (`parser.py`, `agentic_pipeline.py`, `axiom_audit.py`, `claim_binding.py`,
  `artifact_guard.py`);
- scripts: Tether `scripts/**/*.py` plus QED `scripts/**/*.py`;
- tools: Tether `tools/**/*.py` plus QED `tools/**/*.py`;
- tests: Tether `tests/**/*.py` plus QED `test_*.py`, `run_tests.py`,
  `run_killrate.py`, `conftest.py`;
- equivalence registries: `*equivalents.json` at either repo root;
- mission files: `missions/*.yaml` in either repo.

Baseline counts at the Phase 1 commits (before this addendum commit): core 32
files / 15,613 lines (Tether 10,695 + QED 4,918); scripts 7 files / 5,337
lines; tools 18 files / 5,009 lines; tests 69 files / 43,669 lines; equivalence
registries 4 files / 440 lines; mission files 266 files / 26,571 lines; total
96,639 lines. Report generators must compute these counts and the objective
vector from live Git HEADs, session artifacts, equivalence registries, and the
utility corpus, and fail closed on any disagreement with a manifest claim.
Moving code across a boundary never lowers the total, and the core ceiling is
still 14,886 lines with no exception.

B.1 Mutation re-measurement under the canonical suites is required for all 32
declared core modules under operator set v2 with timeout as its own class (not
a kill), per-mutant cache keyed by file hash + operator + site + suite hash,
and per-module line coverage reported alongside the kill rate. Historical
narrow-suite measurements are superseded and cannot support closure claims.

### C. Phase 2 declared statement shapes, macros, and utility floors

**Declared AST shape classifier at baseline** (`parser.statement_kind`):
`identity`, `equality`, `inequality`, `other`. **Structural classifiers at
baseline:** `is_numeric_equality` (closed numeric), `has_polynomial_structure`
(polynomial), `has_rational_structure` (field/rational), `is_ode` /
`is_derivative` (derivative/ODE), `is_positivity` / `is_nonneg_product`
(ordered/positivity), `is_linear_conservation` /
`is_discrete_step_conservation` (conservation), `is_matrix_entry_equality`
(matrix/entry), `has_flow_gradient_structure` (flow/gradient), and the
statement-binding hypothesis/goal-state and reflexive shapes.

**Frozen declared utility shapes (9):** `reflexive`, `polynomial`,
`field_rational`, `ordered_positivity`, `closed_numeric`, `derivative_ode`,
`hypothesis_goal_state`, `matrix_entry`, `conservation`.

**Frozen declared LaTeX macro vocabulary** (`parser.SUPPORTED_MACROS`, 20
entries at baseline): `\frac`, `\dfrac`, `\tfrac`, `\left`, `\right`,
`\cdot`, `\times`, `\div`, `\lt`, `\gt`, `\leq`, `\geq`, `\le`, `\ge`,
`\neq`, `\ne`, `\,`, `\;`, `\!`, `\ `.

**Non-negotiable utility floors (not lowered):**
- QED sealed corpus: at least 30 statements per declared shape (so at least
  270 utility statements), proof success at least 90% per shape, 100% rejection
  of the malformed and unknown-macro corpus, and `semantic_mismatch_count`
  exactly 0 under the Lean-elaborated oracle (input AST hash bound to Lean
  `#check`/environment pretty-print hash, inferred type, binders, positivity
  assumptions, proof source hash, axiom report; QED's own parser reparse is not
  sufficient).
- Tether sealed corpus: at least 40 genuine missions across at least 6
  task/fault classes, mission success at least 75%, median sends to success at
  most 3, 100% detection of the hard fault classes (false-green attempts,
  sandbox and git-state violations, verdict spoofing), and 100% rollback
  success.
- Protocol: extend any missing generator by genuine mission before evaluation;
  measure the public corpus first and fix by genuine mission; then run the
  sealed evaluation exactly once per rotation. Evaluation reads the seed file
  directly by script and releases only aggregate per-shape/per-class results;
  the seed is never read by the operator, never passed to a mission, never
  searched. On a failed evaluation where individual cases are released, that
  corpus is burned as public regression material and a fresh CSPRNG seed and
  corpus are generated and committed before further fixes; maximum 3 sealed
  rotations per pass, after which that line stops with a failure report.

### D. Phase 3 subtraction inventory defaults and Tier 0

Inventory every Tether module/feature and every QED root file in the objective:
core LOC, mutants removed, utility contribution (measured in Phase 2 or
"unmeasured"), and risk tier. Tier 0 is: mission/models/config, orchestrator
decision logic, verification, `git_safety`, `cleanroom`, `audit`,
`review_policy`, `adapters/command`, QED `parser`/`claim_binding`/
`axiom_audit`/`artifact_guard`, and the pipeline's statement-binding path.

Defaults applied without asking: unmeasured utility means quarantine; if
quarantine breaks a gate, delete the feature with its tests and docs in the same
mission; if deletion still breaks a Tier 0 gate, keep it as Tier 2 with
explicit non-closure status. Target core LOC at or below 14,886 by deletion,
not compression, starting with `cli.py` and QED `agentic_pipeline.py`; if
still above, keep deleting lowest utility-per-LOC non-Tier-0 code; if Tier 0
alone exceeds the ceiling, split Tier 0 modules and report the ceiling as a
residual gap rather than compressing code. Splitting `agentic_pipeline.py`
into pure tactic selection over AST, isolated Lean invocation, and isolated
audit is preferred over defending the monolith.

### E. Phase 4 pure-kernel extraction and QED binding

Extract Tether's pure decision functions (budget accounting, retry/recovery
bounds, oscillation detection, objective-vector computation, kill-rate and
teeth summarization, verdict parsing) into importable pure modules with
property-based differential tests. Only then extend QED
`TetherInvariants.lean` to prove properties of those exact functions, bound by
statement hash and axiom audit, with the Python side differentially tested
against the Lean specification. A Lean theorem not bound to shipped code is
illustrative only, not evidence, and must be labeled as such.

Phase 3 subtraction note (mission two-repo-11b, session 46d18d211764): the Tier-2 unmeasured-utility features conformance.py and certify.py were deleted with tests and current docs by genuine mission, moving capability_flags verbatim into tether.adapters (capability_flags was later deleted as unused dead code by genuine mission two-repo-105); core LOC is 14,770 (<= 14,886). The baseline canonical-suite map rows for those two deleted modules remain historical baseline records only; current declared core inventory excludes deleted modules, and evidence/canonical_suites.json plus evidence/module_coverage.json no longer list them.

Baseline-gate note (mission two-repo-14d): the deleted test_conformance.py was removed from the canonical suite sets in evidence/canonical_suites.json after Phase 3 feature deletion, and tools/enumerate_mutations.py now fails closed (writing no report) when the clean-clone HEAD baseline suite fails or reports no passing tests.

Canonical-map cleanup note (mission two-repo-17c): the canonical suite map was amended by adding `src/tether/kernel.py` (`test_kernel_properties.py`) and `src/tether/__main__.py` (`test_main_entry.py`), and the contradictory unmeasured fixture `src/tether/_oscillation_fixture.py` was deleted together with `tests/test_oscillation_fixture.py`. Baseline table rows for deleted modules remain historical baseline records only; existing frozen rows and floors are unchanged.

## Ledger v4 amendment - Phase 0 amended objective (tiered mutation bars, complexity caps, evidence and mission compression)

**Status:** appended by genuine mission `two-repo-40-phase0-amended-objective` (session `c6c6eb57ab06`, review approve). This amendment is the Phase 0 authoritative objective for the current pass. It strengthens all complexity, evidence, mission, and Lean-binding rules. It does not lower or waive any hard constraint (`false_green_count`, `semantic_mismatch_count`, `unreproducible_gate_count`, `stale_or_contradictory_claims`, `sibling_repo_dependencies`, `human_rescue_events` remain zero), the sealed utility floors and utility bar in section C, the operator-v2 full-enumeration rule in 4.2, the Lean-elaborated semantic oracle rule in 4.3, salvage counting in 4.4, wrapper fail-closed rules in 4.5, fail-closed reporting in 4.6, or model-pin/sandbox/clean-room/review requirements in 1.3 and 4.5.

### A. Objective priority order (authoritative for this pass)

Minimize in this lexicographic order:

1. `false_green_count` and `semantic_mismatch_count`.
2. `unreproducible_gate_count`.
3. sealed utility floors (section C), with `utility_deficit` reported as a required component.
4. total tracked complexity.
5. risk-weighted Tier-0 surviving mutants.
6. median sends and cost.

All existing objective components remain reported with their original definitions; the order above is the amended optimization priority and does not remove any component.

### B. Tiered mutation bars

Full operator-v2 enumeration over every declared core module remains required; sampled mutation is still not accepted. Mutants are killed by behavioral tests only. String-literal and docstring mutants are advisory unless the text is itself the contract. Timeouts remain their own class and are never counted as killed. A surviving mutant may be reclassified as equivalent only with an individual technical equivalence argument naming file, site, operator, and why behavior is unchanged; no blanket suppression or category suppression is permitted.

Closure bars by tier:

- **Tier 0** (`verification`, `git_safety`, `cleanroom`, `audit`, `review_policy`, `mission`/`models`, `adapters/command`, QED `parser`, `claim_binding`, `axiom_audit`, `artifact_guard`, and the statement-binding path): kill rate >= 0.95, zero non-equivalent survivors in enumerated critical functions, and zero timeouts.
- **Tier 1** (orchestrator decision logic, `config`, `reliability`, `context_files`, QED type inference, and tactic policy): kill rate >= 0.90.
- **Tier 2** (CLI presentation, `describe`, adapter registry, `mock`, experimental preset, and sessions analytics): kill rate >= 0.80.

This tiered bar is the mutation-closure criterion for the amended pass and replaces only the exhaustive-100%-kill reading of stopping-rule item 3; full enumeration, per-entry equivalence discipline, the zero-timeout requirement, and every other stopping-rule item remain in force.

### C. Complexity caps (by deletion, not compression)

- Tether + QED declared core modules: `core_lines_of_code` <= 13,700, achieved by deletion (this supersedes the 14,886 ceiling with a stricter cap; moving code between files or compressing formatting does not count as reduction).
- Test LOC must not net-increase across this pass relative to the baseline at the start of the pass; new behavioral tests must be offset by consolidation or deletion of superseded tests.
- Tracked evidence files in tether and QED combined must be fewer than 500: summaries plus hashes only; regenerable caches and shards must be gitignored and regenerable.
- Tracked mission files in tether and QED combined must be reduced by at least half relative to baseline by deleting superseded redo missions, keeping the final mission per line plus an index.

### D. Lean binding

A Lean theorem not bound to shipped code by statement hash, source hash, and axiom audit is illustrative only, must be labeled as such, and is not closure evidence. `TetherInvariants.lean` may be extended only for shipped functions actually called by shipped code, with Python property tests differentially checking the Lean definitions.

### Phase 1 subtraction note 2 (Batch B/C/D)

Genuine mission `two-repo-68-phase1-tether-subtraction` (session
`565882947164`, review approve) deleted the non-gate CLI presentation/analytics
commands (`doctor`, adapters list/describe, sessions list/show/stats/clean/scrub,
diff, logs), `describe.py`, `context_files.py`, the unused audit scrub helpers,
and the QED dead `_execute_with_initial_code` path with its tests. Genuine QED
mission `qed-40-phase1-trim-dead-initial-code-path` (session `ef155bb4265e`,
review approve) removed `_execute_with_initial_code` and its four tests. These
are deletions only; no declared QED shape, utility floor, mutation operator,
sandbox/review rule, or model pin was lowered.

## Ledger v5 amendment - Phase 0 pre-authorized measurement changes

**Status:** appended by genuine mission `two-repo-95d-phase0-ledger-v5-redo4` using
model `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py` with
review approval. This amendment implements exactly the operator pre-authorized
measurement changes below, verbatim in effect. It may not broaden, narrow, or
add to them. Old-ledger status remains NOT CLOSED permanently; closure is
claimed only under these amended rules. Every existing hard zero, utility
floor, operator-v2 full-enumeration rule, Lean-elaborated oracle rule,
salvage rule, wrapper fail-closed rule, model pin, sandbox, clean-room,
review, and six-send rule remains in force.

### (a) String-literal mutant classification by site

String-literal mutants are classified by site: contract strings (verdict
tokens, paths, flags, Lean keywords, macro names, error codes) are Tier 0;
docstrings and non-contract strings are advisory. Raw and contract kill rates
are always reported side by side.

### (b) Mutation execution order

Mutation execution order is by site coverage and baseline runtime, fastest
likely killers first. A mutant is survived or timed out only after the full
frozen canonical suite has run. Ordering changes cost, never outcomes.

### (c) Tracked evidence complexity

Tracked evidence enters total complexity by files, bytes, and records.
Minification is not reduction.

### (d) Trusted computing base Tier 0 scope

The trusted computing base (`scripts/opencode_tty.py`, the clean-room gate
`tools/two_repo_cleanroom_gate.py`, the mutation enumerator
`tools/enumerate_mutations.py`, the evidence and report generators
`scripts/generate_objective_evidence.py`, `scripts/two_repo_report.py`, and
`scripts/complexity_accounting.py`, and the holdout evaluators
`tools/evaluate_holdout.py` and `../QED/evaluate_holdout.py`) enters Tier 0
scope for mutation and fault injection, including tampered HEAD, model,
verdict, session, and kill-rate inputs that must fail closed.

### (e) Tier 0 critical functions enumerated by name per module

Each Tier 0 module below has its critical functions enumerated by name. A
non-equivalent surviving mutant in any named function is a Tier 0 survivor
unless individually proven technically equivalent with file, site, operator,
and argument.

| Tier | Module | Critical functions by name |
|---|---|---|
| Tether | `src/tether/models.py` | `MissionContract._name_not_empty`, `MissionContract._goal_not_empty` |
| Tether | `src/tether/mission.py` | `_parse`, `load_mission`, `_format_validation_error`, `validate_mission_file` |
| Tether | `src/tether/verification.py` | `run_verification`, `_run_one`, `_project_files`, `check_artifacts`, `summarize_artifacts`, `check_assertions`, `summarize_assertions`, `run_probes`, `_run_probe`, `summarize_probes`, `clip_output`, `summarize`, `classify_failure`, `_child_slots`, `_site_id`, `_node_at`, `_is_numeric_constant`, `_collect_sites`, `generate_mutants`, `mutation_cache_key`, `load_equivalent_registry`, `_normalize_posix_path`, `load_coverage_map`, `select_targeted_suites`, `_execute_mutant`, `run_mutation_testing`, `summarize_mutation` |
| Tether | `src/tether/git_safety.py` | `sandbox_write_violation`, `describe_sandbox_violation`, `_git`, `is_git_repo`, `head_sha`, `is_dirty`, `create_checkpoint`, `list_checkpoint_refs`, `resolve_checkpoint_ref`, `_untracked_files`, `_session_changed_files`, `_remove_session_untracked`, `rollback`, `_reported_session_id`, `plan_rollback`, `_plan_backup_restore`, `find_backup_archive`, `restore_from_backup`, `changed_files_since`, `backup_checksum_path`, `_sha256_of_file`, `verify_backup_checksum`, `_write_text_atomically`, `make_file_backup`, `resolve_workspace_repos`, `workspace_create_checkpoint`, `workspace_is_dirty`, `workspace_rollback` |
| Tether | `src/tether/cleanroom.py` | `_git`, `_run_in`, `_extract_archive`, `_apply_patch`, `_gitignored_paths`, `_is_relative`, `_contained`, `_carry_git_metadata`, `_reset_git_index`, `materialize_clean_room` |
| Tether | `src/tether/audit.py` | `new_session_id`, `canonical_json`, `event_hash`, `_is_secret_key`, `redact_secrets`, `utcnow`, `redact_body`, `AuditTrail.__init__`, `AuditTrail.log_event`, `AuditTrail.save_prompt`, `AuditTrail.save_response`, `AuditTrail.save_verification`, `AuditTrail.save_json`, `AuditTrail.write_report`, `find_session_dir`, `verify_event_chain` |
| Tether | `src/tether/review_policy.py` | `_resolved_adapter_model`, `_adapter_log_fields`, `_review_evidence` |
| Tether | `src/tether/adapters/command.py` | `_spawn_kwargs`, `CommandAdapter.__init__`, `CommandAdapter.command`, `CommandAdapter.is_available`, `CommandAdapter.start_session`, `CommandAdapter._render`, `CommandAdapter._reap_group`, `CommandAdapter._terminate_tree`, `CommandAdapter._windows_terminate_tree`, `CommandAdapter._await_exit`, `CommandAdapter._apply_usage_patterns`, `CommandAdapter.send`, `CommandAdapter._reap_all`, `CommandAdapter.cancel`, `shutil_which` |
| Tether | `src/tether/orchestrator.py` | `_run_credibility_probe`, `_SandboxViolationError.__init__`, `_GitStateViolationError.__init__`, `_BudgetExceededError.__init__`, `writer_lock_path`, `_read_lock_payload`, `_pid_alive`, `_lock_age_seconds`, `fresh_lock_holder`, `acquire_writer_lock`, `_git_patch_bytes`, `_git_untracked_files`, `_hook_file_digests`, `_core_hooks_path`, `_file_sha256`, `_submodule_shas`, `_snapshot_hook_integrity`, `_release_writer_lock`, `find_incomplete_sessions`, `Orchestrator.__init__`, `Orchestrator.mission_summary`, `Orchestrator._effective_max_attempts`, `Orchestrator._effective_recovery_strategy`, `Orchestrator._effective_verification_commands`, `Orchestrator._effective_verification_timeout`, `Orchestrator._effective_verification_artifacts`, `Orchestrator._effective_verification_assertions`, `Orchestrator._effective_verification_probes`, `Orchestrator._effective_verification_mutation`, `Orchestrator._effective_verification_clean_room`, `Orchestrator._effective_verification_clean_room_copy`, `Orchestrator._sandbox_violations`, `Orchestrator._persist_change_artifact`, `Orchestrator._git_state_violations`, `Orchestrator._hook_integrity_violations`, `Orchestrator._snapshot_sibling_baseline`, `Orchestrator._sibling_state_violations`, `Orchestrator._gate_and_capture`, `Orchestrator._save_attempt_patch`, `Orchestrator._forensic_context`, `Orchestrator._drop_workspace_prefix_duplicates`, `Orchestrator._mutation_targets`, `Orchestrator._run_mutation_check`, `Orchestrator._consult_reviewer`, `Orchestrator._review_evidence`, `Orchestrator._run_review_gate`, `Orchestrator._auto_rollback`, `Orchestrator.run`, `Orchestrator._run_locked` |
| Tether | `src/tether/kernel.py` | `verdict_lines`, `_exact_marker_line`, `parse_review_verdict`, `failure_signature`, `OscillationDetector.__init__`, `OscillationDetector.record`, `budget_breach`, `budget_message`, `retry_allowed`, `oscillation_count`, `wall_budget_breached`, `send_budget_breached`, `usage_budget_breached`, `oscillation_repeated`, `kill_rate_denominator`, `kill_rate` |
| QED | `parser.py` | `Num.__init__`, `Num.__repr__`, `Var.__init__`, `Var.__repr__`, `QualifiedApp.__init__`, `QualifiedApp.__repr__`, `Neg.__init__`, `Neg.__repr__`, `BinOp.__init__`, `BinOp.__repr__`, `Eq.__init__`, `Eq.__repr__`, `Ne.__init__`, `Ne.__repr__`, `Lt.__init__`, `Lt.__repr__`, `Le.__init__`, `Le.__repr__`, `Gt.__init__`, `Gt.__repr__`, `Ge.__init__`, `Ge.__repr__`, `ODE.__init__`, `ODE.__repr__`, `Forall.__init__`, `Forall.__repr__`, `Exists.__init__`, `Exists.__repr__`, `Imp.__init__`, `Imp.__repr__`, `_expand_frac_braces`, `_expand_braced_scripts`, `_expand_latex_structures`, `expand_latex_macros`, `normalize_implicit_multiplication_expression`, `_tokenize_checked`, `tokenize`, `_is_identifier_token`, `normalize_implicit_multiplication`, `parse_expression`, `parse_term`, `parse_factor`, `parse_primary`, `_parse_side`, `parse_equation`, `parse_ode`, `ast_to_lean`, `_substitute_ode_state`, `_collect_division_numerator_vars`, `ode_to_lean_consequence`, `_unsupported_latex_macro`, `_unbalanced_delimiter_error`, `_strict_parse_expression_text`, `parse_statement_strict`, `is_ode`, `involves_derivative`, `extract_free_variables`, `contains_op`, `is_inequality`, `has_numeric_ops`, `has_polynomial_structure`, `has_numeric_literal`, `_is_derivative_head`, `_is_time_variable`, `_is_derivative_division`, `is_derivative`, `find_division_variables`, `_collect_vars`, `has_rational_structure`, `extract_positivity_hypotheses`, `has_flow_gradient_structure`, `is_positivity`, `is_nonneg_product`, `is_linear_conservation`, `is_matrix_entry_equality`, `is_discrete_step_conservation`, `parse`, `ast_to_latex`, `canonical_form`, `_is_identity`, `_is_numeric_only`, `is_numeric_equality`, `statement_kind` |
| QED | `claim_binding.py` | `strip_comments`, `_namespace_map`, `normalize_statement`, `statement_hash`, `discover_statements`, `statement_hashes`, `load_claims`, `claims_for_source` |
| QED | `axiom_audit.py` | `_default_lean_env`, `_default_lean_cmd`, `discover_declarations`, `_report_regex`, `_no_axioms_regex`, `parse_axiom_reports`, `check_reports`, `_toolchain_version`, `audit_file`, `_maybe_write`, `main` |
| QED | `artifact_guard.py` | `repository_root`, `artifact_paths`, `snapshot`, `restore`, `preserved_artifact` |
| QED (statement-binding path) | `agentic_pipeline.py` | `_normalize_statement_whitespace`, `_canonical_statement_for_node`, `_hypothesis_matches_goal`, `build_statement_binding`, `_extract_theorem_header`, `_scan_parenthesized_groups`, `_extract_emitted_binder_groups`, `_split_binder_group`, `_is_plain_type_binder`, `_extract_emitted_binder_propositions`, `_extract_emitted_hypotheses`, `_extract_emitted_positivity_binders`, `_strip_exact_type_ascriptions`, `_verify_ode_statement_binding`, `_verify_statement_binding`, `_canonicalize_type_text`, `_tokenize_lean_expression`, `_normalize_lean_expression`, `_strict_scan_binder_groups`, `_binder_group_parts`, `_expected_statement_parts`, `_split_top_level_arrows`, `_parse_oracle_statement_type`, `compare_oracle_statement`, `_output_line_for_match`, `_validate_clean_axiom_report`, `_collect_division_numerator_vars`, `_join_types`, `_split_relation`, `_ascribe_sides`, `_exact_term_value`, `_nat_term_value`, `_compare`, `_reading_is_faithful`, `to_lean_expression` |
| TCB | `scripts/opencode_tty.py` | `_diag`, `_process_table`, `_terminate_process_tree`, `_finish_killed_process`, `_run_once`, `is_review_prompt`, `has_verdict`, `_parse_timeout`, `main` |
| TCB | `tools/two_repo_cleanroom_gate.py` | `CommandFailure.__init__`, `_combined_output`, `_invoke_runner`, `run_command`, `git_head`, `clone_repository`, `verify_clone`, `assert_no_sibling_projects`, `assert_lean_toolchain_file`, `verify_lean_version`, `assert_lean_toolchain`, `qed_test_command`, `run_tether_checks`, `run_qed_checks`, `run_cleanroom_gate`, `build_parser`, `main` |
| TCB | `tools/enumerate_mutations.py` | `_run_git`, `resolve_head`, `_validate_target`, `_validate_suites`, `_validate_execution_order`, `_normalize_suite_path`, `_filter_execution_order`, `_load_target_source`, `_read_module_metadata`, `_clone_at_head`, `_kill_process_group`, `make_suite_factory`, `selected_suite_hash`, `mutation_cache_key`, `_read_cache_status`, `_write_text_atomic`, `_write_cache_status`, `_build_mutation_summary`, `_measure_target_cached`, `_verify_baseline_suite`, `measure_target`, `build_report`, `report_path`, `enumerate_mutations`, `_build_parser`, `main` |
| TCB | `scripts/generate_objective_evidence.py` | `run_command`, `_call_runner`, `_returncode`, `_text_attr`, `_resolve_head`, `build_gate_evidence`, `_command_tokens`, `_is_wrapper_token`, `_adapter_pin_ok`, `_yaml_pins_wrapper`, `_missions_pin_ok`, `_class_literal_assignments`, `_adapter_docstrings_match_registry`, `_ledger_section_lines`, `_ledger_bullet_lines`, `_backticked_python_modules`, `_normalize_tether_ledger_module`, `_live_tether_module_paths`, `_ledger_inventory_matches_tree`, `build_claims_audit`, `_load_current_missions`, `_load_json_object`, `_load_live_json_object`, `_require_nonnegative_int`, `load_equivalence_registries`, `_validate_report_module`, `_git_is_ancestor`, `_git_show_file_bytes`, `_declared_tether_modules`, `_declared_qed_modules`, `build_mutation_registry`, `_validate_live_utility_map`, `build_holdout_artifacts`, `build_live_evidence_artifacts`, `write_live_evidence_artifacts`, `_path_safe_session_id`, `_mission_name_has_salvage_token`, `_validate_success_session_contract`, `discover_sessions`, `_read_seed_artifact`, `_artifact_ref`, `_write_bytes`, `_json_bytes`, `generate_objective_evidence`, `build_parser`, `main` |
| TCB | `scripts/two_repo_report.py` | `_load_json_artifact`, `_git`, `_check_repo_state`, `_require_nonempty_str`, `_validate_objective_evidence_spec`, `_validate_manifest`, `_load_pinned_evidence_artifact`, `_require_evidence_schema`, `_parse_baseline_artifact`, `_parse_semantic_closure`, `_parse_gate_evidence`, `_parse_mutation_registry`, `_parse_claims_audit`, `_parse_rescue_ledger`, `_validate_utility_map`, `_parse_utility_corpus`, `_read_qed_core_module_paths`, `_collect_core_source_metrics`, `_count_false_green_sessions`, `_compute_median_sends_to_success`, `_objective_values_equal`, `_find_session_dir`, `_session_ctx`, `_validate_command_model`, `_mission_name_has_salvage_token`, `_validate_mission_goal_and_name`, `_validate_mission_allowed_paths`, `_require_positive_int`, `_parse_env_timeout`, `_validate_mission_contract`, `_validate_mission_adapter_commands`, `_validate_review`, `_validate_verification`, `_validate_mutation`, `_workspace_head_matches`, `_checkpoint_candidates`, `_is_evidence_artifact_path`, `_validate_checkpoint_head`, `_parse_expected_sha`, `_validate_session_hash_pins`, `_flatten_expected_hash_map`, `_top_level_hash_pins`, `_normalize_ref`, `_artifact_aliases`, `_validate_top_level_hash_pins`, `_validate_session`, `generate_report`, `_markdown_value`, `render_markdown`, `_write_outputs`, `main` |
| TCB | `scripts/complexity_accounting.py` | `_recursive_files`, `_glob_files`, `_named_files`, `_category_paths`, `_count_lines`, `compute_complexity_accounting` |
| TCB | `tools/evaluate_holdout.py` | `_rate`, `_validate_matrix`, `_validate_result`, `evaluate_matrix`, `_reject_duplicate_json_keys`, `_reject_json_constant`, `_load_corpus`, `_load_module_from_path`, `_load_runner`, `_write_json_atomic`, `_build_parser`, `main` |
| TCB | `../QED/evaluate_holdout.py` | `_validate_expected_mapping`, `_validate_corpus`, `_rejected`, `_evaluate_valid_corpus`, `evaluate_corpus`, `main` |
