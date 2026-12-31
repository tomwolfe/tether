# Bounded Two-Repository Phase 1 Keep/Delete Table and ODE Decision

**Status:** Phase 1 subtraction decisions, bounded to the universe declared in
`TWO_REPO_OBJECTIVE_LEDGER.md`. This is not a global-minimum claim.

## Live Phase 0 re-baseline (before product changes)

- Live HEADs: Tether `ec8a1675d5ce94bce77315b111957394d1e723ac`, QED
  `9fb8ff983eea583a3d9fcb519ca712b8031c3e18`; both trees clean.
- Declared core inventory: 23 live Tether modules under `src/tether/` plus the
  five declared QED core modules (`parser.py`, `agentic_pipeline.py`,
  `axiom_audit.py`, `claim_binding.py`, `artifact_guard.py`).
- Core LOC: 14,736 files=28 (Tether 8,761 + QED 5,975); cap is <= 13,700
  (over by 1,036).
- Extended total complexity: 87,399 lines = core 14,736 (28 files), scripts
  5,825 (8), tools 3,320 (7), tests 44,200 (66), equivalence registries 344
  (4), mission files 18,974 (210). Test LOC at pass baseline 44,200; mission
  YAML 210 (cap <= 218); tracked evidence/audit files 65 (cap < 500).
- Model pin: both `tether.yaml` files and all current missions declare
  `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`;
  `OPENCODE_MODEL` is exported for every mission run.
- ODE decision (explicit): **KEEP `derivative_ode`** with faithful
  non-vacuous Lean consequence semantics (`HasDerivAt` hypothesis + `deriv`
  goal, binder collision fail-closed) as already landed by genuine missions
  `qed-27a` and `qed-27b`; live focused `test_derivative_ode.py` passes 3/3
  including real Lean execution. Do not narrow the declared shape and do not
  lower its 30-case / 90% floor. Any future claim must cite the live test and
  not the superseded 0/30 historical row.

## Keep / delete / merge decisions

Each keep must prevent false green, enforce the mission contract, contain the
agent, verify/roll back safely, review/audit, or provide declared QED utility.

