# Bounded Two-Repository Baseline and Failure Report — Tether / QED

> **HISTORICAL INTERIM RECORD (superseded by `TWO_REPO_FINAL_REPORT.md`).**
> This file records the first Phase 1 measurement and an earlier stop point.
> Its final objective vector and residual-gap list are historical only and
> MUST NOT be cited as current closure evidence. See the current generated
> `TWO_REPO_FINAL_REPORT.md` for the latest evidence-backed status.

**Historical status at that stop point: NOT CLOSED. The bounded stopping rule was NOT met.**
Bounded universe: ONLY `tether/` and `QED/` cloned/dogfooded as two repos; no
claim of unrestricted global minimality is made.

## Baseline measurement (fresh two-repo clones)

- Tether product baseline HEAD: `0b3a1e47dbcd473e3eed354a8d087af5d5b86bbb`
- QED product baseline HEAD: `96c7cccae7fa884f25ebd5cb5d7fac3093820c71`
- Both trees clean in isolated clones containing only `tether/` and `QED/`.
- Tether tests: 48 failed, 874 passed (47 clean-clone failures in
  `tests/test_audit_system_state.py` because six sibling repos are absent;
  1 model-drift docs failure in `tests/test_docs.py`).
- Tether lint: `ruff check src tests` -> 1 F401 error in
  `tests/test_collect_quint_evidence.py`; `mypy src/tether` -> success.
- QED tests: 370 passed in clean two-repo clone; `test_axiom_audit.py` 11
  passed; Lean `4.33.0`, `lean-toolchain` `leanprover/lean4:v4.33.0`,
  Mathlib manifest inputRev `v4.33.0`.
- Config/model audit baseline:
  - Tether 103 mission files: 14 declare `required_model`, 89 lack it;
    89 use TTY wrapper; 51 reference sibling repositories (historical).
  - QED 13 mission files: 0 declare `required_model`; 1 used the TTY wrapper.
  - Both `tether.yaml` files configure `opencode-go/deepseek-v4.1-flash`.

### Baseline objective vector

```
(false_green_count=0,
 semantic_mismatch_count=1,
 unreproducible_gate_count=48,
 surviving_non_equivalent_mutants=null [not measured],
 stale_or_contradictory_claims=1,
 sibling_repo_dependencies=1 [blocking core clean-clone gate],
 human_rescue_events=0,
 median_sends_to_success=null [no current two-repo closure mission yet],
 core_lines_of_code=14205)
```

## Work performed and committed evidence

### Tether

- `aed5000` — Phase 0 bounded objective ledger:
  `TWO_REPO_OBJECTIVE_LEDGER.md`.
- Mission contract `two-repo-03-evidence-report` committed as `f5fa046`.
- Mission `two-repo-02-hygiene` — session `58f77d7e8053`, required/actual
  model `opencode-go/deepseek-v4.1-flash`, review `approve`, status
  `success`, 3 sends, sandbox violations `[]`:
  - fixed `docs/ADAPTERS.md` stale model string to match
    `OpencodeAdapter`/`scripts/opencode_tty.py` actual preset;
  - quarantined six-repo portfolio test module from a missing-sibling
    clean-room gate while preserving full execution when all six siblings
    exist;
  - removed unused import causing ruff failure;
  - added `TWO_REPO_CURRENT_MISSIONS.json`.
  - Commit: `cdd1c9ad…` (see git log).

### Failed / cancelled Tether missions (evidence preserved)

- `two-repo-03-evidence-report` — session `c99dbeb905c7`, model
  `opencode-go/deepseek-v4.1-flash`; planning/execution produced no product
  files, large embedded context caused oversized prompt/timeout; operator
  interrupted during recovery; mission marked `cancelled`; working tree
  remained clean. The fail-closed report generator was NOT produced.

### QED

- Mission contract `qed-06-semantic-closure` committed as `1d5166a`; repaired
  contract committed as `7b9869f`.
