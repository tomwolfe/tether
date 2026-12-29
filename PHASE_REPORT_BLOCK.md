## Current pass update (Phase 0 amendment, Phase 1 substrate freeze, and Phase 6 evidence/complexity compression, 2026-12-29)

This section is the current failure report for this pass; all sections below remain historical evidence and are superseded for live state.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

### Baseline (before any change; fresh clones, isolated temp dir, no sibling repos, no prior .tether state)
- Pre-change HEADs: Tether `dbe2e0d9750c5505a09eb249c14dba1b8de4a0e5`, QED `b377496fa672d659732b9c52ab643fc02fbc7e63`; both clean.
- Baseline fresh-clone gate: Tether `1544 passed, 47 skipped`, ruff clean, mypy 24 source files; QED `675 passed`, real-Lean `test_tether_invariants.py` `1 passed`.
- Baseline objective vector: `false_green_count=0`; `semantic_mismatch_count=0 public / null sealed`; `unreproducible_gate_count=0`; `surviving_non_equivalent_mutants=3647` (3295 survived + 352 timeout; 55 exact equivalents excluded); `stale_or_contradictory_claims=0`; `sibling_repo_dependencies=0`; `human_rescue_events=0 current (19 historical)`; `utility_deficit=null`; `median_sends_to_success=3.0 quoted`; `core_lines_of_code=15796`.
- Baseline complexity: core 15,796; tests 46,423; mission files 437 files / 42,256 lines; evidence files Tether `evidence/**` 10,412 (10,374 shards + 29 reports + 9 summaries), QED 0, plus tracked `.tether` 8 Tether / 25 QED; scripts 5,825; tools 3,320; equivalence 344; extended total 113,964.

