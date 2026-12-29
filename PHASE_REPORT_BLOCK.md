## Current pass update (Phase 0 amendment, Phase 1 substrate freeze, Phase 3 kernel+Lean wiring, and Phase 6 evidence/complexity compression, 2026-12-29)

This section is the current failure report for this pass; all sections below remain historical evidence and are superseded for live state.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

### Baseline (before any change; fresh clones, isolated temp dir, no sibling repos, no prior .tether state)
- Pre-change HEADs: Tether `dbe2e0d9750c5505a09eb249c14dba1b8de4a0e5`, QED `b377496fa672d659732b9c52ab643fc02fbc7e63`; both clean.
- Baseline fresh-clone gate: Tether `1544 passed, 47 skipped`, ruff clean, mypy 24 source files; QED `675 passed`, real-Lean `test_tether_invariants.py` `1 passed`.
- Baseline objective vector: `false_green_count=0`; `semantic_mismatch_count=0 public / null sealed`; `unreproducible_gate_count=0`; `surviving_non_equivalent_mutants=3647` (3295 survived + 352 timeout; 55 exact equivalents excluded); `stale_or_contradictory_claims=0`; `sibling_repo_dependencies=0`; `human_rescue_events=0 current (19 historical)`; `utility_deficit=null`; `median_sends_to_success=3.0 quoted`; `core_lines_of_code=15796`.
- Baseline complexity: core 15,796; tests 46,423; mission files 437 files / 42,256 lines; evidence files Tether `evidence/**` 10,412 (10,374 shards + 29 reports + 9 summaries), QED 0, plus tracked `.tether` 8 Tether / 25 QED; scripts 5,825; tools 3,320; equivalence 344; extended total 113,964.