- Failed session `981f2e251fef` (`qed-06-semantic-closure`): required/actual
  model `opencode-go/deepseek-v4.1-flash`, status `failed`, no code changes
  (94 KB execution prompt bloated by planning output and timed out). No
  review ran. QED tree clean; evidence preserved.
- Failed session `1387af160ad7` after contract repair: required/actual model
  matched, planning concise, execution drifted/timed out after modifying only
  `parser.py` (+13 lines), missing `test_semantic_closure.py` and
  `CORE_SCOPE.json`. Mission failed; operator rolled back the unverified
  working-tree change via `tether rollback 1387af160ad7 --clean`. Evidence
  preserved; QED tree clean.

## Final objective vector at this stop point

```
(false_green_count=0,
 semantic_mismatch_count=1,
 unreproducible_gate_count=0,
 surviving_non_equivalent_mutants=null [exhaustive mutation not run],
 stale_or_contradictory_claims=0,
 sibling_repo_dependencies=0 [core; historical missions remain archived],
 human_rescue_events=0,
 median_sends_to_success=3.0,
 core_lines_of_code=14205)
```

## QED semantic / axiom gate status

- Existing baseline QED axiom/sorry gates remain intact: `ALLOWED_AXIOMS =
  {propext, Classical.choice, Quot.sound}`; existing `test_axiom_audit.py`
  11 passed; `test_pipeline.py` 370 passed in two-repo clean clone.
- Required Phase 3 closure is **NOT implemented**: `generate_lean_code` still
  renders via text transformation (`to_lean_expression`) instead of a
  canonical AST printer; statement reparse/canonical comparison binding,
  proof/axiom-report binding in success traces, holdout semantic corpus, and
  reconciled QED translation docs are absent. Therefore a valid proof of a
  semantically different statement cannot yet be claimed impossible.

## Mutation kill rates

- Exhaustive core-module mutation over declared Tether and QED core modules
  was **not run** because closure prerequisites (Phase 3/4/5) were not green.
- No kill-rate claim is made. Baseline/final survivor counts are recorded as
  `null` (unmeasured), not zero.
- Mission `two-repo-02-hygiene` did not enable mutation; its report
  `mutation` is null. Existing historical mutation files are historical only.

## Quarantined / deleted

- Quarantined from two-repo core gate: `tests/test_audit_system_state.py`
  (six-repo portfolio ledger test skips only when six siblings absent);
  documented historical mission files via `TWO_REPO_CURRENT_MISSIONS.json`.
- Nothing deleted; downstream portfolio artifacts and historical reports
  preserved but not current evidence.
- QED downstream domain exports remain in tree and not part of core objective.

## Residual risks and non-goals

- No OS-level containment of a malicious agent; detection stops at auditable
  Git/filesystem/session/manifest boundaries.
- No arbitrary LaTeX or arbitrary Lean theorem proving claimed.
- Unverified adapters (`pi`, unverified presets) not claimed.
- Downstream domain correctness outside `tether/` and `QED/` out of scope.
- OpenCode/Tether wrapper hard 240s per-call execution timeout and large
  mission prompts caused repeated failed/partial sessions; this is a
  residual dogfooding reliability risk requiring a bounded follow-up fix.

## Next smallest mission

1. `qed-06-semantic-closure` split into small bounded missions (parser
   `SUPPORTED_MACROS` + strict AST parse + `ast_to_lean` first; then pipeline
   AST-only generation/binding + axiom-report binding + adversarial tests;
   then docs/CORE_SCOPE), each with concise prompts/no context-file bloat and
   verified holdout corpus.
2. Implement and verify `two-repo-03-evidence-report` fail-closed generator.
3. Proceed to Phase 4 fault matrix holdout, Phase 5 subtraction, Phase 6
   exhaustive mutation + two seeded saturation passes, then generate Phase 7
   authoritative report; do not claim closure until all objective components
   1–7 are zero and mutation/saturation conditions are met.
