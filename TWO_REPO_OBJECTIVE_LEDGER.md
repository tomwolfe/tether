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

Every Python module under `tether/src/tether/` is core:

- `__init__.py`, `__main__.py`, `_oscillation_fixture.py`
- `audit.py`, `autoprobes.py`, `certify.py`, `cleanroom.py`, `cli.py`,
  `config.py`, `conformance.py`, `context_files.py`, `describe.py`,
  `git_safety.py`, `manifest.py`, `mission.py`, `models.py`,
  `orchestrator.py`, `reliability.py`, `report_html.py`, `smoke.py`,
  `untracked_helper.py`, `verification.py`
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

### 1.2 QED core modules

- `parser.py` — declared grammar, tokenizer, macro expansion, AST, canonical
  form, statement-shape predicates.
- `agentic_pipeline.py` — type inference, Lean statement generation, tactic
  selection/composition, Lean compilation, sorry/axiom gates, trace/artifact
  writing.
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
  `command`, `opencode`, `pi` with `verified` capability metadata (mock is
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
- Unverified adapters (including `pi` and any unverified preset) are not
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
   mission, other than the documented bootstrap exception.
8. `median_sends_to_success` — median agent+review sends among successful
   current closure missions.
9. `core_lines_of_code` — total lines of declared Tether + QED core modules
   listed in sections 1.1 and 1.2.

## 4. Measurement rules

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

## 5. Stopping rule

Stop with a successful bounded closure claim only when all of:

1. objective components 1 through 7 equal zero;
2. exhaustive core mutation is closed except individually documented
   equivalent mutants with technical reasons; and
3. two consecutive adversarial saturation passes with different seeds and
   different fault/statement generators find no new defect class and no
   objective improvement.

If any condition is unmet, the pass is not closed: preserve evidence, keep
trees clean or isolate uncommitted work, and report the objective vector,
failing gates, session IDs, kill rates, Git HEADs, and exact residual gaps.