| Scope | Item | Decision | One-sentence basis |
|---|---|---|---|
| Tether core | `__init__.py` | keep | Package version identity only. |
| Tether core | `__main__.py` | keep | `python -m tether` entry point required to run missions. |
| Tether core | `adapters/__init__.py` | keep | Adapter-agnostic registry and capability flags isolate core from concrete agents. |
| Tether core | `adapters/base.py` | keep | `AgentAdapter` interface is the adapter-agnostic core boundary. |
| Tether core | `adapters/command.py` | keep | Tier-0 shell-free command containment, process-tree kill, timeout and usage capture prevent false green. |
| Tether core | `adapters/experimental.py` | keep | Verified opencode preset carrying the mandatory model-pin wrapper command. |
| Tether core | `adapters/mock.py` | keep | Deterministic mock adapter is used only in unit/fault tests, never closure evidence. |
| Tether core | `audit.py` | keep | Tier-0 session evidence, event log, report writing and secret redaction support auditability. |
| Tether core | `cleanroom.py` | keep | Tier-0 isolated fresh-checkout verification prevents green claims from a dirty tree. |
| Tether core | `cli.py` | trim-keep | Keep `run`, `validate-*`, `rollback`, `report`, `sessions list/show`; delete `doctor`, `sessions stats`, `sessions clean`, `sessions scrub`, `diff`, `logs`, `adapters describe` as non-gate presentation/analytics. |
| Tether core | `config.py` | keep | Config precedence resolves adapter, model pin, sandbox and verification policy. |
| Tether core | `context_files.py` | delete | Context-file injection is not required for false-green prevention or declared utility; delete feature with tests/docs. |
| Tether core | `describe.py` | delete | Adapter metadata display is presentation only; delete with `adapters describe` and its tests/docs. |
| Tether core | `git_safety.py` | keep | Tier-0 checkpoint refs, dirty detection, change capture and scoped rollback prevent false green. |
| Tether core | `kernel.py` | keep | Shipped pure decision kernel is the declared QED Lean-invariant binding target. |
| Tether core | `manifest.py` | keep | Non-git manifest change detection is part of sandbox/change-capture safety. |
| Tether core | `mission.py` | keep | Tier-0 strict mission contract validation including `required_model` and forbidden keys. |
| Tether core | `models.py` | keep | Tier-0 typed mission/config/report schema used across gates. |
| Tether core | `orchestrator.py` | keep | Tier-0 core loop enforces budget, sandbox, git guard, recovery, review and rollback. |
| Tether core | `reliability.py` | keep | Bounded transient retry classifier is a declared failure class and prevents false provider failures. |
| Tether core | `review_policy.py` | keep | Tier-0 adversarial review verdict/ANSI parsing prevents malformed verdict false green. |
| Tether core | `untracked_helper.py` | delete | Dogfood fixture removed in Phase B; untracked-payload capture is enforced by the review/git guard and covered by test_two_repo_holdout_faults. |
| Tether core | `verification.py` | keep | Tier-0 shell-free commands, assertions, probes, mutation and clean-room verification. |
| QED core | `parser.py` | keep | Tier-0 declared grammar, tokenizer, AST, canonical form and shape predicates bind every statement fail-closed. |
| QED core | `agentic_pipeline.py` | trim-keep | Tier-0 semantic binding/type/tactic/Lean gates stay; delete the non-required adapter-repair branch and duplicate helper paths with their tests. |
| QED core | `axiom_audit.py` | keep | Tier-0 fail-closed multi-theorem axiom audit is required for every success claim. |
| QED core | `claim_binding.py` | keep | Tier-0 declaration discovery and statement hashing bind proven claims to requested statements. |
| QED core | `artifact_guard.py` | keep | Tier-0 snapshot/restore stops generated artifacts from dirtying verification evidence. |
| QED core | `tactic_selection.py` | keep | Tier-0 pure AST-driven tactic selection policy extracted from `agentic_pipeline.py` with unchanged shape facts and plans. |
| QED core | `lean_invocation.py` | keep | Tier-0 isolated Lean compiler/process invocation extracted from `agentic_pipeline.py` and monkeypatch-compatible. |
| QED core | `lean_audit.py` | keep | Tier-0 isolated audit-trail and axiom-report validation helpers extracted from `agentic_pipeline.py`. |
| Tether script | `scripts/opencode_tty.py` | keep | Mandatory model-pinned TTY wrapper for every agent and review send. |
| Tether script | `scripts/audit_system_state.py` | delete | Quarantined portfolio ledger helper is not a two-repo core gate. |
| Tether script | `scripts/complexity_accounting.py` | keep | Fail-closed live complexity accounting is required by the ledger cap. |
| Tether script | `scripts/generate_objective_evidence.py` | keep | Fail-closed objective evidence generator supports live-HEAD reporting. |
| Tether script | `scripts/two_repo_report.py` | keep | Fail-closed report generator rejects manifest-supplied objective truth. |
| QED script | `scripts/opencode_tty.py` | keep | QED's mandatory model-pinned wrapper for its own Tether missions. |
| QED script | `scripts/check_aurelius_export.py` | delete | Quarantined downstream export gate is outside the two-repo core claim. |
| QED script | `scripts/check_fin14_exports.py` | delete | Quarantined downstream export gate is outside the two-repo core claim. |
| QED check | `check_sorry.py` | delete | Ad-hoc demo helper; no-sorry gate is enforced by tests and pipeline. |
| QED check | `check_parser.py` | delete | Ad-hoc parser demo duplicated by executable parser tests. |
| QED check | `check_type.py` | delete | Ad-hoc type demo duplicated by executable pipeline tests. |
| QED check | `check_tactic.py` | delete | Ad-hoc tactic demo duplicated by executable pipeline tests. |
| QED check | `check_integration.py` | delete | Ad-hoc integration demo not required by declared gates. |
| QED check | `check_qed02_revised.py` | delete | Superseded parser demo not required by declared gates. |
| QED demo | `comprehensive_demo.py` | delete | Demo script is not a gate and duplicates test coverage. |
| QED export | `AureliusExport.lean` | delete | Quarantined downstream domain export outside core scope. |
| QED export | `VeriTrialExport.lean` | delete | Quarantined downstream domain export outside core scope. |
| QED export | `DriftExport.lean` | delete | Quarantined downstream domain export outside core scope. |
| QED export | `EmergentiaExport.lean` | delete | Quarantined downstream domain export outside core scope. |
| QED export | `Compartmental.lean` | delete | Quarantined downstream domain export outside core scope. |
| QED export | `verify_pbpk_lemmas.py` | delete | Quarantined downstream PBPK verifier outside core scope. |
| QED shape | `reflexive` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `polynomial` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `field_rational` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `ordered_positivity` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `closed_numeric` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `derivative_ode` | keep | Explicit ODE decision: keep non-vacuous consequence semantics with binder-collision fail-closed, no floor reduction. |
| QED shape | `hypothesis_goal_state` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `matrix_entry` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| QED shape | `conservation` | keep | Declared utility shape; public/sealed floor stays 30 cases and >=90%. |
| Missions | Current mission YAMLs | keep+compress | Keep final mission per line plus index; delete superseded redos so total stays <=218 and halved vs the 437 baseline. |
| QED artifact | `output.lean` | keep tracked with guard | Explicit Phase B decision: keep `output.lean` tracked; `artifact_guard.py` snapshots/restores it around runs, test fixtures guard it, and tests assert byte-exact verified source with no dirty residue. |

## Subtraction order and reporting

Batch A deletes the quarantined QED exports/scripts/checks/demo (not core LOC,
but removes dead downstream scope and script complexity). Batch B deletes the
Tether presentation/analytics commands and `describe.py`; Batch C deletes the
`context_files` feature; Batch D trims the QED adapter-repair branch. Every
subtraction mission must record core LOC delta, extended complexity delta,
mission count delta, and utility impact; no floor, test, sandbox, review, or
model pin is weakened.

## Accepted Batch A result (computed live)

- Baseline before product changes: core 14,736; extended total 87,399.
- Live after accepted QED quarantine deletion (commit b42f680) and this accounting cleanup: core 14735; extended total 87289.
- Delta vs baseline: core -1; extended total -110.
- Utility impact: none for declared QED shapes or Tether core gates; deleted QED artifacts were quarantined downstream/demo/check material. No floor, test bar, sandbox, review, or model pin was weakened.
- Remaining core gap vs <=13,700: 1035 lines; Batch B/C/D remain planned.

## Accepted Batch B/C/D result (computed live)

- Live after Batch B/C/D subtraction, mission/evidence pruning, and Phase 2 measurements: core 13618; extended total 83126.
- Delta vs Phase 0 baseline: core -1118; extended total -4273.
- Categories: core=13618, scripts=5449, tools=3320, tests=41848, equivalence_registries=344, mission_files=18547.
- Core ceiling <=13,700: MET. Test LOC cap: MET. Mission-file cap <=218: MET. Evidence/audit <500: MET.
- Utility impact: none for declared QED shapes or Tether false-green gates; deleted Tether CLI presentation/analytics, doctor, adapters metadata, context_files, and QED dead-path code did not supply declared shape utility or false-green enforcement. No floor, test bar, sandbox, review, or model pin was weakened.