### Phase 0 amendment gate
- Mission `two-repo-40-phase0-amended-objective`, session `c6c6eb57ab06`, model `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, review approve, commit `c37a6b1`. Ledger v4 amendment accepted: priority order; tiered mutation bars (Tier 0 >=0.95 + zero critical-function non-equivalent survivors + zero timeouts; Tier 1 >=0.90; Tier 2 >=0.80; individual equivalence only); complexity caps (core <=13,700 by deletion; no test LOC net increase; evidence <500; missions reduced >=half); Lean illustrative-binding rule. No hard constraint or utility floor lowered.

### Phase 1 (Tether substrate freeze and subtraction)
- **1a:** Mission `two-repo-43-phase1-delete-autoprobes-final`, session `f6079689f7d4`, review approve, commit `21f92b3`: deleted autoprobes source (753 lines), tests (1,400 lines), schema/docs wiring, stripped retired mission keys, added unknown-key rejection test. Full suite/ruff/mypy green.
- **1b:** `context_files.py` (147 lines) and `reliability.py` (156 lines) retained unchanged; tests green; no new sealed utility measurement.
- **1c:** Tether mission `two-repo-46-phase1c-phase6-mechanical-cleanup-final`, session `806e44bb1981`, review approve, commit `35cfbbb`, fixed stale README/ARCHITECTURE claims. QED mission `qed-36-phase1-docs-and-compression`, session `190fdcc93d94`, review approve, commit `1c4e907`, fixed QED README file structure.
- **1d:** Mission `two-repo-47-phase1d-test-tier-markers`, session `19b2acba6f26`, review approve, commit `58787a5`, added fast/integration/live markers and collection hook. Canonical mutation suites not remeasured.

### Phase 3 (kernel wiring and QED shipped bindings) - code/Lean portion landed
- **3a kernel single implementation:** Genuine mission `two-repo-53-phase3-kernel-wiring`, session `66fe1bdef9fe`, review approve, commit `5efd818`. Moved verdict parsing, budget breach/message, oscillation detector/failure signature, retry bound, and kill-rate arithmetic implementations into `src/tether/kernel.py`; budget_breach calls wall/send/usage helpers, detector uses oscillation_count/repeated, orchestrator calls kernel functions, review_policy re-exports identical aliases with duplicate implementations deleted. Deleted dead kernel functions `teeth_rate`, `budget_remaining`, `objective_vector`, `OBJECTIVE_COMPONENT_KEYS` and their obsolete tests. Kernel tests, review/budget/recovery tests, full Tether pytest, ruff, mypy all green.
- **3b QED Lean binding:** QED mission `qed-37-phase3b-lean-shipped-binding`, session `7655e4457337`, review approve, commit `502b6bb`: removed illustrative/unbound theorems (`tether_budget_accounting`, `tether_retry_bounds`, `tether_objective_vector_computation`, `tether_kill_rate_arithmetic`) and deleted `tetherBudgetRemaining` def/theorem; kept only definitions/theorems bound to shipped kernel functions with header comment; QED full 675 tests and real Lean gate green. QED mission `qed-38-phase3-index-update`, session `5656f62ae2f2`, review approve, commit `9fb8ff9`, updated QED mission index.
- **3b differential tests:** Tether mission `two-repo-55-phase3b-tether-lean-differential-update`, session `cec6786964f6`, review approve, commit `f1aae3c`: updated expected theorem/def lists and extended real-Lean differential Python-vs-Lean checks to tetherRetryAllowed, tetherKillRateDenominator, and tetherOscillationCount against kernel.retry_allowed, kill_rate_denominator, oscillation_count, plus existing boolean checks; focused tests and ruff green.
- **3c stale docstring fix:** Tether mission `two-repo-58-phase3-kernel-docstring`, session `3ec2362bf656`, review approve, commit `389f653`, corrected kernel module docstring to describe it as the single shipped implementation instead of a re-export of review/verification logic.

### Phase 6 partial complexity purge and evidence refresh
- **Evidence compression:** mission 46 deleted `evidence/mutation_shards/**` (10,374 files) and gitignored it. `evidence/**` tracked files now Tether 32, QED 0, plus tracked `.tether` 8 Tether / 25 QED = 65 evidence/audit files <500.
- **Mission compression:** baseline 437 YAMLs -> 208 at pre-report HEAD (Tether 161, QED 47; 52.4% reduction); report mission adds its own, leaving 209 YAMLs (Tether 162, QED 47; 52.2% reduction, cap <=218). `MISSIONS_INDEX.md` exists in both repos; Tether index regenerated by report mission.
- **Test/complexity:** test LOC 46,423 -> 44,200 (-2,223; cap met); core LOC 15,796 -> 14,736 (-1,060, still 1,036 over 13,700 cap). Extended total at pre-report HEAD: 87,275 (core 14,736; scripts 5,825; tools 3,320; tests 44,200; equivalence 344; mission files 208/18,850).
- **Evidence refresh after Phase 3:** mission `two-repo-56-phase3-evidence-refresh`, session `f6c9403f7f9c`, review approve, commit `8656cf1`: deleted stale kernel and review_policy reports, removed their stale coverage entries, regenerated registry via fail-closed generator. Result: 23/28 modules measured; registry `measured=false`, missing `kernel.py`, `mission.py`, `models.py`, `orchestrator.py`, `review_policy.py`; 3,002 entries (2,597 survived + 350 timeout + 55 equivalent); all 23 remaining reports match live module SHA-256; no stale reports.
- **Report/mission accounting:** mission `two-repo-52-phase6-report-update`, session `ce02c7903659`, review approve, commit `cfe829b`, refreshed report, Tether index, deleted superseded failed mission YAMLs 49/50, added mission 51 to manifest.

### Live state and final fresh-clone gate
- Pre-report live HEADs: Tether `389f653c87e843b9cd1fd7d8a53ca61ad5cee343`, QED `9fb8ff983eea583a3d9fcb519ca712b8031c3e18`; both trees clean.
- Final fresh-clone gate at those HEADs (only `tether/` and `QED/`, isolated temp dir, no sibling repos, no prior .tether state): Tether `1433 passed, 47 skipped`; `ruff check src tests` All checks passed; `mypy src/tether` Success (23 source files); QED `675 passed`; real-Lean `test_tether_invariants.py` `1 passed`.
- Model pin verified in both `tether.yaml` files, `src/tether/adapters/experimental.py`, `QED/CORE_SCOPE.json`, and all cited missions (`opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`); every cited successful report records that model and review `approve`.

### Objective vector (current)
| # | Component | Value |
|---|---|---|
| 1 | `false_green_count` | **0** (failed/cancelled attempts preserved, reverted, never closure evidence) |
| 2 | `semantic_mismatch_count` | **0 public QED / null sealed** (QED core code unchanged; sealed rotations 0/3) |
| 3 | `unreproducible_gate_count` | **0 at final fresh-clone gate**; evidence metadata consistent for 23 measured modules; 5 modules deliberately unmeasured (`null`, not zero) |
| 4 | `surviving_non_equivalent_mutants` | **null/unmeasured overall** (5 modules missing); measured subset 2,947 non-equivalent = 2,597 survived + 350 timeout across 23/28 modules (55 exact equivalents excluded) |
| 5 | `stale_or_contradictory_claims` | **0** (all 23 current mutation reports match live SHAs; registry/suites/coverage/timeout/inventory refreshed; this report current) |
| 6 | `sibling_repo_dependencies` | **0** |
| 7 | `human_rescue_events` | **0 current** (19 historical; no copy-in or operator product rescue) |
| 8 | `utility_deficit` | **null** (QED public 270/270 across 9 shapes, malformed 20/20, unknown_macro 13/13; Tether public floor unmeasured; sealed 0/3) |
| 9 | `median_sends_to_success` | **2.0 recomputed** from live successful model-pinned approved current-mission reports (`send_count`: 181 at 2, 12 at 3; prior 3.0 quote not trusted) |
| 10 | `core_lines_of_code` | **14,736** (over 13,700 by 1,036); test LOC 44,200 (cap met); mission YAML 209 (cap met); evidence/audit 65 (cap met) |

### Successful current missions (commits / sessions)
- Tether: `c37a6b1` mission 40 session `c6c6eb57ab06`; `21f92b3` mission 43 session `f6079689f7d4`; `35cfbbb` mission 46 session `806e44bb1981`; `58787a5` mission 47 session `19b2acba6f26`; `94e40b5` report mission 48 session `94e40b5a07f3`; `1f3ea21` mission 51 session `be94337f6bd8`; `cfe829b` report mission 52 session `ce02c7903659`; `5efd818` mission 53 session `66fe1bdef9fe`; `f1aae3c` mission 55 session `cec6786964f6`; `8656cf1` mission 56 session `f6c9403f7f9c`; `389f653` mission 58 session `3ec2362bf656`.
- QED: `1c4e907` mission qed-36 session `190fdcc93d94`; `502b6bb` mission qed-37 session `7655e4457337`; `9fb8ff9` mission qed-38 session `5656f62ae2f2`.
- Manifest updates include missions 40,43,46,47,51,53,55,56,qed-36,qed-37,qed-38 as appropriate; report missions remain accounting commits.

### Failed/stopped lines (preserved; no closure evidence; partial work reverted)
- `two-repo-41` session `07427096123d`: operator-cancelled after verification config omitted `clean_room_copy: ../QED` and overbroad grep flagged rejection test. Reverted; superseded by 43.
- `two-repo-42` session `bf1671d2d2e2`: verification regex rejected historical mission YAML prose containing `auto_probes`; code tests passed. Reverted; superseded by 43.
- `two-repo-44` session `d9bd12563708`: verification wrongly required QED mission files under Tether `missions/`. Reverted; superseded by 46.
- `two-repo-45` session `d941214100bf`: 4019-char deterministic command hit PTY line truncation before docs edits. Reverted; superseded by split commands in 46.
- `two-repo-49` session `4090b77efe14`: review rejected canonical-suite refresh because script filtered bare Tether test basenames with root `Path.exists()`, producing empty suites. Reverted; fixed in 51.
- `two-repo-50` session `ea3816a74eea`: deterministic refresh hit 400s wrapper timeout during objective-evidence generator after partial edits. Reverted; rerun with 1200s budget succeeded as mission 51.

### Residual gaps (honest, fail-closed)
- **Phase 2 not started:** QED `agentic_pipeline.py` (3,610 lines) not split into statement binding/type inference/tactic policy/Lean invocation; `test_pipeline.py` not split into fast non-Lean tests; binding duplication against `claim_binding.py`/`axiom_audit.py` not removed; parser shape predicates not pruned; QED parser/claim_binding/artifact_guard/pipeline not remeasured. QED parser kill rate 0.9458 < Tier-0 0.95; agentic_pipeline 0.6352 far below bar.
- **Phase 4 not started:** no Tier-0 survivor closure; 350 timeout rows remain unresolved; 2,597 measured survivors remain; 5 Tether modules unmeasured (`kernel.py`, `mission.py`, `models.py`, `orchestrator.py`, `review_policy.py`); `cli.py` sessions analytics not moved; core LOC 1,036 over cap; Tier 0/1/2 mutation bars unmet.
- **Phase 5 not started:** Tether public fault floor remains unmeasured (line stopped at 23a/23b); sealed rotations 0/3; `utility_deficit` and sealed `semantic_mismatch_count` null; no adversarial saturation passes.
- **Phase 6 residual:** quarantined portfolio reports and QED downstream exports remain at historical paths needing labels/relocation; report generators pass existing fail-closed tests but no seeded utility evaluation run.
- **Next smallest mission:** remeasure `src/tether/kernel.py` and `src/tether/review_policy.py` (and eventually mission/models/orchestrator) to restore full mutation coverage, then Phase 2a QED pipeline split or Phase 4 Tier-0 survivor closure; complexity cap needs 1,035 lines of deletion from lowest-utility non-Tier-0 code. Stopping rule NOT met; NOT CLOSED banner preserved.