### Phase 0 amendment gate
- Mission `two-repo-40-phase0-amended-objective`, session `c6c6eb57ab06`, model `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, review approve, commit `c37a6b1`. Ledger v4 amendment accepted: priority order, tiered mutation bars (Tier 0 >=0.95 + zero critical-function non-equivalent survivors + zero timeouts; Tier 1 >=0.90; Tier 2 >=0.80; individual equivalence only), complexity caps (core <=13,700 by deletion; no test LOC net increase; evidence <500; missions reduced >=half), Lean illustrative-binding rule. No hard constraint or utility floor lowered.

### Phase 1 (Tether substrate freeze and subtraction)
- **1a:** Mission `two-repo-43-phase1-delete-autoprobes-final`, session `f6079689f7d4`, review approve, commit `21f92b3`. Deleted `src/tether/autoprobes.py` (753 lines), `tests/test_autoprobes.py` (1,111 lines), `tests/test_autoprobes_mission.py` (289 lines), AutoProbesSpec/verification.auto_probes from core/docs, stripped retired keys from mission YAMLs, added unknown-key rejection test. Full suite/ruff/mypy green.
- **1b:** `context_files.py` (147 lines) and `reliability.py` (156 lines) retained unchanged; tests green; no new sealed utility measurement for them.
- **1c:** Tether mission `two-repo-46-phase1c-phase6-mechanical-cleanup-final`, session `806e44bb1981`, review approve, commit `35cfbbb`, fixed README/ARCHITECTURE stale PiAdapter/aider/claude claims. QED mission `qed-36-phase1-docs-and-compression`, session `190fdcc93d94`, review approve, commit `1c4e907`, fixed QED README file structure.
- **1d:** Mission `two-repo-47-phase1d-test-tier-markers`, session `19b2acba6f26`, review approve, commit `58787a5`, added `fast`/`integration`/`live` markers and collection hook in `tests/conftest.py`. Canonical mutation suites not remeasured.

### Phase 6 partial complexity purge and evidence refresh
- **Evidence compression:** mission 46 deleted `evidence/mutation_shards/**` (10,374 tracked files) and gitignored the directory. `evidence/**` tracked files are now Tether 34, QED 0; plus tracked `.tether` 8 Tether / 25 QED = 67 evidence/audit files <500.
- **Mission compression:** baseline 437 YAMLs -> 203 at pre-report HEAD (Tether 158, QED 45; 53.5% reduction); report mission deletes two superseded failed YAMLs (49, 50) and adds its own, leaving 202 YAMLs (Tether 157, QED 45, 53.8% reduction, cap <=218). `MISSIONS_INDEX.md` exists in both repos; `MISSIONS_INDEX` rewritten for Tether in report mission.
- **Test/complexity:** test LOC 46,423 -> 44,229 (-2,194; cap met); core LOC 15,796 -> 14,753 (-1,043, still 1,053 over 13,700 cap). Extended total at pre-report HEAD: 86,988 (core 14,753; scripts 5,825; tools 3,320; tests 44,229; equivalence 344; mission files 203/18,517).
- **Evidence metadata refresh:** mission `two-repo-51-phase6-evidence-refresh-final`, session `be94337f6bd8`, model pinned, review approve, commit `1f3ea21`. Deleted 4 stale/deleted-module mutation reports, removed `autoprobes` module and deleted tests from `evidence/canonical_suites.json`, removed stale coverage entries from `module_coverage.json`, filtered 2 autoprobes timeout rows (352 -> 350 unresolved), removed autoprobes from `phase3_inventory.json`, and regenerated `evidence/mutation_registry.json`, `semantic_closure.json`, `utility_corpus.json` via the fail-closed generator. Result: 25/28 declared modules measured; registry `measured=false`, missing `mission.py`, `models.py`, `orchestrator.py`, 3,229 entries (2,824 survived + 350 timeout + 55 equivalent); all 25 mutation reports match live module SHA-256; zero referenced deleted autoprobes artifacts.

### Live state and final fresh-clone gate
- Pre-report live HEADs: Tether `1f3ea216e7d80a95e44d4cce0d6aa955fa9b18a3`, QED `1c4e907908a011a036ae35fdbd74bf5b5019fdd8`; both trees clean.
- Final fresh-clone gate at those HEADs (only `tether/` and `QED/`, isolated temp dir, no sibling repos, no prior .tether state): Tether `1435 passed, 47 skipped`; `ruff check src tests` All checks passed; `mypy src/tether` Success (23 source files); QED `675 passed`; real-Lean `test_tether_invariants.py` `1 passed`.
- Model pin verified in both `tether.yaml` files, `src/tether/adapters/experimental.py`, `QED/CORE_SCOPE.json`, and all cited missions (`opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`); every cited successful report records that model and review `approve`.

### Objective vector (current)
| # | Component | Value |
|---|---|---|
| 1 | `false_green_count` | **0** (failed/cancelled attempts 41,42,44,45,49,50 preserved, reverted, not closure evidence) |
| 2 | `semantic_mismatch_count` | **0 public QED / null sealed** (QED code unchanged; sealed rotations 0/3) |
| 3 | `unreproducible_gate_count` | **0 at final fresh-clone gate**; evidence metadata consistent for 25 measured modules; 3 modules deliberately unmeasured (`null`, not zero) |
| 4 | `surviving_non_equivalent_mutants` | **null/unmeasured overall** (3 modules missing); measured subset 3,174 non-equivalent = 2,824 survived + 350 timeout across 25/28 modules (55 exact equivalents excluded) |
| 5 | `stale_or_contradictory_claims` | **0** (all current mutation reports match live SHAs; registry, suites, coverage, timeout, inventory refreshed; this report current) |
| 6 | `sibling_repo_dependencies` | **0** |
| 7 | `human_rescue_events` | **0 current** (19 historical; no copy-in or operator product rescue) |
| 8 | `utility_deficit` | **null** (QED public 270/270 across 9 shapes, malformed 20/20, unknown_macro 13/13; Tether public floor still unmeasured; sealed 0/3) |
| 9 | `median_sends_to_success` | **2.0 recomputed** from live successful model-pinned approved current-mission reports (`send_count`: 181 at 2, 12 at 3; prior 3.0 quote not trusted) |
| 10 | `core_lines_of_code` | **14,753** (over 13,700 by 1,053); test LOC 44,229 (cap met); mission YAML 202 (cap met); evidence/audit 67 (cap met) |

### Successful current missions (commits / sessions)
- Tether: `c37a6b1` mission 40 session `c6c6eb57ab06`; `21f92b3` mission 43 session `f6079689f7d4`; `35cfbbb` mission 46 session `806e44bb1981`; `58787a5` mission 47 session `19b2acba6f26`; `94e40b5` report mission 48 session `94e40b5a07f3`; `1f3ea21` mission 51 session `be94337f6bd8`.
- QED: `1c4e907` mission qed-36 session `190fdcc93d94`.
- Manifest `TWO_REPO_CURRENT_MISSIONS.json` records missions 40,43,46,47,qed-36 and this report adds mission 51 (`two-repo-51-phase6-evidence-refresh-final`).

### Failed/stopped lines (preserved; no closure evidence; partial work reverted)
- `two-repo-41` session `07427096123d`: operator-cancelled after verification config omitted `clean_room_copy: ../QED` and overbroad grep flagged rejection test. Reverted; superseded by 43.
- `two-repo-42` session `bf1671d2d2e2`: verification regex rejected historical mission YAML prose containing `auto_probes`; code tests passed. Reverted; superseded by 43.
- `two-repo-44` session `d9bd12563708`: verification wrongly required QED mission files under Tether `missions/`. Reverted; superseded by 46.
- `two-repo-45` session `d941214100bf`: 4019-char deterministic command hit PTY line truncation before docs edits. Reverted; superseded by split commands in 46.
- `two-repo-49` session `4090b77efe14`: review rejected canonical-suite refresh because script filtered bare Tether test basenames with root `Path.exists()`, producing empty suites. Reverted; fixed in 51.
- `two-repo-50` session `ea3816a74eea`: deterministic refresh hit 400s wrapper timeout during objective-evidence generator after partial edits. Reverted; rerun with 1200s budget succeeded as mission 51.

### Residual gaps (honest, fail-closed)
- **Phase 2 not started:** QED `agentic_pipeline.py` (3,610 lines) not split into statement binding/type inference/tactic policy/Lean invocation; `test_pipeline.py` not split into fast non-Lean tests; binding duplication against `claim_binding.py`/`axiom_audit.py` not removed; parser shape predicates not pruned; parser/claim_binding/artifact_guard/pipeline not remeasured. QED parser kill rate 0.9458 < Tier-0 0.95; agentic_pipeline 0.6352 far below bar.
- **Phase 3 not started:** kernel.py is still a re-export/helper layer rather than single implementation used by review_policy/orchestrator; duplicate/dead kernel functions not deleted; `TetherInvariants.lean` binding/axiom audit unchanged and illustrative/unbound status not re-adjudicated for new function set.
- **Phase 4 not started:** no Tier-0 survivor closure; 350 timeout rows remain unresolved; 2,824 measured survivors remain; 3 modules unmeasured (`mission.py`, `models.py`, `orchestrator.py`); no remeasurement after Phase 1 changes for those; `cli.py` sessions analytics not moved; core LOC 1,053 over cap; Tier 0/1/2 bars unmet.
- **Phase 5 not started:** Tether public fault floor still unmeasured (line stopped at 23a/23b); sealed rotations 0/3; `utility_deficit` and sealed `semantic_mismatch_count` null; no adversarial saturation passes.
- **Phase 6 residual:** quarantined portfolio reports (`TWO_REPO_FINAL_REPORT.*`, `AURELIUS_*`, `GLOBAL_MINIMUM_REPORT.md`, `mutation_evidence_tether.json`, etc.) and QED downstream exports remain at historical paths and need explicit historical labels or relocation; `MISSIONS_INDEX.md` Tether regenerated by this report mission; report generators pass existing fail-closed tests but no new sealed/utility evaluation run.
- **Next smallest mission:** Phase 3 kernel wiring (move verdict parsing, budget breach, oscillation detector, kill-rate arithmetic into `kernel.py`, have orchestrator/review_policy call them, delete dead kernel functions and update Lean bindings/tests) OR Phase 2a QED pipeline split; for pure complexity progress, delete/move lowest-utility non-Tier-0 presentation code to close the remaining 1,053 core LOC cap gap. Stopping rule NOT met; NOT CLOSED banner preserved.
