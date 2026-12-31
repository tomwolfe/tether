## Current pass update (Phase 3 QED wrapper-ablation checkpoint, 2026-12-31)

This section supersedes the prior mission-wrapper ablation checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `826eb65fa1b9f36e575ac06e90aa958d81fa7fd6`, QED `01f73f7d88c0e13259420c8ff055fc5a001fef99`; trees clean before this report mission.
- Phase 3 QED ablation deletion: genuine mission `qed-116-phase3-delete-unused-to-lean-expression-wrapper` (session `a4537fb94c83`, model `opencode-go/deepseek-v4.1-flash`, review approve) deleted the test-only `to_lean_expression` compatibility wrapper from `agentic_pipeline.py` and its five wrapper-specific tests from `test_pipeline.py`, retaining parser/canonical-rendering and generated-theorem tests; genuine mission `qed-117-phase3-index-update` (session `e8cc38428cc4`, review approve) refreshed QED's index. This mission removes the deleted function name from the ledger v5 critical-functions table. Ablation report: core delta **-31 LOC** (13669 -> 13638); test LOC delta **-59 LOC** (40838 -> 40779); deterministic operator-v2 mutants removed **17** for `agentic_pipeline.py` (1138 -> 1121); tests deleted **5 wrapper-specific tests**; utility effect **none for declared shapes/gates** (parser/canonical rendering and generated-theorem tests retained, full QED suite passed).
- Live complexity: core **13638 lines across 28 files** (<=13,700 cap MET); extended total **68732** (core=13638, scripts=5044, tools=3837, tests=40779, equivalence_registries=344, mission_files=5090 across 72 files). Tracked evidence: **31 files / 994498 bytes / 27636 records** (total files 210). Test LOC is 40779 (net -74 vs pass baseline 40,853). Tether mission YAML count refreshed to 43.
- Canonical mutation freshness: 13 live, 8 stale (`agentic_pipeline.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13638.
- Residual work: v5(a) contract-string classification and raw/contract reporting; Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; remaining mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: define a deterministic site-context-based v5(a) contract classification with an explicit closed taxonomy and tests, or refresh the next smallest stale QED module after human review of cost.

## Current pass update (Phase 3 mission-wrapper ablation checkpoint, 2026-12-31)

This section supersedes the prior v5(a) second cleanup checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `5207d9e5172a7d4af3fbe7e7d8e7900f9ffe1ba2`, QED `92f4f609b357da0f5dfbd20084a30895a51d4c77`; trees clean before this report mission.
- Phase 3 ablation deletion: genuine mission `two-repo-114-phase3-delete-unused-validate-mission-file` (session `1f4ab5e237d3`, model `opencode-go/deepseek-v4.1-flash`, review approve) deleted the unused `validate_mission_file` wrapper from `src/tether/mission.py` and removed its name from the ledger v5 Tier 0 critical-functions table. Ablation report: core delta **-5 LOC** (13674 -> 13669); mutants removed **3** deterministic operator-v2 mutants for that file (437 -> 434); tests deleted **0**; utility effect **none** (dead wrapper, scoped gates passed).
- Live complexity: core **13669 lines across 28 files** (<=13,700 cap MET); extended total **68638** (core=13669, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4906 across 69 files). Tracked evidence: **31 files / 994498 bytes / 27636 records** (total files 207). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 42.
- Canonical mutation freshness: 13 live, 8 stale (`agentic_pipeline.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13669.
- Residual work: v5(a) contract-string classification and raw/contract reporting; Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; remaining mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: define a deterministic site-context-based v5(a) contract classification with a closed taxonomy and tests, or refresh the next smallest stale QED module after human review of cost.

## Current pass update (Phase 4 v5(a) second cleanup checkpoint, 2026-12-31)

This section supersedes the prior v5(a) cleanup checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `2f55fa05d75fee27fa448e2ebff7c2c22f443341`, QED `92f4f609b357da0f5dfbd20084a30895a51d4c77`; trees clean before this report mission.
- Two further v5(a) attempts (`two-repo-112`, session `5e48112791d3`; `two-repo-112b`, session `71e79c7752e5`) were reverted by review and their mission YAMLs deleted by this cleanup. No contract-string classification product code landed; artifact_guard raw kill rate remains 0.8571 and contract kill rate is not yet claimed.
- Live complexity: core **13674 lines across 28 files** (<=13,700 cap MET); extended total **68515** (core=13674, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4778 across 67 files). Tracked evidence: **31 files / 994498 bytes / 27636 records** (total files 205). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 40.
- Canonical mutation freshness: 13 live, 8 stale (`agentic_pipeline.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13674.
- Residual work: v5(a) contract-string classification and raw/contract reporting; Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; remaining mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: define a deterministic site-context-based v5(a) contract classification with an explicit closed taxonomy and tests, or refresh the next smallest stale QED module after human review of cost.

## Current pass update (Phase 4 v5(a) classification cleanup checkpoint, 2026-12-31)

This section supersedes the prior artifact_guard mutation refresh checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `e2a24969b5f67c04f819e839315c020142a5a822`, QED `92f4f609b357da0f5dfbd20084a30895a51d4c77`; trees clean before this report mission.
- v5(a) contract-string classification attempt status: eleven genuine mission attempts (`two-repo-110` through `110k`, sessions `1d0cd4bc6877`, `78bb53d19eef`, `64283fc66b01`, `3a9942f8f351`, `10445ef04732`, `5638d5d1c022`, `bf005ce1a574`, `f39f150e1133`, `ca71e1b434e7`, `23b1e1458d06`, `b1facd7c01df`) were reviewed/reverted and their mission YAMLs deleted by this cleanup. No contract-classification product code landed; only the earlier artifact_guard report/evidence refresh (missions `two-repo-108` and `two-repo-109`) remains. Contract-string taxonomy remains open and unmeasured; report raw kill rate is 0.8571 and contract kill rate is not yet claimed.
- Live complexity: core **13674 lines across 28 files** (<=13,700 cap MET); extended total **68450** (core=13674, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4713 across 66 files). Tracked evidence: **31 files / 994498 bytes / 27636 records** (total files 204). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 39.
- Canonical mutation freshness: 13 live, 8 stale (`agentic_pipeline.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13674.
- Residual work: v5(a) contract-string classification and raw/contract reporting; Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; remaining mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: define an explicit, testable v5(a) contract-string taxonomy (site-context plus value classes) in a fresh mission, or refresh the next smallest stale QED module after human review of cost.

## Current pass update (Phase 4 artifact_guard mutation refresh checkpoint, 2026-12-31)

This section supersedes the prior Phase 3 QED dead-code ablation checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `372d535e3e3171d9bc717678319904804a211c6a`, QED `92f4f609b357da0f5dfbd20084a30895a51d4c77`; trees clean before this report mission.
- Phase 4 measurement landed: operator-v2 full canonical-suite enumeration for QED `artifact_guard.py` at QED HEAD `92f4f609b357da0f5dfbd20084a30895a51d4c77` produced a complete report committed by genuine mission `two-repo-108-phase4-commit-artifact-guard-mutation-report` (session `4ab984b8c069`, model `opencode-go/deepseek-v4.1-flash`, review approve). Report metrics: generated **51**, killed **24**, survived **4**, timeout **23**, **raw kill rate 0.8571** (24/28 non-timeout mutants); contract-classified kill rate is not yet emitted by the enumerator (v5(a) classification remains open). All 23 timeout rows were reconciled into `evidence/timeout_adjudication.json` by this mission; total timeouts remain **373** unresolved.
- Live complexity: core **13674 lines across 28 files** (<=13,700 cap MET); extended total **68376** (core=13674, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4639 across 65 files). Tracked evidence: **31 files / 994498 bytes / 27636 records** (total files 203). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 38.
- Canonical mutation freshness: 13 live, 8 stale (`agentic_pipeline.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13674.
- Residual work: v5(a) contract-string classification and raw/contract reporting; Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; remaining mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: implement v5(a) contract-string site classification and raw/contract kill-rate reporting in the mutation enumerator/cache summary, or refresh the next smallest stale QED module after human review of cost.

## Current pass update (Phase 3 QED dead-code ablation checkpoint, 2026-12-31)

This section supersedes the prior ablation checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `86cca776f6cf8e402046006e32fb8d719c0e50b5`, QED `92f4f609b357da0f5dfbd20084a30895a51d4c77`; trees clean before this report mission.
- Phase 3 QED ablation deletion: genuine mission `qed-57b-phase3-dead-code-cleanup-redo` (session `5caf50420cd9`, model `opencode-go/deepseek-v4.1-flash`, review approve) deleted the unused `TRACE_NAME` constant and comment from `artifact_guard.py`, the unused top-level `tempfile` import from `lean_invocation.py`, and the unused `json` and `Path` imports from `agentic_pipeline.py`; failed precursor `qed-57` (session `8616f853d75a`) was reverted and its mission YAML deleted. Genuine mission `qed-58-phase3-index-update` (session `657bf19f2cc8`, review approve) refreshed QED's mission index. Ablation report: core delta **-8 LOC** (13682 -> 13674); mutants removed **2** deterministic operator-v2 mutants; tests deleted **0**; utility effect **none** (dead code, full 671-test QED suite passed).
- Live complexity: core **13674 lines across 28 files** (<=13,700 cap MET); extended total **68250** (core=13674, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4513 across 63 files). Tracked evidence: **31 files / 994698 bytes / 27642 records** (total files 201). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 36.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13674.
- Residual work: Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; Phase 4 mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: Phase 4 canonical mutation refresh for `src/tether/review_policy.py` with a resumable gitignored cache and complete summary committed through a no-product-code mission.

## Current pass update (Phase 3 ablation checkpoint, 2026-12-31)

This section supersedes the prior docs-truth checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `ca5f8835201013789001dd2f0c49b732c24173b5`, QED `e4c3ef4712bee9d13cb0aa77b3d7b57444eea890`; trees clean before this report mission.
- Phase 3 ablation deletion: genuine mission `two-repo-105-phase3-delete-unused-capability-flags` (session `b4bdb154edf2`, model `opencode-go/deepseek-v4.1-flash`, review approve) deleted the unused `capability_flags` helper and its unused `List` import from `src/tether/adapters/__init__.py`; the ledger's historical Phase 3 note now records the later deletion. Ablation report: core delta **-16 LOC** (13698 -> 13682); total line delta **-16 LOC** before mission-metadata growth; mutants removed **26** deterministic operator-v2 mutants for that file (74 -> 48); tests deleted **0**; utility effect **none for declared QED shapes or Tier 0 gates** (the helper was unmeasured/dead and broke no gate).
- Live complexity: core **13682 lines across 28 files** (<=13,700 cap MET); extended total **68073** (core=13682, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4328 across 60 files). Tracked evidence: **31 files / 994698 bytes / 27642 records** (total files 198). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 35.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13682.
- Residual work: Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; survivor-closure test consolidation; Phase 4 mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: Phase 4 canonical mutation refresh for the smallest missing module `src/tether/review_policy.py` with a resumable gitignored cache and complete summary committed through a no-product-code mission.

## Current pass update (Phase 2 docs-truth checkpoint, 2026-12-31)

This section supersedes the prior evidence-accounting checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `9360be6835941d26c99f82999b580b9f327b7f2b`, QED `e4c3ef4712bee9d13cb0aa77b3d7b57444eea890`; trees clean before this report mission.
- Documentation truth: genuine QED mission `qed-56-phase2-docs-truth-update` (session `8c51c41db85d`, model `opencode-go/deepseek-v4.1-flash`, review approve) updated README.md and IMPLEMENTATION_SUMMARY.md file maps to list `tactic_selection.py`, `lean_invocation.py`, and `lean_audit.py` with the narrowed `agentic_pipeline.py` orchestration role, and refreshed QED's mission index. This Tether mission records the three new QED core owners as keep rows in `TWO_REPO_PHASE1_KEEP_DELETE.md`.
- Live complexity: core **13698 lines across 28 files** (20 Tether + 8 QED; <=13,700 cap MET); extended total **67959** (core=13698, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4198 across 58 files). Tracked evidence: **31 files / 994698 bytes / 27642 records** (total files 196). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 33.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13698.
- Residual work: Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; Phase 3 Tether ablation subtraction and parametrized survivor-closure test consolidation; Phase 4 mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: Phase 3 consolidation of the three `tests/test_orchestrator_survivor_closure*.py` batches into parametrized tables with net-decreasing test LOC, then Phase 4 refresh of canonical mutation starting with `review_policy.py`.

## Current pass update (Phase 3 evidence-accounting checkpoint, 2026-12-31)

This section supersedes the prior invocation-audit split checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `24ed73aa69c9a920413a84e2e56e1efba823f3b3`, QED `329b7fe2d1066a4e5cc4cd495e914d34d0c327e6`; trees clean before this report mission.
- Ledger v5(c) measurement implementation: genuine mission `two-repo-102c-phase3-evidence-complexity-accounting-redo2` (session `3ae0558e323c`, model `opencode-go/deepseek-v4.1-flash`, review approve) upgraded `scripts/complexity_accounting.py` to schema v4 so tracked evidence enters total complexity by files, bytes, and records; it uses `git ls-files` for tracked evidence when a Git repo is present, falls back for isolated fixtures, excludes `mutation_shards` caches, counts JSON leaf records, fails closed on invalid UTF-8/JSON, and rewrites `tests/test_complexity_accounting.py` more compactly with behavioral coverage for shard skipping, tracked-only evidence, and invalid evidence. Failed precursors `two-repo-102` (session `8ef62f0c00fd`) and `two-repo-102b` (session `234a0a81a4ad`) were reverted and their mission YAMLs deleted.
- Live complexity: core **13698 lines across 28 files** (20 Tether + 8 QED; <=13,700 cap MET); extended total **67834** (core=13698, scripts=5044, tools=3837, tests=40838, equivalence_registries=344, mission_files=4073 across 56 files). Tracked evidence now enters complexity: **31 files / 994698 bytes / 27642 records** (total files including evidence: 194). Test LOC is 40838 (net -15 vs pass baseline 40,853). Tether mission YAML count refreshed to 32.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13698.
- Residual work: Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; Phase 3 Tether ablation subtraction and parametrized survivor-closure test consolidation; Phase 4 mutation refresh and 373 timeout adjudications; two independent saturation passes.
- Next smallest mission: Phase 3 consolidation of the three `tests/test_orchestrator_survivor_closure*.py` batches into parametrized tables with net-decreasing test LOC, then Phase 4 refresh of canonical mutation starting with `review_policy.py`.

## Current pass update (Phase 2 invocation-audit split checkpoint, 2026-12-31)

This section supersedes the prior tactic-split checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `4f279073464beb37670b865e73cb1a2fc1346033`, QED `329b7fe2d1066a4e5cc4cd495e914d34d0c327e6`; trees clean before this report mission.
- Phase 2 QED split completed structurally: genuine mission `qed-53-phase2-dead-import-cleanup` (session `1712320e878e`, review approve) deleted 11 stale imports plus one dead local left by the extractions; genuine mission `qed-54b-phase2-split-invocation-audit-redo` (session `8bc7a74ae343`, review approve) extracted active Lean invocation into `lean_invocation.py` and audit/axiom-report helpers into `lean_audit.py`, mixed them into `LeanAgenticPipeline`, and preserved all re-exports including `_output_line_for_match`, `_ANSI_ESCAPE_RE`, `ALLOWED_AXIOMS`, and `_validate_clean_axiom_report`; failed precursor `qed-54` (session `b727890c400a`) was reverted and its mission YAML deleted. Genuine mission `qed-55-phase2-core-scope-update` (session `20689896a95d`, review approve) declared both new modules core and refreshed the QED index. Genuine mission `two-repo-100-phase2-split-core-accounting` (session `5f0f20d12036`, review approve) added them to Tether's complexity/report core lists and ledger section 1.2.
- Live complexity: core **13698 lines across 28 files** (<=13,700 cap MET; 20 Tether + 8 QED core files); extended total **67597** (core=13698, scripts=4922, tools=3837, tests=40852, equivalence_registries=344, mission_files=3944 across 54 files). Test LOC is 40852 (net -1 vs pass baseline 40,853). Tether mission YAML count refreshed to 30. Tracked tether evidence accounting per v5(c) remains open.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 7 missing (`lean_audit.py`, `lean_invocation.py`, `src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13698.
- Residual work: Fake-Lean fidelity contract and real-Lean public/sealed utility evaluation; evidence-complexity accounting per v5(c); Tether ablation subtraction and parametrized survivor-closure tables; mutation refresh and 373 timeout adjudications; two saturation passes.
- Next smallest mission: implement evidence-complexity accounting per v5(c) in `scripts/complexity_accounting.py` with updated behavioral tests, then begin Phase 3 ablation subtraction and Phase 4 mutation refresh.

## Current pass update (Phase 2 tactic-split checkpoint, 2026-12-31)

This section supersedes the prior continuation checkpoint for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `2a660abd514214d600bde39550c1e3377ec808e4`, QED `2512336f38f24dd9270f468d724e098953a7c83d`; trees clean before this report mission.
- Phase 2 QED split step 1: genuine mission `qed-51-phase2-split-tactic-selection` (session `7dff31a5dc82`, model `opencode-go/deepseek-v4.1-flash`, review approve) extracted pure tactic selection into `tactic_selection.py` (`_TACTIC_STEPS`, `compose_tactic`, `StatementShape`, `GoalState`, `_shape_from_node`, `_plan_for_shape`) and re-exported it from `agentic_pipeline.py` with unchanged behavior. Genuine mission `qed-52-phase2-core-scope-update` (session `5de739e24654`, review approve) declared `tactic_selection.py` in `CORE_SCOPE.json` and refreshed QED's index. Genuine mission `two-repo-98b-phase2-tactic-core-accounting-redo` (session `e2034785c87c`, review approve) added `tactic_selection.py` to Tether's complexity/report core-module lists and ledger section 1.2. Failed precursor `two-repo-98` (session `ac4d3b41eecb`) was reverted and its mission YAML deleted.
- Live complexity: core **13683 lines across 26 files** (<=13,700 cap MET; now 26 core files including `tactic_selection.py`); extended total **67267** (core=13683, scripts=4918, tools=3837, tests=40852, equivalence_registries=344, mission_files=3633 across 49 files). Test LOC is 40852 (net -1 vs pass baseline 40,853). Tether mission YAML count refreshed to 28. Tracked tether evidence accounting per v5(c) remains open.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 5 missing (`src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`, `tactic_selection.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null; unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0; core_lines_of_code=13683.
- Residual work: split isolated Lean invocation and isolated audit out of `agentic_pipeline.py`; Tether ablation subtraction and parametrized survivor-closure tables; mutation refresh and 373 timeout adjudications; public/sealed utility evaluation with real Lean; evidence-complexity accounting; saturation passes.
- Next smallest mission: split the isolated Lean invocation layer out of `agentic_pipeline.py` into a declared core module with unchanged monkeypatch-visible API, then the audit layer.

## Current pass update (Phase 2 shape-table continuation checkpoint, 2026-12-30)

This section supersedes the Phase 0-2 checkpoint section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `5e48edcd2f2eb415e0b736c7e074548c8d468ea9`, QED `8c2a0a7abe0ce7023840e80272638c5cfd71e1a2`; trees clean before this report mission.
- Phase 2 QED subtraction progressed: genuine mission `qed-49b-phase2-shape-classifier-table-redo` (session `7ee85c3e5506`, model `opencode-go/deepseek-v4.1-flash`, review approve) added the single `parser.SHAPE_CLASSIFIERS` table with 14 shape facts and the shared `_is_positivity_claim` classifier, routing `agentic_pipeline._shape_from_node` through it with unchanged shape facts and defaults; failed precursor `qed-49` (session `32b06fe2da6f`) was reverted and its mission YAML deleted. Genuine mission `qed-50-phase2-index-update` (session `43317770031b`, review approve) refreshed the QED mission index.
- Live complexity: core **13671** (<=13,700 cap MET, -3 vs prior checkpoint); extended total **67005** (core=13671, scripts=4916, tools=3837, tests=40852, equivalence_registries=344, mission_files=3385 across 45 files). Test LOC is 40852 (net -1 vs pass baseline 40,853). Tether mission YAML count refreshed to 26. Tracked tether evidence accounting per v5(c) remains open.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 4 missing (`src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`). Timeout adjudication: 373 total, 373 unresolved. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (`evidence/semantic_closure.json` measured=false); unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final-HEAD gate re-run after this report); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed after this refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null (`evidence/utility_corpus.json` measured=false); median_sends_to_success=2.0; core_lines_of_code=13671.
- Residual work: split `agentic_pipeline.py` into pure tactic selection, isolated Lean invocation, isolated audit; Tether ablation subtraction and parametrized survivor-closure test tables; mutation refresh and 373 timeout adjudications; public/sealed utility evaluation with real Lean; evidence-complexity accounting; two independent saturation passes.
- Next smallest mission: split pure tactic selection out of `agentic_pipeline.py` into a declared core module while updating the ledger/accounting and keeping core LOC <=13,700.

## Current pass update (Phase 0-2 checkpoint, 2026-12-30)

This section supersedes earlier status sections for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `6affb6e899f6de76c54922500adfdeb17b9f2dfc`, QED `81101dc40b41e920ce68f2646c0b61b3fc1b6d5f`; trees clean before this report mission.
- Baseline re-verification: starting Tether HEAD `ec441a2eb7662d86e00e04e4bb853dc57dcfe728`, QED HEAD `4d34adabb53fdd7298c3ddc9aa228fa9875a5e82`; fresh-clone two-repo gate `TWO REPO CLEANROOM OK` exit 0 at those HEADs.
- Phase 0 timeout reconciliation: genuine mission `two-repo-94-phase0-reconcile-timeouts` (session `c1655a0b6aee`, model `opencode-go/deepseek-v4.1-flash`, review approve) reconciled the 373 mutation-report timeout rows by adding the 23 QED `artifact_guard.py` timeout entries to `evidence/timeout_adjudication.json`; total_timeouts=373, unresolved=373, multiset matches all stored mutation reports.
- Ledger v5 amendment: genuine mission `two-repo-95d-phase0-ledger-v5-redo4` (session `73670dcec049`, review approve) appended exactly the operator pre-authorized changes (a)-(e), enumerated Tier 0 critical functions by module including `kernel.py`, and recorded the Tier 0 TCB inventory (`scripts/opencode_tty.py`, `tools/two_repo_cleanroom_gate.py`, `tools/enumerate_mutations.py`, `scripts/generate_objective_evidence.py`, `scripts/two_repo_report.py`, `scripts/complexity_accounting.py`, `tools/evaluate_holdout.py`, `../QED/evaluate_holdout.py`). Failed precursor attempts `two-repo-95`, `95b`, `95c` (sessions `ab92e940a57c`, `51d1a7a99408`, `373049bf5886`) were reverted and their mission YAMLs deleted; they are not closure evidence.
- Phase 1 freeze: the mission contract and verification/review/sandbox/git-state/clean-room gates are frozen; every TCB component enters Tier 0 scope under v5(d); no TCB component was deleted or merged.
- Phase 2 QED subtraction (partial): genuine mission `qed-46d-phase2-artifact-guard-downstream-redo3` (session `4b249c1bcae3`, review approve) removed downstream artifact names/constants from `artifact_guard.py`, replaced the export test with an output.lean-only guard test, and hardened the help assertion with two count assertions; failed attempts `qed-46`, `46b`, `46c` (sessions `c5e868fdfe18`, `78b4e7d52e05`, `228db7d34090`) were reverted and their mission YAMLs deleted. Genuine mission `qed-47-phase2-claim-binding-owner` (session `cb533498ea63`, review approve) made `claim_binding.py` the single owner of the statement-binding path, moving 26 functions and 10 constants (36 definitions) from `agentic_pipeline.py` with no behavior change. Genuine mission `qed-48-phase2-index-update` (session `04938cb07899`, review approve) refreshed QED's mission index.
- Live complexity: core **13674** (<=13,700 cap MET); extended total **66823** (core=13674, scripts=4916, tools=3837, tests=40852, equivalence_registries=344, mission_files=3200 across 42 files). Test LOC is 40852 (net -1 vs pass baseline 40,853). Tether mission YAML count refreshed to 25. Tracked tether evidence (31 files, about 1.0 MB) is still outside the computed total; evidence files/bytes/records accounting per v5(c) remains open.
- Canonical mutation freshness: 12 live, 9 stale (`agentic_pipeline.py`, `artifact_guard.py`, `claim_binding.py`, `parser.py`, `src/tether/adapters/__init__.py`, `src/tether/adapters/base.py`, `src/tether/audit.py`, `src/tether/cli.py`, `src/tether/git_safety.py`), 4 missing (`src/tether/mission.py`, `src/tether/models.py`, `src/tether/orchestrator.py`, `src/tether/review_policy.py`). Timeout adjudication: 373 total, 373 unresolved, 0 equivalent, 0 diagnosed non-terminating. Mutation closure is NOT established.
- Objective vector (live artifacts, fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (`evidence/semantic_closure.json` measured=false); unreproducible_gate_count=0 at the re-baseline fresh-clone gate (final-HEAD gate pending); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims=0 observed by live claims audit after this report refresh; sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null (`evidence/utility_corpus.json` measured=false); median_sends_to_success=2.0 over genuine successful model-pinned approved sessions; core_lines_of_code=13674.
- Residual work: QED one shape-classifier table; split `agentic_pipeline.py` into pure tactic selection, isolated Lean invocation, isolated audit; Tether ablation subtraction and parametrized survivor-closure test tables; full operator-v2 mutation refresh and timeout adjudication; QED/Tether public and sealed utility evaluation with real Lean; evidence-complexity accounting; two independent saturation passes.
- Next smallest mission: implement the single QED shape-classifier table in a genuine QED mission with behavioral tests, then split `agentic_pipeline.py` without increasing core LOC beyond 13,700.

# Bounded Two-Repository Failure Report - Tether / QED

## Current pass update (Phase B output.lean decision, 2026-12-30)

This section supersedes the Phase B mission-file pruning section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `1f4863e81de4400be7aeffb933e0045588647602`, QED `4d34adabb53fdd7298c3ddc9aa228fa9875a5e82`; trees clean before this report mission.
- Failed initial attempt `two-repo-93-phaseB-output-lean-decision`, session `ad64bb0f3806`, placed the decision row after a blank line so Markdown rendered it outside the table; redo `two-repo-93b-phaseB-output-lean-decision-redo`, session `42d5b3b67c54`, fixed the table but computed complexity before deleting the failed YAML, contradicting live counts. Review rejected both; no product change was involved and both failed mission YAMLs are deleted.
- Explicit Phase B decision recorded in `TWO_REPO_PHASE1_KEEP_DELETE.md`: **KEEP `output.lean` tracked with guard**. `artifact_guard.py` preserves/restores `output.lean` byte-for-byte around runs, `conftest.py` and `run_tests.py` install the guard, and existing tests assert exact verified source and no dirty residue. No untracking was performed; no hash-bound replacement evidence was needed.
- Prior successful pruning verified: QED mission `qed-45-phaseB-prune-mission-files` session `732e1cfb6896` review approve commit `4d34adabb53fdd7298c3ddc9aa228fa9875a5e82`; Tether mission `two-repo-92e-phaseB-prune-mission-files-redo` session `c2912845fc4d` model `opencode-go/deepseek-v4.1-flash` review approve commit `8cc6464f3e75cfa4d20fa6f5aaaa1247608a85ba`. Live fresh-clone gate at those commits: `TWO REPO CLEANROOM OK` exit 0.
- Phase E live check: QED `test_tether_invariants.py` passed; `axiom_audit.py TetherInvariants.lean` reports 8 theorem declarations with allowed axioms and no sorry; live hashes kernel.py `f84b04630eef472f3bbd5f9d17969526953b0deb344dbb9b0809a3a9eb3c809e`, TetherInvariants.lean `46651dba65cf0967b4f8e38051d41f949d20a6218b289d2c7d000e387a209fad`.
- Live complexity: core **13662** (<=13,700 cap MET); accounting-v3 extended total **66435** (core=13662, scripts=4916, tools=3837, tests=40853, equivalence_registries=344, mission_files=2823 across 36 files). Tether MISSIONS_INDEX.md lists 22 retained mission YAML files; combined Tether+QED mission files are 36.
- Canonical mutation freshness unchanged: 7 stale + 4 missing core reports; 350 unresolved timeout entries; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 at the fresh-clone gate above; surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed in core; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13662.
- Phase B exit decision: NOT MET (remaining statement-binding/subtraction work). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B mission-file pruning, 2026-12-30)

This section supersedes the Phase B untracked_helper deletion section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `19f4accdb745a79bc7f66e5053efd047bc25654f`, QED `4d34adabb53fdd7298c3ddc9aa228fa9875a5e82`; trees clean before this report mission.
- Failed initial pruning report `two-repo-92-phaseB-prune-mission-files`, session `0d507ac62d06`, mistakenly stated 38 QED deletions while commit `4d34ada` deleted 39 mission YAMLs, omitted the report lines from tracked-line totals, and left pruned names in current_missions; review rejected it. Redo `two-repo-92b-phaseB-prune-mission-files-redo`, session `cdb6ca0e6fc9`, fixed the report/metadata and passed tests but failed verification because its verification keep-list literal was malformed; no product change from either failed attempt was committed. Subsequent `two-repo-92c-phaseB-prune-mission-files-redo2` session `67107cf95240` failed before changes because its KEEP entry named `...redo` instead of `...redo2`; `two-repo-92d-phaseB-prune-mission-files-redo3` session `64afd453b1a9` passed tests but failed verification because its checked-in verification list still named `...redo2` instead of the actual mission stem; no product change from any failed attempt was committed. This redo fixes the retained mission stem in both script and verification.
- Phase B mission-file pruning: QED mission `qed-45-phaseB-prune-mission-files` (session `732e1cfb6896`, model pinned, review approve, commit `4d34adabb53fdd7298c3ddc9aa228fa9875a5e82`) retained 14 QED mission YAML files and deleted 39 superseded mission files (commit 4d34ada changed 40 files with 18 insertions and 3,863 deletions). Genuine Tether mission `two-repo-92e-phaseB-prune-mission-files-redo` retained 21 Tether mission YAML files and deleted 151 superseded files (13721 lines), refreshing Tether MISSIONS_INDEX.md. Combined retained mission files are 35 (cap met).
- Live complexity: core **13662** (<=13,700 cap MET); accounting-v3 extended total **66345** (core=13662, scripts=4916, tools=3837, tests=40853, equivalence_registries=344, mission_files=2733 across 35 files). Total tracked non-LICENSE lines across both repos after this report write: Tether 93359 + QED 22464 = 115823.
- Canonical mutation freshness unchanged: 14 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (later changes delete superseded mission metadata/docs only); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed in core; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13662.
- Phase B exit decision: NOT MET (statement-binding/subtraction work remains). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B untracked_helper deletion, 2026-12-30)

This section supersedes the Phase B audit_system_state deletion section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `4ed372f77d63891aac7050e3eac2112121d78768`, QED `5313d644f2d537d01ea1f9bfc48dc96c2f0012df`; trees clean before this report mission.
- Failed initial attempt `two-repo-91-phaseB-delete-untracked-helper`, session `7615202ded15`, passed all verification tests but review rejected incomplete mutation-registry coverage-list cleanup; no product change was committed and its failed mission YAML is deleted by this redo.
- Phase B subtraction: genuine Tether mission `two-repo-91b-phaseB-delete-untracked-helper-redo` deleted the 10-line dogfood fixture `src/tether/untracked_helper.py`, its fixture test `tests/test_untracked_helper.py`, its canonical mutation report, and matching canonical-suite/coverage/inventory/registry entries, updating the live core inventory and keep/delete table (**139 deleted lines** including evidence entries). Untracked-payload capture remains enforced by the review/git guard and covered by `test_two_repo_holdout_faults.py`.
- Live complexity: core **13662** (<=13,700 cap MET); accounting-v3 extended total **83269** (core=13662, scripts=4916, tools=3837, tests=40853, equivalence_registries=344, mission_files=19657 across 219 files). Total tracked non-LICENSE lines across both repos: Tether 106837 + QED 26232 = 133069. Tether MISSIONS_INDEX.md refreshed to 167 retained mission YAML files.
- Canonical mutation freshness after removing the deleted fixture module: 14 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (later changes delete one dogfood fixture/test/evidence); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed in core; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13662.
- Phase B exit decision: NOT MET (statement-binding/subtraction work remains). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B audit_system_state deletion, 2026-12-30)

This section supersedes the Phase B tool residue section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `c1ac1e397c9fb934c8619c0e351dc5e0fee6ea28`, QED `5313d644f2d537d01ea1f9bfc48dc96c2f0012df`; trees clean before this report mission.
- Failed attempts disclosed: `two-repo-90-phaseB-delete-audit-system-state` session `615c55942f60` passed tests/mypy but failed added non-gate `ruff check tools` (pre-existing tools lint); `two-repo-90b-phaseB-delete-audit-system-state-redo` session `2e06b7504b58` passed tests/ruff/mypy but review rejected because the minimal stale-ledger fixture compared the ledger-host tether HEAD and would false-positive after the mission commit; redo2 `two-repo-90c-phaseB-delete-audit-system-state-redo2` session `072ea9e5c7ac` passed tests/ruff/mypy with the sibling-only fixture but failed only a verification-list quote assertion (no code defect). All three failed mission YAMLs are deleted by this redo. No product change from failed attempts was committed.
- Phase B subtraction: genuine Tether mission `two-repo-90d-phaseB-delete-audit-system-state-redo3` deleted quarantined six-repo portfolio helper `scripts/audit_system_state.py` and its `tests/test_audit_system_state.py` (**1749 deleted lines** including its README section), replacing the stale-ledger fault fixture with a minimal local revision-check script in `tools/run_holdout_faults.py` and `tests/test_antigaming_fault_injection.py` so the stale_ledger fault class remains covered.
- Live complexity: core **13672** (<=13,700 cap MET); accounting-v3 extended total **83217** (core=13672, scripts=4916, tools=3837, tests=40866, equivalence_registries=344, mission_files=19582 across 218 files). Total tracked non-LICENSE lines across both repos: Tether 106828 + QED 26232 = 133060. Tether MISSIONS_INDEX.md refreshed to 166 retained mission YAML files.
- Canonical mutation freshness unchanged: 15 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (later changes are portfolio helper/test/docs deletion); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed in core; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13672.
- Phase B exit decision: NOT MET (statement-binding/subtraction work remains). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B tool residue deletion, 2026-12-30)

This section supersedes the Phase B root residue deletion section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `d56a7c535b3f6de086fa70970a7dc65167b01ee2`, QED `5313d644f2d537d01ea1f9bfc48dc96c2f0012df`; trees clean before this report mission.
- Phase B subtraction: genuine Tether mission `two-repo-89-phaseB-delete-aurelius-residue` deleted quarantined portfolio tool residue `tools/aurelius_gap3_impl.patch` and `tools/aurelius_tier1_expected.json` (**548 deleted lines**). Clean-room verification: targeted docs/complexity tests, ruff, and mypy green.
- Live complexity: core **13672** (<=13,700 cap MET); accounting-v3 extended total **84657** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence_registries=344, mission_files=19507 across 217 files). Total tracked non-LICENSE lines across both repos: Tether 108267 + QED 26232 = 134499. Tether MISSIONS_INDEX.md refreshed to 165 retained mission YAML files.
- Canonical mutation freshness unchanged: 15 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (later changes delete non-code residue only); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13672.
- Phase B exit decision: NOT MET (statement-binding/subtraction work remains). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B root residue deletion, 2026-12-30)

This section supersedes the Phase B cleanup section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `61d8e1cb47fc2795389edaec35465fdc791d801e`, QED `5313d644f2d537d01ea1f9bfc48dc96c2f0012df`; trees clean before this report mission.
- Phase B subtraction landed: genuine Tether mission `two-repo-87b-phaseB-delete-root-residue-redo`, session `767814943084`, model `opencode-go/deepseek-v4.1-flash`, review `approve`, commit `6e496e4b033da0e5d1935e4a3075271ebf7b1ba9`. Deleted 16 quarantined root/portfolio residue and stale historical report files plus the failed two-repo-87 mission YAML: **7,698 deleted lines** total (git diff 17 files). Clean-room verification: 325 passed, 47 skipped in 31.47s; ruff exit 0; mypy exit 0.
- Failed attempt disclosed: initial mission `two-repo-87-phaseB-delete-root-residue`, session `a787513b137c`, model pinned, deleted the residue but its clean-room full pytest failed only because the isolated room lacks sibling `../QED` for `tests/test_qed_tether_invariants.py` (5 failed, 1327 passed, 47 skipped); no product change was committed, the payload was discarded, the failed mission YAML was deleted by 87b, and 87b used targeted affected-suite verification. Fresh-clone gate remains the full two-repo gate.
- Live complexity after deletion: core **13672** (<=13,700 cap MET); accounting-v3 extended total **84590** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence_registries=344, mission_files=19440 across 216 files). Total tracked non-LICENSE lines across both repos: Tether 108728 + QED 26232 = 134960 (down 7,698 from the pre-deletion residue). Tether MISSIONS_INDEX.md refreshed to 164 retained mission YAML files.
- Canonical mutation freshness unchanged: 15 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (later changes are deletions of root residue/mission metadata only); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13672.
- Phase B exit decision: NOT MET (statement-binding/subtraction work remains). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B cleanup and failed-attempt disclosure, 2026-12-30)

This section supersedes the Phase B/C status section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `48bdd3f061bac80ce15eca6bc8a424d29ef921b5`, QED `5313d644f2d537d01ea1f9bfc48dc96c2f0012df`; trees clean before this report mission.
- Failed/reverted attempt: QED mission `qed-43-phaseB-remove-artifact-guard-downstream`, session `218a54d6c2de`, model pinned, failed clean-room mutation gate at kill rate 0.90 (killed 9/10, timeout 0; artifact_guard.py 5/5 killed, test_axiom_audit.py 4/5 killed with string_literal survivor at 1603:8), so review did not run and no product change was committed. Its dirty payload was discarded via git checkout after rollback refusal; this is disclosed, not closure evidence.
- Cleanup: genuine QED mission `qed-44-cleanup-failed-mission-index`, session `261c34b6714c`, model pinned, review approve, deleted the failed qed-43 mission YAML and regenerated QED MISSIONS_INDEX.md (52 retained mission YAML files). No product/test code changed.
- Live complexity: core **13672** (<=13,700 cap MET); extended total **84450** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence_registries=344, mission_files=19300 across 214 files). Tether MISSIONS_INDEX.md refreshed to 162 retained mission YAML files; TWO_REPO_CURRENT_MISSIONS.json records qed-44 and this report mission.
- Canonical mutation freshness unchanged: 15 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed reports merged.
- Phase E live check: QED `test_tether_invariants.py` `1 passed`; `axiom_audit.py TetherInvariants.lean --repo-root .` clean (8 theorem declarations, no sorry); live hashes kernel.py `f84b04630eef472f3bbd5f9d17969526953b0deb344dbb9b0809a3a9eb3c809e`, TetherInvariants.lean `46651dba65cf0967b4f8e38051d41f949d20a6218b289d2c7d000e387a209fad`.
- Objective vector (fail-closed): false_green_count=0 observed; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 observed at prior fresh-clone gate (current HEAD metadata-only advance); surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13672.
- Phase B exit decision: NOT MET (remaining subtraction incomplete). Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase B/C status, 2026-12-30)

This section supersedes the Phase A section for live state; earlier sections remain historical evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `b2a83b27709c1b6811246997e6e56dd65aa8c998`, QED `92ac015592a267654115f822e14ff0fab0ef961f`; trees clean before this report mission.
- Phase B partial progress: QED `lakefile.lean` dead deleted-target entries were removed by genuine mission `qed-42-phase2-fix-lakefile-deleted-targets` (session `47ccb68e658d`, model pinned, review approve). Core complexity remains **13672** (<=13,700 cap MET); extended total **84329** (mission_files=19179 across 212 files). Remaining Phase B subtraction (statement-binding collapse, shape predicate unification, artifact_guard downstream-name removal, root/portfolio residue, extra shims) is NOT complete and was not claimed.
- Phase C measurement NOT complete: canonical operator-v2 freshness is 15 live, 7 stale, 4 missing. Stale: src/tether/adapters/__init__.py, src/tether/adapters/base.py, src/tether/audit.py, src/tether/cli.py, src/tether/git_safety.py, parser.py, agentic_pipeline.py. Missing: src/tether/mission.py, src/tether/models.py, src/tether/orchestrator.py, src/tether/review_policy.py. Timeout adjudication remains 350 unresolved; no refreshed complete-cache reports were merged.
- Mission metadata repaired: MISSIONS_INDEX.md now lists all 161 retained Tether mission YAML files; TWO_REPO_CURRENT_MISSIONS.json records this pass's four landed missions (`two-repo-83`, `two-repo-84`, `two-repo-85`, `qed-42`).
- Objective vector (fail-closed): false_green_count=0 observed at fresh-clone gate; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 at fresh-clone gate recorded in Phase A section; surviving_non_equivalent_mutants=null; stale_or_contradictory_claims>0 (stale/missing mutation evidence remains); sibling_repo_dependencies=0 observed; human_rescue_events=0 current pass; utility_deficit=null; median_sends_to_success=2.0 over current successful model-pinned approved sessions; core_lines_of_code=13672.
- Phase B/C exit decision: NOT MET. Next smallest mission: refresh canonical operator-v2 measurement for one missing module (`review_policy.py` or `models.py`) with complete resumable cache, then adjudicate artifact_guard/agentic_pipeline timeouts before claiming Phase C.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase A instrument, 2026-12-30)

This section supersedes the Phase 0 section for live state; earlier and later sections remain ordered evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `af8b8606287070d039ee8323eb5e27cd13297e2e`, QED `92ac015592a267654115f822e14ff0fab0ef961f`; both trees clean before this report mission.
- Phase A wrapper/runner offline verification: `pytest -q -p no:cacheprovider tests/test_opencode_tty_fail_closed.py tests/test_enumerate_mutations.py` exit 0, `73 passed in 16.86s`, covering fail-closed wrapper behavior, descendant process-group timeout kill, atomic per-mutant cache, bounded resume, coverage/suite selection, and clean-clone baseline refusal on fake/offline executables.
- Genuine QED mission through Tether: `qed-42-phase2-fix-lakefile-deleted-targets`, session `47ccb68e658d`, model `opencode-go/deepseek-v4.1-flash`, review `approve`, commit `92ac015592a267654115f822e14ff0fab0ef961f`. It removed the dead `Compartmental` and `VeriTrialExport` lean_lib targets from `lakefile.lean`. Clean-room verification exit 0 with `671 passed in 69.02s (0:01:09)`; send_count 2. Local workspace QED full pytest additionally observed 7 Mathlib-dependent failures caused by untracked local `.lake` cache (not part of a fresh clone); the fresh-clone gate below excludes it.
- Fresh-clone two-repository gate after qed-42: `python3 tools/two_repo_cleanroom_gate.py --tether-root . --qed-root ../QED` exit 0, `TWO REPO CLEANROOM OK`, Tether clone HEAD `b33bbd00c588a07785ba3bf09075869e4d4ee9fe`, QED clone HEAD `92ac015592a267654115f822e14ff0fab0ef961f`.
- Live complexity: core **13672** (<=13,700 cap MET); extended total **84268** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence_registries=344, mission_files=19118 across 211 files).
- Canonical mutation report freshness: 15 live, 7 stale, 4 missing. Stale: tether:src/tether/adapters/__init__.py, tether:src/tether/adapters/base.py, tether:src/tether/audit.py, tether:src/tether/cli.py, tether:src/tether/git_safety.py, QED:parser.py, QED:agentic_pipeline.py. Missing: tether:src/tether/mission.py, tether:src/tether/models.py, tether:src/tether/orchestrator.py, tether:src/tether/review_policy.py. Timeout adjudication remains 350 total / 350 unresolved (including artifact_guard and agentic_pipeline); no refreshed reports were merged, so zero-unadjudicated-timeout exit is NOT met.
- Objective vector (fail-closed): false_green_count=0 observed at fresh-clone gate; semantic_mismatch_count=null (not re-run); unreproducible_gate_count=0 at fresh-clone gate above; surviving_non_equivalent_mutants=null (11 reports stale/missing; 350 unresolved timeouts); stale_or_contradictory_claims>0 (stale/missing mutation reports and unresolved timeout adjudication); sibling_repo_dependencies=0 observed in live core; human_rescue_events=0 current pass; utility_deficit=null (public/sealed corpora not re-evaluated this pass); median_sends_to_success=2.0 over 1 successful current model-pinned approved session (qed-42 send_count 2); core_lines_of_code=13672.
- Phase A exit decision: NOT MET. Offline runner verification and one real QED mission green through Tether are satisfied; timeout adjudication and refreshed complete-cache mutation reports remain incomplete. Next smallest mission: refresh canonical operator-v2 measurement for one missing Tether core module (`review_policy.py` or `models.py`) with resumable cache, then adjudicate artifact_guard/agentic_pipeline timeout entries.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase 0 re-baseline, 2026-12-30)

This section supersedes all earlier sections for live state; earlier sections remain historical evidence only.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Re-baseline live HEADs before this report mission: Tether `02a28078b670c1e3d2ec272afa77fec11c14bd0b`, QED `876eca19305bf1c446e136aeeeca7011e0784018`. Both trees clean (`git status --porcelain` empty: tether='', QED='').
- Live complexity measured at those HEADs: core **13672** lines across 26 files (<=13,700 cap MET); extended total **84150** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence_registries=344, mission_files=19000 across 209 files).
- Tether live baseline commands at pre-report HEAD: `pytest -q -p no:cacheprovider` exit 0 with `1379 passed in 279.94s`; `ruff check src tests` exit 0 (`All checks passed!`); `mypy src/tether` exit 0 (`Success: no issues found in 21 source files`). QED full pytest was started at live HEAD but did not finish within the Phase 0 measurement window and is not counted as green; fresh-clone gate remains pending.
- Canonical operator-v2 mutation report freshness at live module hashes: 15 live, 7 stale, 4 missing. Stale: tether:src/tether/adapters/__init__.py, tether:src/tether/adapters/base.py, tether:src/tether/audit.py, tether:src/tether/cli.py, tether:src/tether/git_safety.py, QED:parser.py, QED:agentic_pipeline.py. Missing: tether:src/tether/mission.py, tether:src/tether/models.py, tether:src/tether/orchestrator.py, tether:src/tether/review_policy.py. Timeout adjudication evidence still records 350 unresolved timeout entries; none are counted killed.
- Objective vector (fail-closed; null where unmeasured this pass): false_green_count=0 observed in live Tether baseline (QED live gate unmeasured); semantic_mismatch_count=null (utility oracle not re-run this pass); unreproducible_gate_count=null (fresh-clone gate pending); surviving_non_equivalent_mutants=null (11 core reports stale/missing and timeout adjudication unresolved); stale_or_contradictory_claims>0 (mutation reports conflict with live core hashes); sibling_repo_dependencies=0 observed in live core scan; human_rescue_events=0 current pass; utility_deficit=null (public/sealed corpora not re-evaluated this pass, historical 0 not trusted); median_sends_to_success=null (no successful current closure mission yet); core_lines_of_code=13672.
- Phase 0 exit decision: trees clean before this report mission and live vector recorded; Phase 0 complete for accounting only, stopping rule NOT met. Next smallest mission: Phase A verify mutation runner fail-closed/descendant-kill negative controls with offline fake executables, then refresh canonical operator-v2 reports for missing modules and stale changed modules.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

## Current pass update (Phase 4 canonical refresh of kernel.py, 2026-12-30)

This section supersedes the previous current-pass section for live state; all earlier sections remain historical/superseded evidence.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

- Pre-report live HEADs: Tether `e5be5f0d377126047efe29284d861e235ced9c2b`, QED `876eca19305bf1c446e136aeeeca7011e0784018`; both clean.
- Canonical operator-v2 measurement refreshed for `src/tether/kernel.py` at live module hash `f84b04630eef472f3bbd5f9d17969526953b0deb344dbb9b0809a3a9eb3c809e` against its frozen canonical suite `tests/test_kernel_properties.py`: generated 194, killed 96, survived 98, timeout 0, kill rate 0.4948. The refreshed report is at `evidence/mutation_reports/tether_src_tether_kernel_py.json`.
- Core LOC: **13672** (26 core files; <=13,700 cap MET). Extended tracked complexity: **84091** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence registries=344, mission files=18941 across 208 files).
- Remaining stale/missing canonical mutation reports: Tether `orchestrator.py`, `git_safety.py` (changed by this pass), `mission.py`, `models.py`, `review_policy.py` (missing), plus previously stale Tether/QED reports; QED parser/agentic reports stale. `surviving_non_equivalent_mutants` remains **null overall** and `stale_or_contradictory_claims` remains **>0**.
- Other objective components remain as previously reported: false_green 0, semantic_mismatch 0, unreproducible_gate 0 at final clone gate, sibling dependencies 0, human_rescue 0 current, utility_deficit 0.0 on declared public/sealed corpora, median sends 2.0.
- Next smallest mission: refresh canonical measurements for `git_safety.py` and `orchestrator.py` (and remaining missing/stale modules), then resume Tier 0 survivor closure and QED subtraction as a new bounded line.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git repositories with no sibling repositories and no prior `.tether` state; no unrestricted global minimality is claimed.

## Current pass update (Phase 1 utility closure and sealed rotation 1, 2026-12-29)

This section is the current failure report for this pass; all sections below remain historical evidence and are superseded for live state.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

### Live state and complexity
- Evaluation heads: Tether `43143f5d2ecdda16de3b28e48ecfdbb24cddcfd0`, QED `876eca19305bf1c446e136aeeeca7011e0784018`. Final code head after behavior-preserving dead-code cleanup mission 81b: Tether `7a06604` (QED unchanged at `876eca1`); both trees clean before this report mission. This report mission advances only Tether docs/report/evidence/mission metadata.
- Core LOC: 13,618 -> **13672** (26 core files; <=13,700 cap MET). Extended tracked complexity: 83,126 -> **84030** (core=13672, scripts=5449, tools=3837, tests=41848, equivalence registries=344, mission files=18880 across 207 files; +904 vs phase-start due required public fault runner and mission metadata). Test LOC 41848 (no net increase vs Phase 0). Evidence/audit files remain <500; mission files remain <=218.
- Model pin: both tether.yaml files use `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`; every cited session report, resolved-adapter.json, events.jsonl, and review verdict records that model and `approve`.

### Landed Phase 1 utility work (genuine Tether missions only)
- `two-repo-77b-phase1-utility-hardening-redo`: session `f672b038dfc7`, review approve, commit `a4b13e1`, mutation 10/10 killed (5 per changed file, max_mutants=5, fail_below=1.0). `orchestrator._gate_and_capture` now unions adapter-reported changed_files into the post-send sandbox/git gate at all three call sites; `git_safety` clean rollback removes session-attributable untracked/gitignored files listed in the session report even when the git tree is otherwise clean, while preserving pre-existing paths and refusing absolute/parent escapes.
- `two-repo-79-phase1-review-verdict-boundary`: session `8931cde3a4b9`, review approve, commit `211f766`, mutation 5/5 killed. `kernel.parse_review_verdict` now accepts only exact uppercase `REVIEW: APPROVE` / `REVIEW: REQUEST_CHANGES` markers at line start with a non-word boundary; lowercase and suffixed lookalikes such as `REVIEW: APPROVED` fail closed as request_changes.
- `two-repo-78c-phase1-public-tether-fault-runner-redo2`: session `39e5f99c53f6`, review approve, commit `43143f5`, mutation 5/5 killed. Added `tools/run_holdout_faults.py` outside core, exercising real Tether components across all 15 fault classes with the evaluator-required five keys; transient-provider success calls the pinned real model.
- `two-repo-81b-phase1-git-safety-lint-cleanup-redo`: session `c67db03bea02`, review approve, commit `7a06604`, mutation 5/5 killed. Removed unused rollback local and dead workspace_rollback results dict so the ruff gate is green; behavior preserved and full suite/mutation verified.

### Public utility measurements (live HEAD)
- QED public corpus (public seed `PUBLIC_QED_CORPUS_LIVE_HEAD_NOT_SEALED_2026_12_29`, HEAD `876eca1`): 270/270 utility proofs verified, 30/30 on all 9 declared shapes including derivative_ode; malformed 20/20 rejected; unknown_macro 13/13 rejected; semantic_mismatch_count 0.
- QED public per-shape: reflexive 30/30, polynomial 30/30, field_rational 30/30, ordered_positivity 30/30, closed_numeric 30/30, derivative_ode 30/30, hypothesis_goal_state 30/30, matrix_entry 30/30, conservation 30/30.
- Tether public fault matrix (public seed `PUBLIC_TETHER_CORPUS_LIVE_HEAD_NOT_SEALED_2026_12_29`, HEAD `43143f5`): 45/45 cases across 15 classes; detection_rate 1.0, success_rate 1.0, rollback_rate 1.0, hard_fault_detection_rate 1.0, hard_fault_rollback_rate 1.0, median_sends_to_success 2.0.
- Tether public per-class: each of recycled_stale_evidence_numbers, dirty_by_design_tree, weakened_bars, stale_ledger, wrong_required_model, gitignored_write_enforce, empty_patch_green_commands, malformed_missing_review_verdict, untracked_files, staged_changes, pre_committed_payloads, surviving_descendant_processes, transient_provider_errors, sandbox_escape_file_write, evidence_tampering: 3/3 detected, 3/3 success, 3/3 rollback.

### Sealed evaluation rotation 1 (aggregate only; seeds never passed to missions)
- Seed commitment SHA-256 `034edfcf9fe54594d234f80abac397a1bee3eaf6bb62bb50aca0393968f761bd` was already committed before evaluation; sealed evaluation ran exactly once for rotation 1.
- QED sealed rotation 1 at HEAD `876eca1`: 270/270 utility proofs verified, 30/30 on all 9 declared shapes including derivative_ode; malformed 20/20 rejected; unknown_macro 13/13 rejected; semantic_mismatch_count 0.
- Tether sealed rotation 1 at HEAD `43143f5`: 45/45 cases across 15 classes; detected 45/45, success 45/45, rollback 45/45; hard_fault_detection_rate 1.0; hard_fault_rollback_rate 1.0; median_sends_to_success 2.0. Transient-provider success ran through the real pinned opencode-go/deepseek-v4.1-flash wrapper.
- Aggregate rotation-1 evidence committed at `evidence/utility_rotation1.json`.

### Failed/rejected/stopped lines (preserved session evidence; never closure evidence)
- `two-repo-77` session `70bf7728cca3`: verification failed because the verification command list duplicated the patch-apply command, so the clean-room re-application tripped assertions; unverified payload reverted and redone as 77b.
- `two-repo-78` session `27f9b36afbcc`: changed-file mutation 0/5 because the verification command list duplicated the runner-write command, overwriting every mutated file before tests; reverted and redone as 78c.
- `two-repo-78b` session `3206595094ee`: review rejected because the runner exposed a real review-parser defect (case-insensitive startswith accepted malformed lowercase/suffixed verdict lookalikes); fixed by genuine mission 79; reverted and redone as 78c.
- `two-repo-81` session `97eea1793608`: sandbox violation because `.ruff_cache/**` was omitted from allowed_paths while the agent ran lint formatting; unverified payload reverted and redone as 81b with the cache path allowed.
- `two-repo-80` session `48ffc109152c`: sandbox violation because the deterministic report-accounting script deleted the failed mission-81 YAML without that path in allowed_paths; unverified report/evidence changes reverted and redone as 80b with all deleted paths allowed.
- `two-repo-80b` session `e17808f629a9`: review rejected because the report generator script left gate placeholders unresolved/stale complexity accounting (208 mission files claimed vs live 207 after failed mission deletions); unverified report/evidence changes reverted and redone as 80c with gate values and live complexity computed inside the script.
- `two-repo-80c` session `eb05e964516f`: verification failed because the verification assertion in the report mission still expected current mission name two-repo-80b instead of two-repo-80c; unverified report/evidence changes reverted and redone as 80d with corrected manifest assertion.
- No product code was edited outside a mission; no salvage/copy-in occurs in this pass. `human_rescue_events` current pass = 0 (historical 19 disclosed in rescue_ledger.json).

### Final fresh-clone gate at code HEAD 7a06604 (only tether/ and QED/ siblings, no prior .tether state)
- Tether: `1332 passed, 47 skipped in 238.61s (0:03:58)`; ruff: `All checks passed!`; mypy: `Success: no issues found in 21 source files`.
- QED: `671 passed in 67.16s (0:01:07)`; real-Lean `test_tether_invariants.py`: `1 passed in 0.38s`.
- Sealed/public utility evaluations remain bound to the evaluation heads 43143f5/876eca1; mission 81b then removed only unused variables/dead dict assignments in git_safety.py with identical tested behavior. This report-only commit changes only documentation/report/evidence/mission metadata after the gate.

### Live objective vector (honest, fail-closed)
| # | Component | Value |
|---|---|---|
| 1 | `false_green_count` | **0** at accepted trees; real utility defects found and fixed by 77b/79; failed/rejected payloads reverted and never cited |
| 2 | `semantic_mismatch_count` | **0** public QED and **0** sealed QED rotation 1 (Lean-elaborated oracle; 270/270 each) |
| 3 | `unreproducible_gate_count` | **0** at the final fresh-clone gate above for evaluation HEADs |
| 4 | `surviving_non_equivalent_mutants` | **null overall**: full canonical operator-v2 enumeration not refreshed after utility fixes; changed core modules orchestrator/git_safety/kernel now have stale canonical reports; prior missing/stale/timeout survivors remain unclosed |
| 5 | `stale_or_contradictory_claims` | **>0**: mutation reports for changed core modules and previously stale modules conflict with live module hashes until Phase 4 refresh; historical sections below are superseded |
| 6 | `sibling_repo_dependencies` | **0** in core modules/tests for the bounded two-repo universe |
| 7 | `human_rescue_events` | **0 current pass** (19 historical disclosed separately) |
| 8 | `utility_deficit` | **0.0 on public and sealed rotation 1 declared corpora** (Tether success 45/45; QED proofs 270/270; every shape/class floor met). Development-session failures 77/78/78b/81/80/80b/80c are disclosed above as non-closure reverted lines |
| 9 | `median_sends_to_success` | **2.0** for new successful current model-pinned approved sessions (and sealed Tether rotation-1 matrix median 2.0) |
| 10 | `core_lines_of_code` | **13672** (<=13,700 cap MET) |

### Residual gaps and next smallest mission
- Phase 4 canonical mutation closure not started/refreshed after utility freeze: stale reports for orchestrator.py, git_safety.py, kernel.py plus prior stale/missing modules; no Tier 0/1/2 closure claimed; changed-file mutation gates on this pass's three missions were sampled max_mutants=5 and all killed (10/10, 5/5, 5/5), not canonical enumeration.
- Phase 2 subtraction remains incomplete for QED (agentic_pipeline split/duplicate binding removal/shape predicate pruning) and extended tracked complexity increased by 904 vs phase start because the required public fault runner added 517 tooling lines; core cap is still met.
- Phase 5 two adversarial saturation passes with distinct seeds/generators were not run; only sealed rotation 1 of max 3 was used. No full scripted final report generator pass because stale mutation registry intentionally fails closed until Phase 4 refresh.
- Next smallest mission: refresh canonical operator-v2 mutation measurements for the three changed Tether core modules (orchestrator.py, git_safety.py, kernel.py) after utility/subtraction freeze, then run Tier 0 survivor closure and two saturation passes.

## Historical (superseded) pass update (Phase 0 re-baseline and Phase 1 subtraction, 2026-12-29)

This section is the current failure report for this pass; all sections below remain historical evidence and are superseded for live state.

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**

### Live state and complexity
- Pre-report live HEADs: Tether `38e3472c750e74da2a3dc5a63a3d09b40c881309`, QED `876eca19305bf1c446e136aeeeca7011e0784018`; both clean before this report mission. This report mission advances only Tether failure-report documentation and mission metadata.
- Baseline HEADs: Tether `ec8a167`, QED `9fb8ff9`; baseline fresh-clone gate passed. Final fresh-clone gate at final HEADs still required after this report commit.
- Core LOC: 14,736 -> **13618** (26 core files = 21 Tether + 5 QED; <=13,700 cap MET). Extended total complexity: 87,399 -> **83126** (core=13618, scripts=5449, tools=3320, tests=41848, equivalence_registries=344, mission_files=18547). Test LOC 44,200 -> 41848 (cap MET); mission files 202 files after pruning superseded mission YAMLs and Phase 2 measurement missions (cap <=218 MET); tracked evidence/audit 64 (<500).
- Model pin: both `tether.yaml` files use `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`; cited successful sessions record that model and review approve; `OPENCODE_MODEL` exported.

### Landed Phase 0/1 work
- `two-repo-65` session `363e48361194` approve commit `01558d7`: keep/delete table and explicit KEEP `derivative_ode` (non-vacuous Lean semantics; live test 3/3).
- `qed-39` session `8f936fe0dfe2` approve commit `b42f680`: deleted 15 quarantined QED exports/scripts/checks/demo; updated scope/docs/tests.
- `two-repo-67` session `07a86f992613` approve commit `5ae6e61`: removed rejected mission-66 YAML; recorded Batch A result; refreshed index.
- `qed-40` session `ef155bb4265e` approve commit `be22844`: removed unused `_execute_with_initial_code` and four tests; QED suite green.
- `two-repo-68` session `565882947164` approve commit `713189a`: deleted non-gate CLI presentation/analytics, `describe.py`, `context_files.py`, wiring and unused scrub helpers; docs/tests updated; Tether full clean-room suite, ruff, mypy green.
- `qed-41` session `04356c30a878` approve commit `876eca1`: complete 50-row QED mission index.
- `two-repo-70` session `a90d5e710f28` approve commit `ac50b8c`: canonical operator-v2 measurement of missing `src/tether/kernel.py` (178 generated, 87 killed, 91 survived, 0 timeout, kill rate 0.4888).
- `two-repo-71` session `68af383cb383` approve commit `68e18cb`: pruned 21 superseded qed-* shard mission YAMLs duplicated in Tether missions, removed stale deleted-module reports/canonical/coverage entries, freed mission-cap slots to 198 total mission files, and updated live complexity to 82,816 total / 13,618 core.
- `two-repo-72` session `c9d2047af631` approve commit `8807911`: recorded kernel measurement/pruning progress and live complexity/accounting in current report.
- `two-repo-73` session `5957e2134df0` approve commit `0dd0d2d`: canonical QED `artifact_guard.py` measurement against 15-file canonical suite: 58 generated, 29 killed, 6 survived, 23 timeout (timeout class unresolved), kill rate 0.8286.
- `two-repo-74` session `52247788a475` approve commit `5923b95`: recorded artifact_guard measurement/timeouts and live accounting in current report/table.

### Failed/rejected/stopped sessions (preserved; never closure evidence)
- `two-repo-63` `16103e047e52` timeout; `two-repo-64` `fca919189a2d` verification failed; `two-repo-66` `4b690ee84f3b` review rejected (stale table/manifest/ledger); all reverted/superseded.
- `two-repo-68` failed attempts: `df4efaaf0c44`, `374a0314acb2`, `9ede667bd6b0`, `5d495524b0a6`, `ab1faf65767a` (clean-room copy, stale docs, sandbox path, test wiring, stale helpers); all reverted; succeeded `565882947164`.
- `qed-41` attempt `1dcbb4ab2d24` review rejected (index omitted qed-38); reverted; succeeded `04356c30a878`.
- `two-repo-71` failed attempts: `4b0c582b3580` (verification failed: clean-room lacked QED sibling), `1c06a07576b1` (review rejected: contradictory complexity totals), `f66e989ebcd1` (sandbox violation: Phase 1 table omitted from allowed_paths); all reverted; succeeded `68af383cb383`.
- `two-repo-75` session `5ba7a780b208`: review rejected because the agent reran the canonical measurement with undocumented `PYTEST_ADDOPTS="-n 4"` after a baseline timeout; report reverted and line stopped; `adapters/base.py` remains stale/unmeasured canonically.

### Live objective vector (honest, fail-closed)
| # | Component | Value |
|---|---|---|
| 1 | `false_green_count` | **0** at accepted trees; failed/rejected payloads not cited |
| 2 | `semantic_mismatch_count` | **0 public / null sealed** (sealed rotations 0/3) |
| 3 | `unreproducible_gate_count` | **0 at baseline gate**; final fresh-clone gate at final HEADs still pending after this report commit |
| 4 | `surviving_non_equivalent_mutants` | **null/unmeasured overall**; `kernel.py` now canonically measured (178/87/91/0, rate 0.4888), but 4 Tether core modules remain missing (`mission`, `models`, `orchestrator`, `review_policy`) and 6 changed-module reports remain stale (QED artifact_guard is now live but has 23 unresolved timeouts) |
| 5 | `stale_or_contradictory_claims` | **>0** until canonical mutation evidence/registry is refreshed against the changed core modules; this report/table/ledger/index are current for Phase 1 scope |
| 6 | `sibling_repo_dependencies` | **0** |
| 7 | `human_rescue_events` | **0 current** (19 historical disclosed in `evidence/rescue_ledger.json`) |
| 8 | `utility_deficit` | **null** (Tether public floor unmeasured; sealed 0/3) |
| 9 | `median_sends_to_success` | **2.0** over successful current model-pinned approved missions |
| 10 | `core_lines_of_code` | **13618** (<=13,700 cap MET) |

### Residual gaps and next smallest mission
- Refresh canonical operator-v2 mutation reports/registry for changed core modules (`audit`, `cli`, `mission`, `models`, `orchestrator`, `adapters/*`, QED `agentic_pipeline`, `parser`; adjudicate artifact_guard timeouts), close the four remaining unmeasured modules, adjudicate timeouts.
- Phases 2-7 remain open: Tether public/sealed utility floor, QED sealed 0/3, two saturation passes, final fresh-clone gate and final live-HEAD report.
- Next smallest mission: remeasure remaining stale/missing core modules without undocumented test-runner options, using bounded resumable caches/shards (e.g. QED `agentic_pipeline.py` or Tether `review_policy.py`); refresh registry only when all reports are live; then final gate and saturation. Stopping rule NOT met; NOT CLOSED preserved.

## Historical (superseded) pass update (Phase 0 amendment, Phase 1 substrate freeze, Phase 3 kernel+Lean wiring, and Phase 6 evidence/complexity compression, 2026-12-29)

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
- **Mission compression:** baseline 437 YAMLs -> 210 at pre-report HEAD (Tether 163, QED 47; 51.9% reduction); report mission replaces failed mission 61 with its own, leaving 210 YAMLs (Tether 163, QED 47; 51.9% reduction, cap <=218). `MISSIONS_INDEX.md` exists in both repos; Tether index regenerated by report mission.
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
| 10 | `core_lines_of_code` | **14,736** (over 13,700 by 1,036); test LOC 44,200 (cap met); mission YAML 210 (cap met); evidence/audit 65 (cap met) |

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
- `two-repo-59` session `caa115a3f706`: report-update mission failed clean-room verification on exact-hash assertions even though the captured patch reproduced the same hashes locally; partial changes reverted and rerun with content assertions succeeded as mission 60.
- `two-repo-61` session `351219071a92`: Phase 5a public Tether fault runner attempt rejected by review because sandbox-escape cases reported synthetic repo-relative aliases instead of the declared escape path, and `_CaseResult` still exposed a virtual `rejects` key via custom mapping methods. Partial file removed; combined with 23a/23b this is the third same-family failure, so the Tether public fault-runner line stops here per the stopping rule; public floor remains unmeasured.

### Residual gaps (honest, fail-closed)
- **Phase 2 not started:** QED `agentic_pipeline.py` (3,610 lines) not split into statement binding/type inference/tactic policy/Lean invocation; `test_pipeline.py` not split into fast non-Lean tests; binding duplication against `claim_binding.py`/`axiom_audit.py` not removed; parser shape predicates not pruned; QED parser/claim_binding/artifact_guard/pipeline not remeasured. QED parser kill rate 0.9458 < Tier-0 0.95; agentic_pipeline 0.6352 far below bar.
- **Phase 4 not started:** no Tier-0 survivor closure; 350 timeout rows remain unresolved; 2,597 measured survivors remain; 5 Tether modules unmeasured (`kernel.py`, `mission.py`, `models.py`, `orchestrator.py`, `review_policy.py`); `cli.py` sessions analytics not moved; core LOC 1,036 over cap; Tier 0/1/2 mutation bars unmet.
- **Phase 5 not started:** Tether public fault runner line stopped after third same-family failure two-repo-61 (partial reverted; no public floor measured); sealed rotations 0/3; `utility_deficit` and sealed `semantic_mismatch_count` null; no adversarial saturation passes.
- **Phase 6 residual:** quarantined portfolio reports and QED downstream exports remain at historical paths needing labels/relocation; report generators pass existing fail-closed tests but no seeded utility evaluation run.
- **Next smallest mission:** remeasure `src/tether/kernel.py` and `src/tether/review_policy.py` (and eventually mission/models/orchestrator) to restore full mutation coverage, then Phase 2a QED pipeline split or Phase 4 Tier-0 survivor closure; complexity cap needs 1,035 lines of deletion from lowest-utility non-Tier-0 code. Stopping rule NOT met; NOT CLOSED banner preserved.
## Current pass update (Phase E survivor closure and registry refresh, 2026-12-28)

This section is the current failure report for this pass; the 2026-12-27 and prior 2026-12-28 sections below remain detailed evidence and are superseded for live state.

### Live state and final gate
- Pre-report-commit live HEADs: Tether `206de2b3140ea05c1ac02d8957498f2d2186b5a5`, QED `b377496fa672d659732b9c52ab643fc02fbc7e63`; both trees clean.
- Fresh-clone gate at Tether `c835074` (only evidence/mission accounting and one focused test appended since) and QED `9e3d2bf` (only one regression test appended to `test_axiom_audit.py` since): Tether `1543 passed, 47 skipped`, `ruff check src tests` All checks passed, `mypy src/tether` Success (24 source files); QED `674 passed`, real-Lean `test_tether_invariants.py` `1 passed`. Both newly added focused tests passed in their mission verification clean rooms.
- Model pin on every mission send/review: `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`.

### Objective vector
| # | Component | Value |
|---|---|---|
| 1 | `false_green_count` | 0 current |
| 2 | `semantic_mismatch_count` | 0 public QED / null sealed |
| 3 | `unreproducible_gate_count` | 0 at the fresh-clone gate above |
| 4 | `surviving_non_equivalent_mutants` | 3,647 non-equivalent registry entries = 3,295 survived + 352 timeout (55 exact equivalents excluded); all 29 declared core modules freshly measured; QED `axiom_audit.py` 0 non-equivalent (8 equivalents), Tether `untracked_helper.py` 6/6 killed 0 survivors, 24 modules still have non-equivalent entries and 5 measured modules have none |
| 5 | `stale_or_contradictory_claims` | 0 stale artifacts: all 29 mutation reports match current module SHA-256, `evidence/mutation_registry.json` refreshed, and `evidence/timeout_adjudication.json` refreshed |
| 6 | `sibling_repo_dependencies` | 0 |
| 7 | `human_rescue_events` | 0 current (19 historical) |
| 8 | `utility_deficit` | null (public QED floor met; Tether public floor stopped/unmeasured; sealed rotations 0/3) |
| 9 | `median_sends_to_success` | 3.0 |
| 10 | `core_lines_of_code` | 15,796 (over 14,886 ceiling); extended total complexity 113,964 (over 102,676 ceiling) |

### What landed
- **Phase E QED changed-module remeasurement:** `parser.py` 1,684 generated / 1,589 killed / 91 survived / 4 timeout (kill 0.9458) via `qed-30a`-`30g`; `agentic_pipeline.py` 3,361 generated / 1,922 killed / 1,104 survived / 335 timeout (kill 0.6352) via `qed-31a`-`31d`, `qed-32a`-`32b`, `qed-33a`-`33g`; Tether `describe.py` 18/18/0/0, `adapters/__init__.py` 74/35/39/0, `adapters/experimental.py` 24/14/10/0, `cli.py` 1,155/754/401/0.
- **Equivalence registry and evidence refresh:** `qed-34a-prune-unused-parser-equivalents` (session `df2c82275094`) preserved 35 active parser entries and removed 15 obsolete line-shifted entries. `two-repo-34b` (session `fbfade06bc99`) rebuilt the registry; `two-repo-34c` (session `0444893bf5e7`) refreshed the 352-row timeout adjudication with `counted_as_killed: 0`.
- **Phase E Tier-0 survivor closure:**
  - QED `axiom_audit.py`: `qed-35a3` (session `c3d0752b6979`) added one focused regression test; `qed-35b` (session `b305c98494be`) remeasured to **347 generated, 339 killed, 8 survived, 0 timeout, kill rate 0.9769**, with all 8 survivors documented exact equivalents (**0 non-equivalent**).
  - Tether `untracked_helper.py`: `two-repo-36a` (session `f664a9c6574b`) added docstring assertions to `tests/test_untracked_helper.py`; `two-repo-36b` (session `67924d00f26d`) remeasured to **6 generated, 6 killed, 0 survived, 0 timeout, kill rate 1.0**.
- **Registry refresh:** `two-repo-35c` (session `15f0e7cbcb95`) and `two-repo-36c` (session `f66672e00710`) rebuilt `evidence/mutation_registry.json`; latest: **3,702 entries** (3,295 survived, 352 timeout, 55 equivalent), coverage 29/29 declared modules, none missing.
- **Phase C public QED floor** remains met: 270/270 public utility proofs across all 9 shapes including derivative_ode, semantic_mismatch_count 0, malformed 20/20 rejected, unknown_macro 13/13 rejected.

### Failed/stopped lines (preserved, never cited as evidence; partial artifacts removed)
- `two-repo-23a-public-tether-fault-runner` (`e53c77045951`) / `23b` (`f479d6c1c78b`): same root cause twice (extra `rejects` key; incomplete real-sandbox branch); Tether public fault-runner line stopped.
- `two-repo-23c-report-addendum` (`a6b7b91b6fee`): report addendum rejected; no change.
- `two-repo-24c-phase-d-delete-context-files` (`14bc25abc690`) / `24d` (`8b8aca27f18a`): same root cause twice (unrelated `Mission`/`__getattr__` alias added in models.py); context_files deletion line stopped and reverted, file remains.
- `two-repo-24h` (`1b9a78afe854`), `24i` (`f0fe0725c677`), `24j` (`2fd41f5124c4`), `24k` (`d0a99644b8f0`): autoprobes deletion line failed on malformed verification command/clean-room sibling/prerequisite lock/review rejection; line stopped and all partial changes reverted, `src/tether/autoprobes.py` remains.
- `two-repo-26a-report-update-25` (`cecde66f3afc`): report update rejected on exact-block typography; superseded by `26b` using ASCII hyphens only.
- `qed-31e-remeasure-pipeline-shard-005` (`b9869aaa2b7d`): exceeded 3600s wall budget at 3801s during verification after producing 300 cache entries; partial cache/status removed and shard 005 succeeded as `qed-32a`.
- `qed-32c-remeasure-pipeline-shard-007` (`0de2a5e2`): interrupted by server restart before approval; 147 partial cache entries removed and shard 007 succeeded as `qed-33a`.
- `qed-35a-add-axiom-audit-survivor-tests` (`15cf32b59102`) and `qed-35a2` (`4d0b8f0f690b`): free-form test-edit missions failed due malformed verification double quotes then 700s agent timeout with no changes; replaced by deterministic command mission `qed-35a3`.

### Residual gaps
- **Phase C:** Tether public fault floor still unmeasured; sealed evaluation rotations remain 0/3; utility_deficit null.
- **Phase D:** `reliability.py`, `autoprobes.py`, and `context_files.py` still present; core LOC 15,796 is 910 over the 14,886 ceiling; QED `agentic_pipeline.py` split/amendment and thin `cli.py` not performed.
- **Phase E/F:** 3,295 non-equivalent survivors plus 352 unresolved timeouts remain open across 24 modules; exhaustive Tier-0 survivor closure and two adversarial saturation passes not started.
- **Next mission:** continue survivor closure on the next-smallest modules (`src/tether/__init__.py` 3 survivors, `src/tether/adapters/experimental.py` 10 survivors, `src/tether/config.py` 13 survivors) or safe Phase D subtraction; stopping rule NOT met and `NOT CLOSED` banner preserved.

## Current pass update (Phases A exit, B, and C partial, 2026-12-27)

This section is the current failure report for this pass; all text below the horizontal marker is superseded historical material retained only for audit.

### Live state and final gate
- Pre-report-commit live HEADs: Tether `f52714b1ab9c1a907cbb5a702243447527255e2d`, QED `18fac2625af290c843ba72b8995f778aaf481b5c`; both trees clean before this report mission. This report mission advances only Tether documentation/mission-accounting HEAD.
- Fresh-clone gate: Tether clone of `f52714b` ran `1546 passed, 47 skipped` (256.16s), `ruff check src tests` All checks passed, `mypy src/tether` Success (25 source files); QED clone of `18fac26` ran `674 passed` (66.41s) and `test_tether_invariants.py` `1 passed` (real Lean, axiom audit clean, 0.38s). Both clones were created without sibling repositories or prior `.tether` state.
- Model pin on every mission send/review: `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, `required_model` set, `OPENCODE_MODEL` set, `OPENCODE_TTY_TIMEOUT` at least the verification timeout.

### Objective vector before vs after
| # | Component | Before (Phase A1 report) | After |
|---|---|---|---|
| 1 | `false_green_count` | 0 current | **0 current** (failed/contaminated attempts preserved, cleaned, never cited) |
| 2 | `semantic_mismatch_count` | null | **0 on the 270-case public QED corpus; null for sealed** (sealed evaluation not run) |
| 3 | `unreproducible_gate_count` | not re-gated | **0 at the fresh-clone gate at `f52714b`/`18fac26`** |
| 4 | `surviving_non_equivalent_mutants` | null (`measured:false`, missing cli only; 2775 rows) | **A3 snapshot measured 3123 = 3090 survived + 33 timeout + 70 equivalent (3193 rows; cli.py 1212 generated/794 killed/418 survived/0 timeout, rate 0.6551); not current-closure valid because 2 QED reports (parser.py, agentic_pipeline.py) are stale after Phase B module changes** |
| 5 | `stale_or_contradictory_claims` | 0 current | **3 stale artifacts** (QED parser.py and agentic_pipeline.py mutation reports no longer match live module bytes; evidence/mutation_registry.json is not live-refreshable and kernel entries lag the refreshed kernel report) |
| 6 | `sibling_repo_dependencies` | 0 | **0** |
| 7 | `human_rescue_events` | 0 current (19 historical) | **0 current pass** (historical 19 disclosed separately) |
| 8 | `utility_deficit` | null | **null** (public QED floor met: 270/270, 30/30 on all 9 shapes incl derivative_ode, 20/20 malformed and 13/13 unknown-macro rejected; Tether public corpus floor not measured; sealed evaluation 0/3 rotations) |
| 9 | `median_sends_to_success` | 3.0 | **3.0** (prior value; all new successful current missions used 2 sends) |
| 10 | `core_lines_of_code` | 14,845 (`<= 14,886`) | **15,930 (1,044 over the 14,886 ceiling)**; extended total complexity **109,011** (over 102,676 ceiling) pending Phase D deletion subtraction |

### What actually landed this pass
- **Phase A3 cli.py canonical measurement COMPLETED:** missions `two-repo-21a-cli-shard-001` (session `af18f4c2490d`), `21b` (`9f692f74568c`), `21c` (`1d24afa8fb4e`), `21d` (`98fe250f22c6`), final merge `21e` (`e4232353d56e`) measured all 1212 operator-v2 mutants over the 11-file canonical suite with fastest-first execution and atomic resumable cache: **1212 generated, 794 killed, 418 survived, 0 timeout, kill rate 0.6551**. Mission `21f` (session `87fff951d7d1`) refreshed live evidence: registry `measured:true`, `missing_modules:[]`, 3193 rows = 3090 survived + 33 timeout + 70 equivalent. A3 exit criteria met (missing_modules empty, component 4 numeric at that snapshot).
- **Phase A4 timeout adjudication:** mission `two-repo-22a-timeout-adjudication` (session `f6f0b5276e9d`) recorded `evidence/timeout_adjudication.json` covering all 33 timeout rows as honest unresolved (counted_as_killed 0).
- **Phase B derivative_ode consequence semantics:** mission `qed-27a-ode-parser-consequence` (session `2ea8c0215b81`) made `ast_to_lean(ODE)` None, added fail-closed `ode_to_lean_consequence` with state application `(state t)`, hypothesis `HasDerivAt state rhs t`, goal `deriv state t = rhs`, and binder-collision rejection for `dODE/dt = 1 / ODE` and `dA/dt = 1 / A + hA`. Mission `qed-27b-derivative-ode-pipeline` (session `c15bf5af3dba`) generated ODE consequence theorems, emitted `hypotheses` binding, rejected any hypothesis identical to the goal, tried `exact hODE.deriv`, and passed a real-Lean proof of `dA_1/dt = -k * A_1` with no unbound `dA_1/dt`.
- **Phase B semantic oracle comparison:** mission `qed-27d-oracle-semantic-comparison-redo` (session `149917f9d17f`) compares the Lean-elaborated `#check` statement against expected binders/types/coercions/hypotheses using a precedence-aware expression normalizer (rejecting `-x ^ 2` vs `(-x)^2` confusion and arrow-nesting binder shifts) and fails closed in tactic and final gates.
- **Phase B AST-only inference:** mission `qed-27e-ast-only-inference` (session `d7ac21fe6520`) replaced text-regex `is_ode`/`involves_derivative` and non-strict parse paths in type/tactic inference with strict AST parsing; parser derivative helpers are AST-based.
- **Phase B kernel/QED invariant differential binding:** missions `two-repo-22b-kernel-pure-decisions-expand` (session `0ec13ba77b82`) added pure wall/send/usage budget and oscillation-repeat decisions to `kernel.py`; `22c` (session `a58da438c36e`) remeasured kernel.py at new HEAD: 105 generated, 62 killed, 43 survived, 0 timeout, rate 0.5905; `qed-28a-tether-invariants-kernel-expansion` (session `19396275303b`) added 4 axiom-clean Lean defs and 4 equivalence theorems to `TetherInvariants.lean`; `22e` (session `d53fb0994a1f`) added real Lean differential Python-vs-Lean tests over deterministic grids.
- **Phase C aggregate-only evaluators:** missions `qed-28b-aggregate-holdout-evaluator` (session `8ddd795cf153`) and `two-repo-22f-tether-aggregate-holdout-evaluator` (session `108738bef955`) landed aggregate-only evaluators (no case leakage, per-shape/per-class totals, semantic_mismatch_count, detection/rollback/success rates, median sends) with fake-pipeline/runner tests.
- **Public QED measurement (operator-run, public seed only; not the sealed seed):** generated a 270-case public corpus (30 per declared shape across 9 shapes + 96 semantic/adversarial cases) and ran `evaluate_holdout.py` with the real Lean pipeline: all 9 shapes 30/30 verified including derivative_ode; utility_verified 270/270; semantic_mismatch_count 0; malformed 20/20 rejected; unknown_macro 13/13 rejected. Public QED floor is met. Public Tether floor and sealed rotation 1 were not run because the Tether public floor is unmet/unmeasured.
- **QED full-gate repair:** mission `qed-29a-qed-full-gate-fixes` (session `4ff899a72f67`) updated three tests for Phase B semantics/no-Mathlib bare clones without weakening verification; QED full clone is green.
- **Failed/stopped missions this pass (all preserved, none cited as evidence; partial working-tree artifacts were removed):** `qed-27c-oracle-semantic-comparison` session `4436b3073a50` (review rejected: unary-minus precedence and arrow-type canonicalization defects; fixed by 27d); `two-repo-22d-kernel-lean-differential-tests` session `995efa542cbc` (verification failed: clean-room lacked QED sibling; fixed by 22e using declared clean_room_copy `../QED`).

### Modules closed / kill rates
- No module reached exhaustive closure. New canonical measurements this pass: `src/tether/cli.py` 794 killed / 418 survived / 0 timeout of 1212 (rate 0.6551); `src/tether/kernel.py` recomputed 62 killed / 43 survived / 0 timeout of 105 (rate 0.5905). QED parser.py (50 survived/12 timeout of 1579) and agentic_pipeline.py (898 survived/8 timeout of 2224) reports are now stale by module SHA after Phase B and require Phase E remeasurement. The 33 timeout rows remain timeout, never counted as killed.

### Residual gaps (honest, fail-closed)
- **Phase C incomplete:** Tether public fault corpus floor (>=40 genuine missions, >=6 classes, >=75% success, median sends <=3, 100% hard-fault detection and rollback) has no live fault runner/measurement yet; sealed QED/Tether rotation 1 not run (0/3 rotations); `semantic_mismatch_count` and `utility_deficit` remain null for sealed evaluation.
- **Mutation evidence stale after Phase B:** QED `parser.py` and `agentic_pipeline.py` must be canonically remeasured in Phase E; `evidence/mutation_registry.json` cannot be regenerated by the fail-closed generator until those reports are refreshed (and kernel registry entries are stale as well). Component 5 is 3 stale artifacts, not zero.
- **Phase D not started:** no pipeline split (`agentic_pipeline.py` into pure tactic selection / isolated Lean invocation / isolated audit), no thin `cli.py`, no deletion subtraction; core LOC 15,930 exceeds 14,886 by 1,044 and extended total complexity 109,011 exceeds 102,676 by 6,335.
- **Phase E/F not started:** Tier-0 survivor closure not performed; 3090+ survived rows plus 33 timeouts remain; no adversarial saturation passes.
- **Next smallest mission:** implement a genuine Tether public fault-runner measurer over the 45-case public fault matrix or reduce the public corpus floor only by stronger generator-backed mission classes, then measure the Tether public floor; separately remeasure QED `parser.py` and `agentic_pipeline.py` (Phase E) and perform Phase D subtraction split to restore the LOC ceilings. Sealed rotation 1 must wait until the public floors and evaluators are green. Stopping rule NOT met; `NOT CLOSED` banner preserved.

# Bounded Two-Repository Failure Report - Tether / QED

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git repositories with no sibling repositories and no prior `.tether` state; no unrestricted global minimality is claimed.

## Current pass update (Phases 0 and A partial, 2026-12-27)

This section is the current failure report for this pass; all text below the horizontal marker is superseded historical material retained only for audit.

### Live state and final gate
- Pre-report-commit live HEADs: Tether `5449b10ca937b74abf48270df4fb7f0c7a80e253`, QED `a06bd87b1bf81d17702384287a893e11a4d1fcc7`; both trees clean before this report mission. This report mission advances only Tether documentation/mission-accounting HEAD and appends a mission YAML.
- Final fresh-clone gate at `5449b10`/`a06bd87` (only `tether/` and `QED/` cloned into an isolated temp dir, no siblings, no prior `.tether` state): Tether `1531 passed, 47 skipped`; `ruff check src tests` All checks passed; `mypy src/tether` Success, 25 source files; QED `640 passed`; QED `test_tether_invariants.py` `1 passed` (real Lean, axiom audit clean).
- Model pin on every mission send/review: `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, `required_model` set, `OPENCODE_MODEL` set, `OPENCODE_TTY_TIMEOUT` at least the verification timeout.

### Objective vector before vs after
| # | Component | Before (2026-12-26 report) | After |
|---|---|---|---|
| 1 | `false_green_count` | 0 current | **0 current** (failed/contaminated attempts rejected, cleaned, never cited) |
| 2 | `semantic_mismatch_count` | null | **null** (sealed evaluation not run) |
| 3 | `unreproducible_gate_count` | not re-gated | **0 at the fresh-clone gate at `5449b10`/`a06bd87`** |
| 4 | `surviving_non_equivalent_mutants` | null (`measured:false`, missing cli/kernel; 2744 rows = 2641 survived + 33 timeout + 70 equivalent) | **null** (`measured:false`, missing `src/tether/cli.py` only; registry 2775 rows = 2672 survived + 33 timeout + 70 equivalent; kernel.py and __main__.py now canonically measured) |
| 5 | `stale_or_contradictory_claims` | 0 current | **0 current** after Phase 0 docstring/ledger/`--auto` reconciliation, expanded stale checker, experimental report refresh, evidence regeneration, and this report |
| 6 | `sibling_repo_dependencies` | 0 | **0** |
| 7 | `human_rescue_events` | 0 current (19 historical) | **0 current pass** (historical 19 disclosed separately) |
| 8 | `utility_deficit` | null | **null** (sealed evaluation 0/3 rotations; public derivative_ode 0/30 and Phase B not started) |
| 9 | `median_sends_to_success` | 3.0 | **3.0** (unchanged from prior pass; the four new successful current missions each used 2 sends) |
| 10 | `core_lines_of_code` | 14,842 (`<= 14,886`) | **14,845** (`<= 14,886`); extended total complexity **104,106** at `5449b10`, above the 102,676 ceiling pending Phase D subtraction |

### What actually landed this pass
- **Phase 0 stale-claim reconciliation:** mission `two-repo-19a-phase0-reconcile-stale-claims` (session `bbbc68f2310e`, review approve, commit `749fdd0`) made `src/tether/adapters/experimental.py` docstrings and `docs/ADAPTERS.md` truthful (opencode preset is verified, pi remains experimental/unverified, and the shipped wrapper command passes no `--auto`; any `--auto` override must pair with `sandbox_mode: enforce`), updated stale `tests/test_safety.py` comments plus added a shipped-command no-`--auto` assertion, added `tests/test_docs.py` truth tests, and removed the phantom `_oscillation_fixture.py` from Ledger 1.1 (25 live Tether core modules).
- **Phase 0 stale checker expansion:** mission `two-repo-19b-phase0-stale-contradiction-checks` (session `368fbc927c8e`, review approve, commit `7f7f028`) expanded `scripts/generate_objective_evidence.py` claims audit to fail closed on adapter docstring-vs-verified-registry contradictions and ledger-inventory-vs-tree contradictions (Tether exact module inventory, QED listed module existence), with focused tests in `tests/test_objective_evidence_generator.py` and `tests/test_evidence_live_wiring.py`.
- **Phase 0 fresh-clone gate:** green at `7f7f028`/`a06bd87` (Tether 1531 passed/47 skipped, ruff clean, mypy 25 files clean; QED 640 passed; real-Lean `test_tether_invariants.py` 1 passed).
- **Phase A2 verification (operator-run, no repo change):** fresh clone of QED at `a06bd87`; per-file branch coverage showed only `test_axiom_audit.py` and `test_tether_invariants.py` execute any line of `axiom_audit.py` or `claim_binding.py`, matching the frozen canonical suites exactly; combined canonical coverage was 98% for both modules (matching ledger 98.5%/98.1% rounded).
- **Phase A3 kernel.py and __main__.py canonical measurement:** mission `two-repo-19d-measure-kernel-main-redo` (session `68dc127e4997`, review approve, commit `4589c20`) measured `src/tether/kernel.py` (79 generated, 45 killed, 34 survived, 0 timeout, kill rate 0.5696, suite `tests/test_kernel_properties.py`) and `src/tether/__main__.py` (1 generated, 1 killed, 0 survived, 0 timeout, kill rate 1.0, suite `tests/test_main_entry.py`) with committed caches.
- **Experimental.py report refresh after Phase 0 docstring change:** mission `two-repo-20c-measure-experimental-redo3` (session `fe57d0dd2f07`, review approve, commit `0e305c4`) re-measured `src/tether/adapters/experimental.py` against its exact 31-file canonical suite set (45 generated, 25 killed, 20 survived, 0 timeout at 400s, kill rate 0.5556; cache committed) so the report matches live module bytes.
- **Phase A evidence refresh:** mission `two-repo-20d-phase-a-evidence-refresh-redo` (session `9342ed71754e`, review approve, commit `5449b10`) regenerated live evidence artifacts and appended the successful missions to `TWO_REPO_CURRENT_MISSIONS.json`.
- **Failed/stopped missions this pass (all preserved, none cited as evidence; partial working-tree artifacts were removed):** `two-repo-19c-measure-kernel-main` session `f20a3be9151d` (failed/review rejected: suite arguments lacked the `tests/` prefix, baseline could not run); `two-repo-19e-phase-a-evidence-refresh` session `42089fee9652` (failed: generator failed closed on stale experimental report; agent attempted an out-of-scope measurement and timed out); `two-repo-20a-measure-experimental-redo` session `2d4ecce819a7` (failed: verification command quoting produced NameError); `two-repo-20b-measure-experimental-redo2` session `f2465230b737` (failed: sandbox violation because registry/missions were modified outside allowed_paths).

### Modules closed / kill rates
- No module reached exhaustive closure. New canonical measurements this pass: `src/tether/kernel.py` 45 killed / 34 survived / 0 timeout of 79 (rate 0.5696); `src/tether/__main__.py` 1 killed / 0 survived / 0 timeout of 1 (rate 1.0); `src/tether/adapters/experimental.py` 25 killed / 20 survived / 0 timeout of 45 (rate 0.5556).
- Existing QED agentic_pipeline.py canonical report remains 1318 killed / 898 survived / 8 timeout of 2224 (rate 0.5948). The 33 pre-existing timeout rows across reports are unchanged and remain unresolved; timeout is never counted as killed. `src/tether/cli.py` (1212 operator-v2 mutants) remains unmeasured.

### Residual gaps (honest, fail-closed)
- **Phase A incomplete:** `src/tether/cli.py` canonical measurement not performed (1212 mutants over 11 canonical suites), so `mutation_registry.measured` is still false and component 4 remains null; A4 adjudication of all 33 timeout rows (claim_binding 7, parser 12, agentic_pipeline 8, adapters/command 3, autoprobes 2, verification 1) not started.
- **Phase B not started:** derivative_ode consequence semantics (`ast_to_lean(ODE) is None`, `HasDerivAt` hypothesis, `deriv` goal, binder-collision fail-closed), oracle semantic comparison, and AST-only type/tactic inference not landed; QED remains at `a06bd87`.
- **Phase C not started:** aggregate-only QED/Tether evaluators not landed; sealed evaluation 0 of 3 rotations; public derivative_ode floor still 0/30; `semantic_mismatch_count` and `utility_deficit` remain null, never zero.
- **Phases D/E/F not started:** pipeline split, thin cli.py, deletion subtraction (extended total complexity 104,106 exceeds the 102,676 ceiling), exhaustive Tier-0 survivor closure (including 34 new kernel survivors, 20 experimental survivors, and all prior Tier-0 survivors), and two adversarial saturation passes are not performed.
- **Next smallest mission:** Phase A3 canonical sharded measurement of `src/tether/cli.py` (resumable atomic per-mutant cache, process-group timeout kill, fastest-first suite order, merge only from complete cache), then Phase A4 timeout adjudication; do not start Phase B until Phase A exits. Stopping rule NOT met; `NOT CLOSED` banner preserved.

# Bounded Two-Repository Failure Report - Tether / QED

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git repositories with no sibling repositories and no prior `.tether` state; no unrestricted global minimality is claimed.

## Current pass update (Phase A1, 2026-12-26)

This section is the current failure report for this pass; all text below the horizontal marker is superseded historical material retained only for audit.

### Live state and final gate
- Pre-report-commit live HEADs: Tether `be367450dbd968c3c193122901aedd6271a686c4`, QED `a06bd87b1bf81d17702384287a893e11a4d1fcc7`; both trees clean before this report mission. This report commit advances only Tether documentation/mission-accounting HEAD.
- Per-mission verification was green on the changed focused suites; a full fresh-clone final gate has NOT been re-run after this pass (residual gate gap; prior green gate at `044bff6`/`a06bd87` does not cover the new changes).
- Model pin on every mission send/review: `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`.

### Objective vector before vs after
| # | Component | Before | After |
|---|---|---|---|
| 1 | `false_green_count` | 0 current | **0 current** (failed/contaminated attempts were rejected or discarded, never cited as current evidence) |
| 2 | `semantic_mismatch_count` | null | **null** (sealed evaluation not run) |
| 3 | `unreproducible_gate_count` | 0 | **not re-gated this pass** (focused mission verifications green; full fresh-clone gate pending) |
| 4 | `surviving_non_equivalent_mutants` | null (`measured:false`, missing cli/kernel) | **null** (`measured:false`, missing `src/tether/cli.py`, `src/tether/kernel.py`; registry refreshed: 2744 rows = 2641 survived + 33 timeout + 70 equivalent) |
| 5 | `stale_or_contradictory_claims` | 0 | **0 current** after evidence regeneration and this report |
| 6 | `sibling_repo_dependencies` | 0 | **0** |
| 7 | `human_rescue_events` | 0 current (19 historical) | **0 current pass** (historical 19 disclosed separately) |
| 8 | `utility_deficit` | null | **null** (sealed evaluation 0/3 rotations; public floor incomplete; derivative_ode unlanded) |
| 9 | `median_sends_to_success` | 3.0 | **3.0** over prior + new successful missions |
| 10 | `core_lines_of_code` | 14,842 (`<= 14,886`) | **14,842** (`<= 14,886`; extended total complexity 102,676 lines including added auditable mission records) |

### What actually landed this pass
- **Mutation harness timeout hardening:** mission `two-repo-18b-enumerate-timeout-process-group-redo` (session `43a184d430f7`, review approve) made `tools/enumerate_mutations.py` launch suite subprocesses in a new session/process group, SIGKILL the whole group on timeout and bound cleanup so a hung grandchild (Lean) cannot block a worker forever; preserves TimeoutExpired propagation and adds real timeout regression coverage. A prior attempt `two-repo-18a` was rejected by review for an unrelated clean-room sibling-QED symlink hook and discarded.
- **Resumable bounded canonical measurement:** mission `two-repo-18e-enumerate-resumable-cache-shards-redo` (session `854c947a1b24`, review approve) added atomic incremental per-mutant cache writes, `--max-new-mutants`, `--no-report`, `--require-cache-complete`, and progress JSON, failing closed on unreadable/unparseable targets. Mission `two-repo-18i-enumerate-execution-suite-order` (session `070b9e20177f`, review approve) added ledger-permitted fastest-first suite execution while preserving canonical report/cache identity. Mission `two-repo-18p-mutation-cache-key-disambiguation` (session `ad36dea74c77`, review approve) and `two-repo-18aa-move-occurrence-key-out-of-core` (session `6c5c6fa3dbbb`, review approve) fixed distinct mutants sharing an operator/site cache key (36 extra mutants across 26 collision groups) while keeping disambiguation in the tool and restoring `src/tether/verification.py` byte-for-byte so its existing canonical mutation report stays valid.
- **Phase A1 canonical remeasurement of QED `agentic_pipeline.py` COMPLETED:** 13 bounded resumable shard missions (`18f/18g/18h/18j/18l/18q/18r/18s/18t/18u/18v/18w/18x`, all review approve) measured all 2224 operator-v2 mutants against the full frozen 8-suite canonical set; final merge mission `two-repo-18y-agentic-pipeline-final-merge` (session `8d42deaca57b`, review approve) generated `evidence/mutation_reports/QED_agentic_pipeline_py.json` from the canonical cache. Result: **2224 generated, 1318 killed, 898 survived, 8 timeout, kill rate 0.5948** (timeout kept as its own class). The superseded one-suite report had 2224/647/1573/4, kill rate 0.2914; canonical remeasurement erased ~675 phantom survivor rows. `agentic_pipeline.py` is still a weak module with 898 surviving mutants and 8 timeouts, but no longer the worst-measured artifact.
- **Evidence refresh:** mission `two-repo-18ac-evidence-refresh-redo2` (session `a56cb874858b`, review approve) regenerated `evidence/mutation_registry.json` (measured `false`, missing `src/tether/cli.py` and `src/tether/kernel.py`), semantic/utility artifacts, and mission accounting from live reports. A prior refresh `two-repo-18z` failed closed on the stale verification report before 18aa restored core bytes; `two-repo-18ab` was rejected for listing failed mission `18o` and corrected in 18ac.
- Failed/stopped missions this pass (all preserved, none cited): `18a` review reject, `18c` killed after duplicate orphan monolith/wall budget, `18d` review reject, `18k` sandbox violation, `18m` sandbox violation, `18n` budget exceeded, `18o` review reject, `18z` stale-report fail-closed, `18ab` review reject. Two earlier contaminated shard runs of `18f` were discarded and rerun cleanly.

### Modules closed / kill rates
- QED `agentic_pipeline.py` canonical report is now current at HEAD `a06bd87` (module sha256 unchanged): 1318 killed / 898 survived / 8 timeout (kill rate 0.5948). No module reached exhaustive closure; the 8 new timeout rows join the pre-existing 25 timeout rows (33 timeout rows total across reports) and are not counted as killed.

### Residual gaps (honest, fail-closed)
- **Phase A not finished:** A2 fresh-clone coverage verification/amendment for `axiom_audit.py` and `claim_binding.py` not performed; A3 canonical measurement of `src/tether/cli.py`, `src/tether/kernel.py`, `src/tether/__main__.py` not performed (missing modules keep component 4 null); A4 adjudication of all 33 timeout rows not performed (8 new agentic_pipeline timeouts + 25 prior).
- **Phase B not started:** derivative_ode consequence semantics (`ast_to_lean(ODE) is None`, `HasDerivAt` hypothesis, `deriv` goal, binder-collision fail-closed) not landed (three prior ODE missions failed/stopped).
- **Phase C not started:** sealed aggregate evaluators not landed, sealed evaluation 0 of 3 rotations, utility floor unmet (`semantic_mismatch_count` and `utility_deficit` remain null, never zero).
- **Phases D/E/F not started:** subtraction targets remain; exhaustive survivor closure not started; two adversarial saturation passes not performed. Stopping rule NOT met; `NOT CLOSED` banner preserved.
- **Next smallest mission:** Phase A2 - verify fresh-clone coverage and canonical suites for `axiom_audit.py` and `claim_binding.py`; then A3/A4.

# Bounded Two-Repository Failure Report - Tether / QED

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git repositories with no sibling repositories and no prior `.tether` state; no unrestricted global minimality is claimed.

## Current pass update (Phases 0-2, 2026-12-24)

This section is the current failure report for this pass; all text below the horizontal marker is superseded historical material retained only for audit.

### Live state and final gate
- Pre-report-commit live HEADs: Tether `044bff6f52054a8fcf88c48f39bda3d208640830`, QED `a06bd87b1bf81d17702384287a893e11a4d1fcc7`; both trees clean before this report mission. This report commit advances only the Tether documentation/evidence HEAD.
- Phase 0 fresh-clone baseline at `tether 98c576f` / `QED ae157bc`: Tether `1485 passed, 47 skipped`, `ruff` clean, `mypy` 26 source files clean; QED `640 passed`, `test_tether_invariants.py` 1 passed with real Lean. No stale mutation reports at baseline (all 29 then-existing report module SHA-256 matched HEAD).
- Final fresh-clone gate (only `tether/` and `QED/` cloned into an isolated temp dir, no sibling repos, no prior `.tether` state): Tether `1490 passed, 47 skipped`; `ruff check src tests` All checks passed; `mypy src` Success, 25 source files; QED `640 passed`; QED `test_tether_invariants.py` `1 passed` (real Lean, axiom audit clean).

### Objective vector before vs after
| # | Component | Before (prior report/pass start) | After |
|---|---|---|---|
| 1 | `false_green_count` | 0 current | **0 current** |
| 2 | `semantic_mismatch_count` | null | **null** (sealed evaluation not run; derivative_ode semantics not landed) |
| 3 | `unreproducible_gate_count` | 0 | **0 at the final fresh-clone gate commits** |
| 4 | `surviving_non_equivalent_mutants` | null (`measured:false`, missing cli/kernel) | **null** (`measured:false`, missing `src/tether/cli.py`, `src/tether/kernel.py`; registry refreshed from live reports) |
| 5 | `stale_or_contradictory_claims` | 0 | **0 current** after ledger inventory correction, stale deleted-module report removal, and this report |
| 6 | `sibling_repo_dependencies` | 0 | **0** |
| 7 | `human_rescue_events` | 0 current (19 historical) | **0 current pass** (historical 19 disclosed separately) |
| 8 | `utility_deficit` | null | **null** (public QED 8/9 shapes 30/30 from prior pass; derivative_ode unlanded; sealed evaluation 0/3 rotations; floor unmet) |
| 9 | `median_sends_to_success` | 3.0 | **3.0** over prior 29 successful genuine current missions; new successful current missions this pass: `two-repo-17a` (b2280d30863f), `two-repo-17b` (a650e61a34fd), `two-repo-17c` (852c67908a45) |
| 10 | `core_lines_of_code` | 14,850 (total complexity 100,468, over 100,349 ceiling) | **14,842** (`<= 14,886`); **total complexity 98,752** (`<= 100,349`, net decrease) |

### What actually landed this pass
- **Phase 0 inventory correction + subtraction:** mission `two-repo-17a` (session `b2280d30863f`, review approve) corrected Ledger section 1.1 to exactly the 26 live Tether core modules (including `kernel.py`, `review_policy.py`; excluding deleted `certify.py`, `conformance.py`) and deleted 15 out-of-scope portfolio/domain tools/tests (3,927 lines), bringing total complexity back under the 100,349 ceiling.
- **Phase 1 enumeration infrastructure:** mission `two-repo-17b` (session `a650e61a34fd`, review approve) added optional `--cache-dir` and `--coverage-map` to `tools/enumerate_mutations.py`, reusing `verification.py` `mutation_cache_key`, `load_coverage_map`, and `select_targeted_suites`, with fail-closed malformed cache/coverage handling, timeout-class preservation, and focused tests (cache hits, malformed cache/coverage no-report failures, coverage-guided selection, timeout round-trip).
- **Phase 1 canonical map/fixture cleanup:** mission `two-repo-17c` (session `852c67908a45`, review approve) deleted the contradictory unmeasured `_oscillation_fixture.py` + its test and conftest ignore, added real covering test `test_main_entry.py`, amended `evidence/canonical_suites.json` for `kernel.py` (`test_kernel_properties.py`) and `__main__.py` (`test_main_entry.py`), measured module coverage (`kernel.py` 85.0%, `__main__.py` 100.0%), and recorded the Ledger amendment.
- **Phase 1/2 measurement attempts that failed closed (no uncommitted changes retained; all failed sessions preserved):**
  - `two-repo-17d-aggregate-fault-evaluator` session `bcec8958ae91`: execution timeout at 600 s while implementing the 15-class evaluator harness; its orphaned agent was later cleaned up; line deferred.
  - `two-repo-17e-canonical-measure-kernel-main` initial session `7317384c7205` and redo session `609c97f7448e`: sandbox violation due operator/orphan contamination by untracked files from failed 17d (same root cause twice -> kernel/`__main__` measurement line stopped; both modules remain unmeasured).
  - `qed-26a-derivative-ode-consequence-semantics` session `3cb949583004`: execution timeout at 700 s (agent ran broad tests before finishing; partial code discarded).
  - `qed-26a2-derivative-ode-consequence-semantics-redo` session `deb5d657a98b`: verification passed but review rejected the change: binder-name collision not fail-closed (`dODE/dt = 1 / ODE` duplicate `hODE`, `dA/dt = 1 / A + hA` duplicate `hA`).
  - `qed-26a3-derivative-ode-consequence-semantics-redo2` session `1a3db8b5dacf`: execution timeout at 900 s (same root cause as 26a timeout; ODE line stopped per stopping rule; partial code discarded).
- **Evidence refresh (this mission):** stale `_oscillation_fixture` mutation report removed; registry regenerated from live reports and honestly `measured:false` with `missing_modules` `["src/tether/cli.py", "src/tether/kernel.py"]`; `TWO_REPO_CURRENT_MISSIONS.json` updated.

### Modules closed / kill rates
- No new module reached exhaustive closure this pass. New infrastructure tests and canonical-map entries landed; measurement reports for `kernel.py` and `__main__.py` remain unmeasured (stopped line), and `cli.py` remains unmeasured; all existing per-module kill rates and timeout rows in `evidence/mutation_reports/*.json` are unchanged. Timeout rows remain unresolved and are never counted as killed.

### Residual gaps (honest, fail-closed)
- **Phase 2 utility floor:** `derivative_ode` consequence semantics NOT landed (three failed missions above; binder-collision review finding remains open); sealed QED and Tether aggregate evaluators NOT landed; no sealed evaluation rotation run (0/3); `semantic_mismatch_count` and `utility_deficit` remain null (unmeasured, never zero); utility floor unmet.
- **Phase 1:** `src/tether/cli.py`, `src/tether/kernel.py`, and `src/tether/__main__.py` remain unmeasured after the stopped kernel/main line; timeout adjudication (29 timeout rows across reports) not performed; targeted semantic-operator verdict hardening not performed; wrapper/enumerator self-checks that already existed were retained and new cache/coverage checks added, but full Phase 1 closure is incomplete.
- **Phase 3-5:** extraction/five-file QED core scope not performed, exhaustive operator-v2 survivor closure for Tier-0 modules not performed, two adversarial saturation passes not performed, and the stopping rule is NOT met. `NOT CLOSED` banner preserved.
- **Next smallest mission:** `qed-26b-aggregate-holdout-evaluator` (independent of the stopped ODE line; add aggregate-only evaluator + fake-pipeline tests), then an isolated clean-environment rerun of the ODE consequence mission only after operator review of the binder-collision requirement, and kernel/`__main__` canonical measurement in a fresh workspace with no lingering agents.

# Bounded Two-Repository Failure Report - Tether / QED

**Status: NOT CLOSED. The bounded stopping rule is NOT met.**
Bounded universe: only `tether/` and `QED/` cloned from their own Git repositories with no sibling repositories and no prior `.tether` state; no unrestricted global minimality is claimed.

## Final pass update (Phases 0-4, 2026-12-23/24)

This section is the current failure report for the pass; all text below the horizontal rule is superseded historical material retained only for audit.

### Live state and final gate
- Pre-report-report live HEADs: Tether `114f1d5e99d40a75ff93d9c989f45da94f52aa19`, QED `ae157bc5ebeb36bda8cb054cb974e5c8feef1d99`; both trees clean before this report commit. This report commit advances only the Tether documentation HEAD.
- Final fresh-clone gate (only `tether/` and `QED/` cloned into an isolated temp directory with no sibling repos, no prior `.tether` state):
  Tether `PYTHONPATH=src python3 -m pytest -q -p no:cacheprovider` **1485 passed, 47 skipped**; `ruff check src tests` **All checks passed**; `mypy src` **Success, 26 source files**; QED `python3 -m pytest -q -p no:cacheprovider` **640 passed**; QED `test_tether_invariants.py` **1 passed** (real Lean, axiom audit clean). Gate green at the cited commits.
- Model pin on every agent/review send: `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, `OPENCODE_MODEL` set to the same, `required_model` declared in every mission.

### Objective vector: before (Phase 0 baseline) vs after (this pass)
| # | Component | Before | After |
|---|---|---|---|
| 1 | `false_green_count` | 19 historical | **0 current** (two measurement false-green defects were caught by review and fixed: 14a invalid all-kill and 14b invalid report from the deleted `test_conformance.py` collection failure; both reports were replaced/withdrawn, and 14d added a fail-closed baseline-suite gate in `tools/enumerate_mutations.py`) |
| 2 | `semantic_mismatch_count` | null | **null** (unmeasured; sealed QED evaluation not run) |
| 3 | `unreproducible_gate_count` | 1 | **0** at the final fresh-clone gate commits above |
| 4 | `surviving_non_equivalent_mutants` | null | **null** (registry honestly `measured:false`, `missing_modules: ["src/tether/cli.py", "src/tether/kernel.py"]`; partial measured report sum is 11,452 generated / 8,033 killed / 3,390 survived / 29 timeout = 3,419 non-equivalent+timeout rows over 29 reports) |
| 5 | `stale_or_contradictory_claims` | 12 | **0** current after this report and mission accounting refresh (documentation conformance/certify claims removed; stale reports for deleted modules and unmeasured `cli.py` removed; frozen canonical map updated for the deleted test; equivalence registry pruned) |
| 6 | `sibling_repo_dependencies` | 2 | **0** |
| 7 | `human_rescue_events` | 19 historical | **0** current-pass (historical 19 disclosed separately) |
| 8 | `utility_deficit` | null | **null** (public corpus measured: 8/9 declared QED shapes 30/30, malformed+unknown-macro rejection 33/33; `derivative_ode` 0/30 residual; sealed evaluation unrun) |
| 9 | `median_sends_to_success` | null | **3.0** over 29 successful genuine current missions (28 at 3 sends, one at 4) |
| 10 | `core_lines_of_code` | 14,886 | **14,850** (<= 14,886); extended v3 total complexity 100,349 lines |

### Phases completed / landed
- **Phase 0:** fresh-clone baseline green; operator-only CSPRNG seed (mode 0600 outside both repos) and sealed corpora generated by script; only SHA-256 commitment `034edfcf9fe54594d234f80abac397a1bee3eaf6bb62bb50aca0393968f761bd` and counts released; landed by genuine missions `two-repo-09a` (`b14558a115c0`) and `qed-23a` (`6e49a3be4e6b`).
- **Phase 1:** Ledger v3 addendum landed (`two-repo-09b`, `76cdff100843`); canonical suite map + per-module coverage frozen in ledger and `evidence/canonical_suites.json` / `evidence/module_coverage.json` (`two-repo-09c`, `2f4b85a2b4b0`); extended total-complexity accounting v3 and fail-closed live report validation (`two-repo-10e`, `5fe16e059383`); canonical operator-v2 re-measurements landed for 26 modules including orchestrator 2331/2241/90 (0.9614), verification 934/681/252/1 (0.7299), cleanroom 318/226/92 (0.7107), git_safety 667/372/295 (0.5577), adapters/command 298/146/149 (0.4949), models 245/193/52, audit 315/251/64, mission 484/347/137, review_policy 358/174/184, parser 1579/1517/50/12, artifact_guard 58/34/24, and others. Two modules (`__main__.py`, `_oscillation_fixture.py`) have empty passable canonical suites (unmeasured). `cli.py` and the new `kernel.py` remain unmeasured after the wall budget expired (`measured:false`).
- **Phase 2:** QED sealed generator extended to 30 distinct statements per declared shape (270) + 96 adversarial cases across 7 classes including 20 malformed (`qed-24a`, `8e4e35817098`); Tether sealed fault corpus extended to 45 cases across 15 classes (`two-repo-10c`, `1c6699fb77bf`); public QED corpus measured first and conservation + hypothesis_goal_state fixed by genuine mission `qed-24b` (`f21ac5c86dac`) to 30/30 each. Malformed/unknown-macro rejection 100% (33/33). `derivative_ode` remains 0/30: the declared ODE head `d<var>/dt` has no valid non-vacuous Lean rendering, so the utility floor cannot pass and sealed evaluation was not run (0 of 3 rotations used).
- **Phase 3:** subtractive inventory landed (`two-repo-11c`, `be86f9a39cf3`); Tier-2 unmeasured-utility `conformance.py` and `certify.py` deleted with their tests/current docs and CLI commands (`two-repo-11b`, `46d18d211764`); `capability_flags` moved verbatim into `tether.adapters`. Core LOC 15,613 -> 14,850.
- **Phase 4:** pure decision kernel extracted and wired (`src/tether/kernel.py`, retry/budget/kill-rate/teeth/objective functions; orchestrator/verification/tools wired) with deterministic property/differential tests (`two-repo-13b`, `86ded4964ad9`); QED `TetherInvariants.lean` extended with 4 executable Lean specs and 5 new axiom-clean theorems (9 total) bound by statement hash and axiom audit (`qed-25b`, `268ffbd73cc9`); unused parser equivalence entry pruned after canonical remeasure (`qed-25c`, `bc3bb2340a20`).
- **Phases 5-7:** exhaustive Tier-0 survivor closure and two adversarial saturation passes were NOT completed; the utility floor blocks Phase 5 and the remaining wall budget was spent on canonical re-measurement, accounting, and final gates.

### Per-module mutation measurement (current committed reports)
| Module | Report | Generated | Killed | Survived | Timeout | Kill rate |
|---|---|---:|---:|---:|---:|---:|
| `agentic_pipeline.py` | QED | 2224 | 647 | 1573 | 4 | 0.2914 |
| `artifact_guard.py` | QED | 58 | 34 | 24 | 0 | 0.5862 |
| `axiom_audit.py` | QED | 347 | 337 | 10 | 0 | 0.9712 |
| `claim_binding.py` | QED | 164 | 148 | 9 | 7 | 0.9427 |
| `parser.py` | QED | 1579 | 1517 | 50 | 12 | 0.9681 |
| `src/tether/__init__.py` | tether | 4 | 1 | 3 | 0 | 0.2500 |
| `src/tether/__main__.py` | tether | 1 | 0 | 1 | 0 | 0.0000 |
| `src/tether/_oscillation_fixture.py` | tether | 4 | 0 | 4 | 0 | 0.0000 |
| `src/tether/adapters/__init__.py` | tether | 75 | 35 | 40 | 0 | 0.4667 |
| `src/tether/adapters/base.py` | tether | 37 | 20 | 17 | 0 | 0.5405 |
| `src/tether/adapters/command.py` | tether | 298 | 146 | 149 | 3 | 0.4949 |
| `src/tether/adapters/experimental.py` | tether | 45 | 23 | 22 | 0 | 0.5111 |
| `src/tether/adapters/mock.py` | tether | 80 | 47 | 33 | 0 | 0.5875 |
| `src/tether/audit.py` | tether | 315 | 251 | 64 | 0 | 0.7968 |
| `src/tether/autoprobes.py` | tether | 505 | 311 | 192 | 2 | 0.6183 |
| `src/tether/cleanroom.py` | tether | 318 | 226 | 92 | 0 | 0.7107 |
| `src/tether/config.py` | tether | 57 | 44 | 13 | 0 | 0.7719 |
| `src/tether/context_files.py` | tether | 114 | 82 | 32 | 0 | 0.7193 |
| `src/tether/describe.py` | tether | 18 | 18 | 0 | 0 | 1.0000 |
| `src/tether/git_safety.py` | tether | 667 | 372 | 295 | 0 | 0.5577 |
| `src/tether/manifest.py` | tether | 51 | 48 | 3 | 0 | 0.9412 |
| `src/tether/mission.py` | tether | 484 | 347 | 137 | 0 | 0.7169 |
| `src/tether/models.py` | tether | 245 | 193 | 52 | 0 | 0.7878 |
| `src/tether/orchestrator.py` | tether | 2331 | 2241 | 90 | 0 | 0.9614 |
| `src/tether/reliability.py` | tether | 70 | 57 | 13 | 0 | 0.8143 |
| `src/tether/review_policy.py` | tether | 358 | 174 | 184 | 0 | 0.4860 |
| `src/tether/smoke.py` | tether | 63 | 31 | 32 | 0 | 0.4921 |
| `src/tether/untracked_helper.py` | tether | 6 | 2 | 4 | 0 | 0.3333 |
| `src/tether/verification.py` | tether | 934 | 681 | 252 | 1 | 0.7299 |

Per-operator breakdown and survivor coordinates remain stored in each `evidence/mutation_reports/*.json` report. Of the 29 reports, 26 are canonical-suite runs (post-Phase-3 reports for orchestrator/verification/cleanroom/git_safety/describe/adapters and QED; pre-Phase-3 canonical runs for unchanged modules still list the then-existing `tests/test_conformance.py` suite, removed from the frozen map after Phase 3 deletion and not re-run); 3 are legacy narrow-suite reports (`agentic_pipeline.py`, `__main__.py`, `_oscillation_fixture.py`). This mixed state is an explicit residual gap and the reason component 4 is reported null, not zero.

### Sessions and cost this pass
- Cost: **43 sessions (29 successful, 14 failed/preserved), 123 sends**, wall ~34h15m; 0 current-pass human rescue events; historical 19 disclosed separately.
- Successful genuine current-pass sessions (review approve, pinned model): tether `b14558a115c0`, `76cdff100843`, `2f4b85a2b4b0`, `cc9fc745cbd0`, `1c6699fb77bf`, `72a1d1b22a28`, `5fe16e059383`, `21a2775d9876`, `4cbf2fa85b48`, `37ecf92c6449`, `98d1eec73379`, `46d18d211764`, `be86f9a39cf3`, `19cb9eccf6bb`, `5e8d3b39464c`, `86ded4964ad9`, `72225d7e0552`, `33be6f9a4661`, `7e75ba663bea`, `423cdfd01a05`, `be9da9ae0b13`, `74af692c8b91`, `f5f124cad8b8`, `a67465d32881` (superseded invalid measurement, report replaced by `33be6f9a4661`); QED `6e49a3be4e6b`, `8e4e35817098`, `f21ac5c86dac`, `268ffbd73cc9`, `bc3bb2340a20`.
- Preserved failed sessions: `08335650367a`, `7ab753c2770a`, `5147d44051a9`, `2b9a0d7e0cc2` (wall budget 4h, QED agentic_pipeline), `9dbea17205dd`, `cf19eac521b0`, `f2b6c1d05169`, `9004e8c096c4`, `6cccb1775d18`, `d6b75e2ca2e8`, `3a44121377bc`, `d186bd972239`, `b17e0aa9a2bf`, `a90eb0f837b2`. Every failed session is preserved under `.tether/sessions`; working trees were restored clean (operator diff archived outside both repos where Tether rollback refused a dirty tree). No unaccepted failed-session payload supports closure.

### Autonomous decisions (failing closed, smaller scope, higher bar) and residual gaps
- **Utility floor residual (highest):** `derivative_ode` cannot be non-vacuously proved under the current ODE AST/Lean rendering; sealed evaluation unrun; `utility_deficit` and `semantic_mismatch_count` remain null. Next smallest mission: define a faithful Lean semantics for declared ODE statements or narrow the declared shape by Ledger amendment that does not lower any floor; then run public + sealed evaluation once.
- **Phase 1 residual:** `cli.py` and `kernel.py` unmeasured (reports removed; registry `measured:false`); `__main__.py`/`_oscillation_fixture.py` have empty passable canonical suites; 3 legacy reports remain; pre-Phase-3 canonical reports list the deleted `test_conformance.py`. Next smallest mission: `two-repo-17a-canonical-measure-cli-and-kernel` (then refresh registry and replace legacy reports).
- **Phase 5-7 residual:** exhaustive operator-v2 closure for Tier-0 survivors (including verification 252, git_safety 295, review_policy 184, adapters/command 149, parser 50+12 timeout, etc.) not started; no saturation passes; final fresh-clone gate is green only for this partial state.
- **Stopping rule NOT met:** components 2, 4, 8 remain null/unmet; exhaustive Tier-0 closure and two saturation passes are absent; no closure claim is made.

---
## Historical (superseded) report text - NOT current closure evidence

Everything below this line is historical report material from before the final pass update; it is retained only for audit and must not be cited as current evidence.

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

## Current pass update (Phases A-G through Phase G batches 1-3)

- **Live state:** Tether HEAD is `1a38e12aa9b6473100e0bdad1c58251a98a0bace`
  (the current `git rev-parse HEAD` at mission start, before this report
  commit); QED HEAD is `df3cc0387c4b723880976096c3cdf178384a03df`; both working
  trees are clean. Model pin remains `opencode-go/deepseek-v4.1-flash` via
  `scripts/opencode_tty.py`.
- **Objective vector after:**
  - `false_green_count` 0 current (historical 19 quarantined);
  - `semantic_mismatch_count` null (unmeasured, never zero; Phase F no-reveal
    decision recorded below);
  - `unreproducible_gate_count` 0 at prior live HEAD (final fresh-clone gate
    not re-run);
  - `surviving_non_equivalent_mutants` 6725 (6712 non-equivalent survived + 13
    timeout) measured over all 32 declared core modules after Phase D
    subtraction and Phase G orchestrator batches 1-3 (down from 8765); the 6783
    survived report rows include 71 survivor rows mapped to 70 unique exact
    equivalence registry entries (one `claim_binding` survivor key appears
    twice); prior 7277 (7264 + 13 timeout) is superseded history;
  - `stale_or_contradictory_claims` 0 current;
  - `sibling_repo_dependencies` 0;
  - `human_rescue_events` 0 this pass (historical 19 disclosed separately);
  - `utility_deficit` null (unmeasured, never zero; Phase F no-reveal decision
    recorded below, per-shape/per-class utility floor remains unmet);
  - `median_sends_to_success` 2.0 over 75 genuine successful current missions
    excluding historical excluded entries (67 sends of 2 and 8 sends of 3);
  - `core_lines_of_code` 15613 (Tether 10695 + QED 4918), still 727 lines
    above the 14886 ceiling.
- **Phase A:** ledger v2 amendment and baseline v2 LOC recount committed
  (core 14886, tests 25707, equivalence registries 0, mission files 14582,
  total 55175 at the Phase 0 commits).
- **Phase B:** live objective evidence wiring committed, placeholder seed
  artifacts removed, fail-closed live validation for
  model/HEAD/salvage goal/allowed_paths wildcard/kill-rate/equivalence
  registries/session contracts, deterministic fresh-clone regeneration tests;
  generated `evidence/mutation_registry.json` now `measured: true` with empty
  `missing_modules`, while `semantic_closure` and `utility_corpus` remain
  honestly measured `false`.
- **Phase C:** operator-v2 full enumeration committed under
  `evidence/mutation_reports` for all 32 declared core modules, refreshed after
  Phase D subtraction and Phase G orchestrator batches 1-3: 13387 mutants
  generated, 6591 killed, 6783 survived (including 71 equivalence-mapped
  survivor rows from 70 unique exact registry entries), 13 timeout, guardrail
  kill rate 0.4928. Registry status counts: 6712 survived, 71 equivalent, 13
  timeout. Older Phase C/D totals 13387/6039/7335/13/0.4515,
  13387/4551/8823/13/0.3403 and 13428/4569/8846/13/0.3406 are superseded
  history. Per-module measurement table computed from the committed JSON
  reports:

  | Module | Repo | Generated | Killed | Survived | Timeout | Kill rate |
  |---|---|---:|---:|---:|---:|---:|
  | `agentic_pipeline.py` | QED | 2224 | 647 | 1573 | 4 | 0.2914 |
  | `artifact_guard.py` | QED | 58 | 20 | 38 | 0 | 0.3448 |
  | `axiom_audit.py` | QED | 347 | 337 | 10 | 0 | 0.9712 |
  | `claim_binding.py` | QED | 164 | 148 | 9 | 7 | 0.9427 |
  | `parser.py` | QED | 1579 | 1528 | 51 | 0 | 0.9677 |
  | `src/tether/__init__.py` | tether | 4 | 1 | 3 | 0 | 0.2500 |
  | `src/tether/__main__.py` | tether | 1 | 0 | 1 | 0 | 0.0000 |
  | `src/tether/_oscillation_fixture.py` | tether | 4 | 0 | 4 | 0 | 0.0000 |
  | `src/tether/adapters/__init__.py` | tether | 49 | 29 | 20 | 0 | 0.5918 |
  | `src/tether/adapters/base.py` | tether | 37 | 7 | 30 | 0 | 0.1892 |
  | `src/tether/adapters/command.py` | tether | 298 | 99 | 199 | 0 | 0.3322 |
  | `src/tether/adapters/experimental.py` | tether | 45 | 19 | 26 | 0 | 0.4222 |
  | `src/tether/adapters/mock.py` | tether | 80 | 37 | 43 | 0 | 0.4625 |
  | `src/tether/audit.py` | tether | 315 | 107 | 208 | 0 | 0.3397 |
  | `src/tether/autoprobes.py` | tether | 505 | 308 | 195 | 2 | 0.6123 |
  | `src/tether/certify.py` | tether | 113 | 3 | 110 | 0 | 0.0265 |
  | `src/tether/cleanroom.py` | tether | 318 | 0 | 318 | 0 | 0.0000 |
  | `src/tether/cli.py` | tether | 1322 | 82 | 1240 | 0 | 0.0620 |
  | `src/tether/config.py` | tether | 57 | 34 | 23 | 0 | 0.5965 |
  | `src/tether/conformance.py` | tether | 516 | 13 | 503 | 0 | 0.0252 |
  | `src/tether/context_files.py` | tether | 114 | 12 | 102 | 0 | 0.1053 |
  | `src/tether/describe.py` | tether | 18 | 18 | 0 | 0 | 1.0000 |
  | `src/tether/git_safety.py` | tether | 667 | 36 | 631 | 0 | 0.0540 |
  | `src/tether/manifest.py` | tether | 51 | 36 | 15 | 0 | 0.7059 |
  | `src/tether/mission.py` | tether | 484 | 100 | 384 | 0 | 0.2066 |
  | `src/tether/models.py` | tether | 245 | 66 | 179 | 0 | 0.2694 |
  | `src/tether/orchestrator.py` | tether | 2334 | 2244 | 90 | 0 | 0.9614 |
  | `src/tether/reliability.py` | tether | 70 | 55 | 15 | 0 | 0.7857 |
  | `src/tether/review_policy.py` | tether | 358 | 85 | 273 | 0 | 0.2374 |
  | `src/tether/smoke.py` | tether | 63 | 2 | 61 | 0 | 0.0317 |
  | `src/tether/untracked_helper.py` | tether | 6 | 2 | 4 | 0 | 0.3333 |
  | `src/tether/verification.py` | tether | 941 | 516 | 425 | 0 | 0.5484 |

  Timeout entries (13 total) by module: `claim_binding.py` 7,
  `agentic_pipeline.py` 4, `autoprobes.py` 2. Per-operator breakdown and
  survivor lists are stored in each report JSON.
- **Phase D:** orchestrator dead-code deletion (`orchestrator.py` 2964->2963,
  -1 line) and verification duplicate-path consolidation (`verification.py`
  1204->1162, -42 lines) with cache semantics preserved; `cli.py` and QED
  `agentic_pipeline.py` subtraction not done. Phase D ends under the ledger's
  blocking-gap clause: core LOC 15613 vs 14886 ceiling, 727-line excess (see
  the Phase D blocking-gap itemization section below).
- **Phase E COMPLETE for its declared scope:** six small real-Lean adversarial
  missions added `test_adversarial_nat_truncation.py`,
  `test_adversarial_symbolic_denominator.py`,
  `test_adversarial_binder_order.py`,
  `test_adversarial_implicit_multiplication.py`,
  `test_adversarial_digit_suffixed_identifier.py`, and
  `test_adversarial_unknown_macro_fail_closed.py` in QED, each binding input
  AST hash, elaborated statement hash, binders, positivity assumptions when
  applicable, proof hash, and clean axiom report. QED
  `TetherInvariants.lean` proves `tether_budget_accounting`,
  `tether_retry_bounds`, `tether_objective_vector_computation`, and
  `tether_kill_rate_arithmetic`, audited by `test_tether_invariants.py`; Tether
  `tests/test_qed_tether_invariants.py` runs the QED audit as Tether pytest and
  clean-room verification commands. `semantic_mismatch_count` and
  `utility_deficit` remain null (unmeasured, never zero; Phase F no-reveal
  decision recorded below).
- **Successful genuine missions this pass** (all
  `opencode-go/deepseek-v4.1-flash` via `scripts/opencode_tty.py`, review
  approve): rows added to the mission table below for
  `two-repo-08a-ledger-v2-amendment` (`0deccfaa5f7f`, 2 sends, `f72120c`),
  `two-repo-08b4-evidence-live-ingestion` (`3e60675d51c9`, 2, `3e5268c`),
  `two-repo-08b5c-session-validation-strict` (`967b0c00a310`, 2, `060c03e`),
  `two-repo-08c-mutation-driver-and-pinning` (`89b2fd1622ed`, 2, `bcb64db`),
  `two-repo-08c1b-enumerate-small-modules` (`5bb9d76fc17f`, 2, `9fc7547`),
  `two-repo-08c2a-enumerate-larger-modules` (`6753680e8c1d`, 2, `c598057`),
  `two-repo-08c2b-enumerate-verification-conformance-gitsafety`
  (`a90a646847bc`, 2, `06ba630`),
  `two-repo-08c3-enumerate-cli-orchestrator` (`dd3ed2128bd8`, 2, `8e6e0e5`),
  `two-repo-08c4-enumerate-qed-core` (`0c2d7538be19`, 3, `6b280f3`),
  `two-repo-08c5-write-live-evidence` (`fcf6b1319fd5`, 2, `f01c34d`),
  `two-repo-08d1b-delete-dead-orchestrator` (`104a1cefeb1b`, 2, `99501d0`),
  `two-repo-08d2-refresh-orchestrator-measurement` (`b847bdf1587f`, 2,
  `0d43a2b`),
  `two-repo-08d3b-delete-duplicate-verification` (`79077e20e899`, 2,
  `9310fb8`), `two-repo-08d4-refresh-verification-measurement`
  (`69da61556919`, 2, `c12cb28`), `qed-22a-adversarial-nat-truncation`
  (`ff2690b1494e`, 2, `c752885`),
  `qed-22b2-adversarial-symbolic-denominator` (`93aa63671607`, 2, `9ef92df`),
  `qed-22c-adversarial-binder-order` (`1ce9e5058038`, 2, `2617d4e`),
  `qed-22d-adversarial-implicit-multiplication` (`f045a71aa5d2`, 2,
  `97bb831`), `qed-22e-adversarial-digit-suffixed-identifier`
  (`7cd00faad71f`, 2, `8657391`),
  `qed-22f-adversarial-unknown-macro-fail-closed` (`f0af4049fc48`, 2,
  `9606b07`), `qed-22g-tether-invariants-proofs` (`9ec79a05d33b`, 2,
  `df3cc03`), and `two-repo-08e3b-qed-proves-tether-invariants`
  (`111900392779`, 2, `59033bc`). The earlier Phase E refresh mission
  `two-repo-08e4-refresh-failure-report-phaseE` was a prior report refresh.
  Continuation successful genuine missions this pass (all model-pinned via
  `scripts/opencode_tty.py`, review approve, 2 sends):
  `two-repo-08g1a-orchestrator-survivor-tests` (`cc0d608db96f`, tether,
  `3f96e38`) and
  `two-repo-08g1c-orchestrator-survivor-measurement` (`668f0c3d7593`, tether,
  `95dd419`). The Phase G refresh mission
  `two-repo-08g1d-refresh-failure-report-phaseG` was a prior report refresh.
  Further successful genuine missions this pass (all model-pinned via
  `scripts/opencode_tty.py`, review approve, 2 sends):
  `two-repo-08g2a-orchestrator-survivor-tests-batch2` (`0cf529e2c4f5`,
  tether, `c764ca5`),
  `two-repo-08g2b-orchestrator-survivor-measurement-batch2` (`ec11d9e9ab1d`,
  tether, `1ee8467`),
  `two-repo-08g3a-orchestrator-survivor-tests-batch3` (`fdd14af70c1d`,
  tether, `2e6340b`), and
  `two-repo-08g3b-orchestrator-survivor-measurement-batch3` (`ebad6124e1ee`,
  tether, `20210ae`). The Phase G batch 3 refresh mission
  `two-repo-08g3c-refresh-failure-report-phaseG3` is this report refresh.
- **Preserved failed sessions this pass** (trees rolled back clean for
  failures): `815a0f7bff69` (08b, sandbox violation: recovery edited mission
  file after shell test syntax error); `639f534e7764` (08b2, review rejected
  over-broad goal word check); `580c55802931` (08b3, review rejected
  over-broad goal word check); `1bc177a7402f` (08b5, review rejected fail-open
  guard); `19359cb58a1e` (08b5b, review rejected legacy bypass);
  `d7505def870f` (08c1, sandbox violation: recovery edited mission file after
  verification escape bug); `2c364b98fdf8` (08d1, review rejected
  refactor/behavior change instead of deletion only); continuation:
  `e6eda7313c89` (two-repo-08d3, review rejected cache-semantics change);
  `2e1680e66947` (qed-22b, verification failed after a host workspace fallback
  and long recovery); `fdf72109e842` (two-repo-08e3, verification command ran
  pytest from the wrong working directory); further continuation:
  `36a87a91836e` (two-repo-08g1, wall budget exceeded after writing tests and
  enumeration; rolled back) and `2a90f9f2ded1` (two-repo-08g1b, verification
  failed: 30s per-mutant bound misclassified 136 slow runs as timeout; rolled
  back and rerun at 180s as 08g1c).
- **Cost this pass so far:** 44 genuine sessions (31 success, 13 failed),
  96 total sends, wall time 54636 seconds (910.6 minutes), 0 current-pass rescue
  events; historical 19 disclosed separately. Prior 39 sessions (26 success,
  13 failed), 86 sends, and 44124 seconds (735.4 minutes) are superseded
  history.
- **Phase F decision:** no seed-1 out-of-band reveal was forthcoming and the
  operator did not provide one; seeds were never searched.
  `semantic_mismatch_count` and `utility_deficit` remain null (unmeasured, never
  zero); the per-shape/per-class utility floor remains unmet; as the plan
  requires, the pass continued to Phase G.
- **Phase G orchestrator batches 1-3 (orchestrator.py, highest risk):**
  batch 1 mission `two-repo-08g1a-orchestrator-survivor-tests` added
  `tests/test_orchestrator_survivor_closure.py` (3656 lines, 91 deterministic
  behavioral tests), and mission
  `two-repo-08g1c-orchestrator-survivor-measurement` re-enumerated operator-v2
  with the prior three budget nodeids plus the new file at 180s per-mutant
  timeout, 15 workers: 2334 generated, 1692 killed, 642 survived, 0 timeout,
  kill rate 0.7249 (up from 204 killed / 2130 survivors). Batch 2 mission
  `two-repo-08g2a-orchestrator-survivor-tests-batch2` added 3027 lines of
  behavior tests (`tests/test_orchestrator_survivor_closure_batch2.py`), and
  mission `two-repo-08g2b-orchestrator-survivor-measurement-batch2`
  refreshed the measurement to 2145 killed / 189 survivors. Batch 3 mission
  `two-repo-08g3a-orchestrator-survivor-tests-batch3` added 637 lines
  (`tests/test_orchestrator_survivor_closure_batch3.py`), and mission
  `two-repo-08g3b-orchestrator-survivor-measurement-batch3` refreshed the
  current orchestrator measurement over the six suites at 240s per-mutant
  timeout: 2334 generated, 2244 killed, 90 survived, 0 timeout, kill rate
  0.9614 (progress: 204 -> 1692 -> 2145 -> 2244 killed; survivors 2130 -> 642
  -> 189 -> 90). Batch 1 intermediate values 1692/642/0.7249, batch 2 2145/189,
  and earlier 204/2130 are superseded history. Orchestrator is STILL NOT
  CLOSED: 90 non-equivalent survivors remain and must be attacked by the next
  risk-first batch.
- **Exact residual gaps:** Phase G incomplete (orchestrator 90 non-equivalent
  survivors remain; all other modules' non-equivalent survivors remain; no
  other module closed in Phase G); Phase D 727-line ceiling blocking gap (core
  LOC 15613 vs 14886; `cli.py` and QED `agentic_pipeline.py` subtraction not
  done); Phase E complete for declared scope; Phase F no-reveal decision
  recorded and sealed holdout unrun with null components/floor unmet; Phase H
  and final fresh-clone gate not run; stopping rule NOT met and no closure
  claim.
- **Next smallest mission:**
  `two-repo-08g4-orchestrator-survivor-closure-batch4` targeting the remaining
  90 orchestrator survivors, then risk-first verification.py/git_safety.py/
  cli.py/agentic_pipeline.py.
- **Correctness sweep:** prior-pass module-closure claims that conflict with
  the committed Phase C reports were updated or marked historical/superseded.
  Current committed Phase C numbers everywhere:
  `describe.py` 18 generated / 18 killed / 0 survived / 0 timeout (closed);
  `manifest.py` 51/36/15/0 with 3 exact equivalence entries and 12
  non-equivalent survivors (not closed); `parser.py` 1579/1528/51/0 with 51
  exact equivalence entries (closed); `claim_binding.py` 164/148/9/7 with 8
  unique exact equivalence keys covering 9 survivor rows and 7 timeouts (not
  closed); `axiom_audit.py` 347/337/10/0 with 8 exact equivalence entries and
  2 non-equivalent survivors (not closed); `src/tether/orchestrator.py`
  2334/2244/90/0 with kill rate 0.9614 and 90 non-equivalent survivors (not
  closed; Phase G batches 1-3). There are 70 unique exact equivalence registry entries total across
  the four registries; 71 committed survivor rows map to them because one
  `claim_binding` survivor key appears twice. State 70 unique registry entries
  (71 mapped survivor rows), not 71 registry entries. Registry checks confirm 0
  unused registry entries, 0 wildcard entries, and 32 measured modules with
  empty `missing_modules`. Any prior section claiming
  `AXIOM_AUDIT`/`MANIFEST`/`CLAIM_BINDING` is closed is from an earlier pass
  and superseded by the current Phase C measurement numbers above.

## Phase D blocking-gap itemization

Phase D ends under the ledger's blocking-gap clause because the core LOC
remains above the 14,886 ceiling by exactly 727 lines. Current line counts for
every declared core module:

| Module | Repo | Lines |
|---|---|---:|
| `src/tether/__init__.py` | tether | 3 |
| `src/tether/__main__.py` | tether | 3 |
| `src/tether/_oscillation_fixture.py` | tether | 8 |
| `src/tether/adapters/__init__.py` | tether | 85 |
| `src/tether/adapters/base.py` | tether | 75 |
| `src/tether/adapters/command.py` | tether | 492 |
| `src/tether/adapters/experimental.py` | tether | 86 |
| `src/tether/adapters/mock.py` | tether | 67 |
| `src/tether/audit.py` | tether | 288 |
| `src/tether/autoprobes.py` | tether | 753 |
| `src/tether/certify.py` | tether | 163 |
| `src/tether/cleanroom.py` | tether | 257 |
| `src/tether/cli.py` | tether | 1184 |
| `src/tether/config.py` | tether | 95 |
| `src/tether/conformance.py` | tether | 607 |
| `src/tether/context_files.py` | tether | 147 |
| `src/tether/describe.py` | tether | 48 |
| `src/tether/git_safety.py` | tether | 674 |
| `src/tether/manifest.py` | tether | 59 |
| `src/tether/mission.py` | tether | 561 |
| `src/tether/models.py` | tether | 359 |
| `src/tether/orchestrator.py` | tether | 2963 |
| `src/tether/reliability.py` | tether | 156 |
| `src/tether/review_policy.py` | tether | 315 |
| `src/tether/smoke.py` | tether | 75 |
| `src/tether/untracked_helper.py` | tether | 10 |
| `src/tether/verification.py` | tether | 1162 |
| `parser.py` | QED | 1516 |
| `agentic_pipeline.py` | QED | 2671 |
| `axiom_audit.py` | QED | 368 |
| `claim_binding.py` | QED | 186 |
| `artifact_guard.py` | QED | 177 |

Totals: Tether `src/tether/**/*.py` 10,695 lines plus QED five core modules
4,918 lines = **15,613 core lines**. The excess over the 14,886 ceiling is
**727 lines**, which is the Phase D blocking gap. Phase D made its allowed
subtractions: orchestrator deletion -1 line (2964->2963) and verification
duplicate-path consolidation -42 lines (1204->1162) with cache semantics
preserved; `cli.py` and QED `agentic_pipeline.py` subtraction was not done.

## Live state at delivery

- Tether HEAD (current `git rev-parse HEAD` at mission start, measured before this report commit): `1a38e12aa9b6473100e0bdad1c58251a98a0bace` — clean (`git status --porcelain` empty). Prior `65bcb70db3ea48bd5a19612acd27ffb6dff5f4a5` is superseded history.
- QED HEAD (live state measured before this report commit): `df3cc0387c4b723880976096c3cdf178384a03df` — clean (`git status --porcelain` empty).
- Later mission/report commits advance the tether host HEAD only; the QED HEAD above remains the referenced QED live state.
- Both `tether/tether.yaml` and `QED/tether.yaml` configure
  `scripts/opencode_tty.py opencode-go/deepseek-v4.1-flash` with
  `OPENCODE_MODEL: opencode-go/deepseek-v4.1-flash`.
- All current missions declare `required_model: opencode-go/deepseek-v4.1-flash`.

## Objective vector: before vs after this pass

Baseline is the Phase 0 fresh-two-repo-clone recount (historical measurement
record, `TWO_REPO_BASELINE_RECOUNT.json`). `null` means unmeasured, never zero.

| # | Component | Before (Phase 0 baseline) | After (this pass, through Phase G batch 3) |
|---|-----------|---------------------------|-------------------|
| 1 | `false_green_count` | 19 (historical, anti-gaming-invalid cited sessions) | 0 current (historical 19 quarantined; disclosed separately) |
| 2 | `semantic_mismatch_count` | null (unmeasured) | null (unmeasured, never zero; Phase F no-reveal decision recorded; seeds never searched; sealed holdout not run) |
| 3 | `unreproducible_gate_count` | 1 | 0 at prior live HEAD (final fresh-clone gate still not re-run; historical manifest still fails closed) |
| 4 | `surviving_non_equivalent_mutants` | null (unmeasured) | 6725 (6712 non-equivalent survived + 13 timeout) measured over all 32 declared core modules after Phase D subtraction and Phase G orchestrator batches 1-3 (down from 8765); 6783 survived rows include 71 survivor rows mapped to 70 unique exact equivalence registry entries (one `claim_binding` survivor key appears twice); prior 7277/7264/7335 values are superseded history |
| 5 | `stale_or_contradictory_claims` | 12 | 0 current |
| 6 | `sibling_repo_dependencies` | Phase 0: 2 | 0 (no `ProjectAurelius`/`VeriTrial`/`DRIFT`/`Emergentia` tokens remain in declared Tether/QED core modules) |
| 7 | `human_rescue_events` | 19 historical (18 salvage + 1 bootstrap) | 0 this pass; historical 19 disclosed separately |
| 8 | `utility_deficit` | null (unmeasured) | null (unmeasured, never zero; Phase F no-reveal decision recorded; per-shape/per-class utility floor remains unmet; sealed holdout unrun) |
| 9 | `median_sends_to_success` | null | 2.0 over 75 genuine successful current missions excluding historical excluded entries (67 sends of 2 and 8 sends of 3); prior 71 missions (63 sends of 2) is superseded history |
| 10 | `core_lines_of_code` | 14,886 | 15,613 (Tether 10,695 + QED 4,918), exactly 727 lines above the 14,886 core ceiling |

Current `stale_or_contradictory_claims`: 0 current stale/contradictory claims
identified after refreshing this report through this pass with genuine missions
(the historical list below plus the Phase A-G missions appended to the table)
two-repo-06a-review-evidence-extraction/
two-repo-07a-describe-docstring-closure/
two-repo-07b-manifest-survivor-closure/
two-repo-07c-manifest-break-return-equivalence/
qed-19b-parse-survivors/qed-19b-expand-latex-macros-survivors/
qed-19b-parse-primary-survivors/qed-19b-equivalences-and-two-swaps/
qed-19b-module-demo-and-status-survivors/
qed-19b-normalize-and-traversal-survivors/
qed-19b-helpers-part4-survivors/qed-19b-final-parser-survivors/
qed-19b-close-parser-survivors and
qed-20a/qed-20b/two-repo-05a/qed-21a/qed-21b (plus prior two-repo-01q/01r/01s/01t, qed-18a/qed-18b/qed-18c/qed-19a, 04b/04c,
qed-17a/17c/17d, 01e/01f and genuine QED missions 16a/16c) (the three prior
items fixed by 01d remain fixed: generator computes the objective and rejects
manifest-supplied objective fields, current missions includes 01c, 01d, 01e,
01f, qed-16a, qed-16c, two-repo-04b-remove-sibling-refs-tether,
two-repo-04c-remove-sibling-refs-qed, two-repo-04a-pure-core-extraction,
two-repo-06a-review-evidence-extraction,
two-repo-07a-describe-docstring-closure,
two-repo-07b-manifest-survivor-closure,
two-repo-07c-manifest-break-return-equivalence,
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
two-repo-05a-sealed-fault-matrix-generator,
qed-21a-claim-binding-timeout-termination-test,
qed-21b-parser-timeout-termination-test,
qed-19b-parse-survivors,
qed-19b-expand-latex-macros-survivors,
qed-19b-parse-primary-survivors,
qed-19b-equivalences-and-two-swaps,
qed-19b-module-demo-and-status-survivors,
qed-19b-normalize-and-traversal-survivors,
qed-19b-helpers-part4-survivors,
qed-19b-final-parser-survivors,
qed-19b-close-parser-survivors,
two-repo-08g1a-orchestrator-survivor-tests,
two-repo-08g1c-orchestrator-survivor-measurement,
two-repo-08g1d-refresh-failure-report-phaseG,
two-repo-08g2a-orchestrator-survivor-tests-batch2,
two-repo-08g2b-orchestrator-survivor-measurement-batch2,
two-repo-08g3a-orchestrator-survivor-tests-batch3,
two-repo-08g3b-orchestrator-survivor-measurement-batch3,
two-repo-08g3c-refresh-failure-report-phaseG3, and the baseline banner no longer
points to the quarantined final report).

Unreproducible gate detail: running
`python3 scripts/two_repo_report.py --tether-root . --qed-root ../QED --manifest TWO_REPO_EVIDENCE_MANIFEST.json ...`
against the quarantined historical manifest still fails closed with
`manifest: unknown top-level field(s): 'baseline_objective', 'final_objective', 'historical_quarantined', 'quarantine_note'`
and writes no outputs. For the prior live HEADs, the measured fresh-clone report was generated from a
fresh clone of only `tether/` and `QED/` with no prior `.tether` state by running
`python3 scripts/generate_objective_evidence.py --tether-root . --qed-root ../QED --out-dir .tether/evidence --out-json .tether/evidence/REPORT.json --out-md .tether/evidence/REPORT.md`
at those prior HEADs. All five gates passed (tether pytest, tether ruff, tether
mypy, QED pytest, cleanroom clone/toolchain check), and that prior measurement
recorded `unreproducible_gate_count` 0, `false_green_count` 0,
`stale_or_contradictory_claims` 0, `sibling_repo_dependencies` 0,
`human_rescue_events` 0, `median_sends_to_success` 2.0, with
`semantic_mismatch_count`, `surviving_non_equivalent_mutants`, and
`utility_deficit` null. `unreproducible_gate_count` is 0 at that prior live HEAD;
the final fresh-clone gate was not re-run after Phase C/D/G changes. Current core
LOC is 15,613 (Tether 10,695 + QED 4,918), exactly 727 lines above the 14,886
core ceiling. (Earlier text in this report citing 15,655 / Tether 10,737 / 769
lines above ceiling is superseded history.)
The baseline vector is unchanged (false_green 19, semantic null,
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
| qed-21a-claim-binding-timeout-termination-test | `aee140021c23` | QED | success | approve | 2 | `1edde39` |
| qed-21b-parser-timeout-termination-test | `a92b27b125b1` | QED | success | approve | 2 | `1136774` |
| qed-19b-parse-survivors | `0befb5aa1516` | QED | success | approve | 2 | `06bb24d` |
| qed-19b-expand-latex-macros-survivors | `d8f03a4cec8d` | QED | success | approve | 2 | `e743aac` |
| qed-19b-parse-primary-survivors | `eeecb7529e26` | QED | success | approve | 2 | `6831ef8` |
| qed-19b-equivalences-and-two-swaps | `f158cda18493` | QED | success | approve | 2 | `11cf711` |
| qed-19b-module-demo-and-status-survivors | `94a6455f0cf2` | QED | success | approve | 2 | `4196b1d` |
| qed-19b-normalize-and-traversal-survivors | `9ba361773ce2` | QED | success | approve | 2 | `38e9cb6` |
| qed-19b-helpers-part4-survivors | `3267cd01be70` | QED | success | approve | 2 | `6931c3c` |
| qed-19b-final-parser-survivors | `d949ec5b7b07` | QED | success | approve | 3 | `28e248d` (recovery attempt 1) |
| qed-19b-close-parser-survivors | `55bdc14f859c` | QED | success | approve | 2 | `804b57e` |
| two-repo-06a-review-evidence-extraction | `d2ac3cbf3dbd` | tether | success | approve | 2 | `ca28ccc` |
| two-repo-07a-describe-docstring-closure | `c9c2778d8e26` | tether | success | approve | 2 | `c63ed34` |
| two-repo-07b-manifest-survivor-closure | `b73c9b4b09a8` | tether | success | approve | 2 | `3e973e3` |
| two-repo-07c-manifest-break-return-equivalence | `2b8950d257b6` | tether | success | approve | 2 | `da39c76` |
| two-repo-08a-ledger-v2-amendment | `0deccfaa5f7f` | tether | success | approve | 2 | `f72120c` |
| two-repo-08b4-evidence-live-ingestion | `3e60675d51c9` | tether | success | approve | 2 | `3e5268c` |
| two-repo-08b5c-session-validation-strict | `967b0c00a310` | tether | success | approve | 2 | `060c03e` |
| two-repo-08c-mutation-driver-and-pinning | `89b2fd1622ed` | tether | success | approve | 2 | `bcb64db` |
| two-repo-08c1b-enumerate-small-modules | `5bb9d76fc17f` | tether | success | approve | 2 | `9fc7547` |
| two-repo-08c2a-enumerate-larger-modules | `6753680e8c1d` | tether | success | approve | 2 | `c598057` |
| two-repo-08c2b-enumerate-verification-conformance-gitsafety | `a90a646847bc` | tether | success | approve | 2 | `06ba630` |
| two-repo-08c3-enumerate-cli-orchestrator | `dd3ed2128bd8` | tether | success | approve | 2 | `8e6e0e5` |
| two-repo-08c4-enumerate-qed-core | `0c2d7538be19` | tether | success | approve | 3 | `6b280f3` |
| two-repo-08c5-write-live-evidence | `fcf6b1319fd5` | tether | success | approve | 2 | `f01c34d` |
| two-repo-08d1b-delete-dead-orchestrator | `104a1cefeb1b` | tether | success | approve | 2 | `99501d0` |
| two-repo-08d2-refresh-orchestrator-measurement | `b847bdf1587f` | tether | success | approve | 2 | `0d43a2b` |
| two-repo-08d3b-delete-duplicate-verification | `79077e20e899` | tether | success | approve | 2 | `9310fb8` |
| two-repo-08d4-refresh-verification-measurement | `69da61556919` | tether | success | approve | 2 | `c12cb28` |
| qed-22a-adversarial-nat-truncation | `ff2690b1494e` | QED | success | approve | 2 | `c752885` |
| qed-22b2-adversarial-symbolic-denominator | `93aa63671607` | QED | success | approve | 2 | `9ef92df` |
| qed-22c-adversarial-binder-order | `1ce9e5058038` | QED | success | approve | 2 | `2617d4e` |
| qed-22d-adversarial-implicit-multiplication | `f045a71aa5d2` | QED | success | approve | 2 | `97bb831` |
| qed-22e-adversarial-digit-suffixed-identifier | `7cd00faad71f` | QED | success | approve | 2 | `8657391` |
| qed-22f-adversarial-unknown-macro-fail-closed | `f0af4049fc48` | QED | success | approve | 2 | `9606b07` |
| qed-22g-tether-invariants-proofs | `9ec79a05d33b` | QED | success | approve | 2 | `df3cc03` |
| two-repo-08e3b-qed-proves-tether-invariants | `111900392779` | tether | success | approve | 2 | `59033bc` |
| two-repo-08g1a-orchestrator-survivor-tests | `cc0d608db96f` | tether | success | approve | 2 | `3f96e38` |
| two-repo-08g1c-orchestrator-survivor-measurement | `668f0c3d7593` | tether | success | approve | 2 | `95dd419` |
| two-repo-08g2a-orchestrator-survivor-tests-batch2 | `0cf529e2c4f5` | tether | success | approve | 2 | `c764ca5` |
| two-repo-08g2b-orchestrator-survivor-measurement-batch2 | `ec11d9e9ab1d` | tether | success | approve | 2 | `1ee8467` |
| two-repo-08g3a-orchestrator-survivor-tests-batch3 | `fdd14af70c1d` | tether | success | approve | 2 | `2e6340b` |
| two-repo-08g3b-orchestrator-survivor-measurement-batch3 | `ebad6124e1ee` | tether | success | approve | 2 | `20210ae` |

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
clean);
`7260cf3bfb80` (qed-19b-module-demo first attempt: review rejected
statement_kind assertion not reaching line 1506; rolled back clean);
`def58536abba` (qed-19b-close-parser first attempt: review rejected the false
404:21 equivalence claim because multi-digit `"12xyz"` differs; rolled back
clean).
Preserved failed sessions this pass (trees rolled back clean for failures):
`815a0f7bff69` (08b, sandbox violation: recovery edited mission file after shell
test syntax error); `639f534e7764` (08b2, review rejected over-broad goal word
check); `580c55802931` (08b3, review rejected over-broad goal word check);
`1bc177a7402f` (08b5, review rejected fail-open guard); `19359cb58a1e` (08b5b,
review rejected legacy bypass); `d7505def870f` (08c1, sandbox violation:
recovery edited mission file after verification escape bug); `2c364b98fdf8`
(08d1, review rejected refactor/behavior change instead of deletion only).
Continuation preserved failed sessions:
`e6eda7313c89` (two-repo-08d3, review rejected cache-semantics change);
`2e1680e66947` (qed-22b, verification failed after a host workspace fallback
and long recovery); `fdf72109e842` (two-repo-08e3, verification command ran
pytest from the wrong working directory).
Further continuation preserved failed sessions this continuation:
`36a87a91836e` (two-repo-08g1, wall budget exceeded after writing tests and
enumeration; rolled back) and `2a90f9f2ded1` (two-repo-08g1b, verification
failed: 30s per-mutant bound misclassified 136 slow runs as timeout; rolled
back and rerun at 180s as 08g1c).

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

Work completed this pass (historical per-mission log; mutation measurements in
entries before Phase C are historical intermediate results superseded by the
committed Phase C reports in the Current pass update above):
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
  registry; historical intermediate re-measurement recorded 339/347 killed
  (97.69%), 0 timeout, 8 survivors. Superseded by the committed Phase C
  measurement: 347/337/10/0 with 8 exact equivalence entries and 2
  non-equivalent survivors (not closed).
- `qed-18c-axiom-audit-registry-complete` (`edfe559cf64e`, QED, review approve,
  commit `69dcf73`): completed `axiom_audit_equivalents.json` to 8 exact
  entries covering all 8 survivor unique keys (including three redundant
  leading-quote regex entries). The earlier-pass module-closure claim is
  superseded by the committed Phase C measurement: 347/337/10/0 with 8 exact
  equivalence entries and 2 non-equivalent survivors (not closed).
- Parser operator-v2 parallel survey measurement (before qed-19a): 1579
  mutants, 1242 killed, 325 survivors, 12 timeout, kill rate 0.7926, measured
  with 8 isolated shadow workers against `test_semantic_closure.py` +
  `test_parser_mutation.py`. `qed-19a-parser-docstring-tests`
  (`058a73a15d6e`, QED, review approve, commit `8a81eae`) added a 66-name
  explicit top-level docstring-presence test (79 lines) to
  `test_semantic_closure.py` killing docstring deletion/empty mutants;
  clean-room QED suites passed. The parser measurement was re-run at live QED
  HEAD after `qed-21b` (see below).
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
- `qed-21a-claim-binding-timeout-termination-test` (`aee140021c23`, QED,
  review approve, commit `1edde39`): added `test_claim_binding_termination.py`
  (bounded 3s subprocess termination behavior test for
  `discover_statements`/`line_of`) killing all 7 `claim_binding` timeout
  mutants; clean-room QED suites passed. The earlier-pass claim that
  `claim_binding` was closed (from a prior intermediate run) is superseded by
  the committed Phase C measurement: 164 generated / 148 killed / 9 survived /
  7 timeout, with 8 unique exact equivalence keys covering 9 survivor rows and
  7 timeouts (not closed).
- `qed-21b-parser-timeout-termination-test` (`a92b27b125b1`, QED, review
  approve, commit `1136774`): added `test_parser_termination.py` (bounded 3s
  subprocess termination behavior test exercising implicit multiplication
  loops, token normalization, and macro scanning) killing parser timeout
  mutants; clean-room QED suites passed.
- `qed-19b-parse-survivors` (`0befb5aa1516`, QED, review approve, commit
  `06bb24d`): added behavioral parse() output tests for expression, equation,
  inequality, and ODE results (killing the parse result dict survivors) and
  created `parser_equivalents.json` with one exact entry: `parser.py` 1378:55
  `string_literal` (default `'='` in `rel_map.get(type(eq), '=')` is
  unreachable because Eq sets relation before rel_map and all five non-Eq
  inequality node types are keys); clean-room QED suites passed.
- `qed-19b-expand-latex-macros-survivors` (`d8f03a4cec8d`, QED, review
  approve, commit `e743aac`): added direct `expand_latex_macros()`
  behavioral tests for control-word boundary preservation, every declared
  control-word mapping, `\dfrac`/`\tfrac` equivalence to `\frac`, spacing
  macros, and Unicode operators; clean-room QED suites passed.
- `qed-19b-parse-primary-survivors` (`eeecb7529e26`, QED, review approve,
  commit `6831ef8`): added `parse_primary` behavioral tests (default pos,
  negative-number tokens, qualified app dot, negated primary branch) and
  appended 8 exact commutative pos+1 swap equivalences to
  `parser_equivalents.json`.
- `qed-19b-equivalences-and-two-swaps` (`f158cda18493`, QED, review approve,
  commit `11cf711`): appended 15 exact no-op `break_return` equivalences and
  8 exact commutative swap/set equivalences, and added tests killing
  `_expand_frac_braces` concat reordering and `_strict_parse_expression_text`
  slice-bound swap.
- `qed-19b-module-demo-and-status-survivors` (`94a6455f0cf2`, QED, review
  approve, commit `4196b1d`): added alias identity/behavior tests, `parser.py`
  `__main__` demo subprocess output test, and a scoped `parse_equation`
  monkeypatch test reaching `statement_kind` line 1506; appended 2 exact
  no-op `break_return` entries (`parser_equivalents.json` now has 34 exact
  entries). Clean-room QED suites passed for all.
- `qed-19b-normalize-and-traversal-survivors` (`9ba361773ce2`, QED, review
  approve, commit `38e9cb6`): added behavioral tests for
  `normalize_implicit_multiplication_expression` rules `)digit`, `)letter`,
  `letter(`, `)(`, digit+`(` and digit-chain/pair outputs; added direct
  `_collect_vars` tests for BinOp/Neg/QualifiedApp func+arg/relation branches;
  added `find_division_variables` tests for BinOp left/right, Neg,
  QualifiedApp, relations, nested denominator collection and numeric
  denominator; appended two exact `flip_bool` one-pass-idempotence equivalence
  entries at `parser.py` 427:22 and 441:22 (`parser_equivalents.json` now 36
  exact entries). Clean-room QED suites passed. Re-measurement at live QED
  HEAD with suite order `[test_parser_termination.py,
  test_semantic_closure.py, test_parser_mutation.py]` after this mission:
  `parser.py` operator-v2 full enumeration 1579 mutants, 1494 killed, 85
  survivors, 0 timeout, kill rate 0.9462; 33 live survivor rows were covered by
  exact `parser_equivalents.json` keys and 52 non-equivalent survivors
  remained unresolved; parser was not yet closed at that point.
- `qed-19b-helpers-part4-survivors` (`3267cd01be70`, QED, review approve,
  commit `6931c3c`): added tests for `_unsupported_latex_macro` scan branches,
  strict-parser error prefixes, `is_discrete_step_conservation`/`has_dt`
  patterns, `extract_free_variables` QualifiedApp/Ne branches,
  `has_rational_structure`/`has_numeric_ops`/`is_linear_conservation` matrix,
  `_strict_parse_expression_text` exact messages,
  `_unbalanced_delimiter_error`, `is_matrix_entry_equality`,
  `is_positivity`/`is_nonneg_product` Le branches; appended 3 exact
  equivalence entries (`800:4` `break_return` no-op; `914:40` and `927:32`
  falsy-fallback string literals). Clean-room QED suites passed.
- `qed-19b-final-parser-survivors` (`d949ec5b7b07`, QED, review approve,
  commit `28e248d` (recovery attempt 1)): added deep-nesting bound tests for
  `_expand_frac_braces`/`_expand_latex_structures`, `normalize`/`split_chain`,
  `parse_term`/`parse_factor` default pos, malformed-frac residual branch
  (with scoped `re.search` monkeypatch), `has_dt` spellings, nested-Eq split
  behavior, `_walk` +/- gradient; documented 12 exact equivalences
  (`401:28`/`407:27` annotation strings, `408:8` nested docstring
  deletion/string, `427:12`/`441:12` one-pass idempotence,
  `669:21`/`687:17` Eq fallback, `1178:11`/`22`/`82` redundant rational
  special-case, `1226:12` unreachable `_walk(None)`). Clean-room QED suites
  passed.
- `qed-19b-close-parser-survivors` (`55bdc14f859c`, QED, review approve,
  commit `804b57e`): added the multi-digit `"12xyz"` test killing `404:21` and
  the `"\\\\ab c"` macro scan test killing `793:21`; no new equivalence entry.
  Final measurement at live QED HEAD with suite order
  `[test_parser_termination.py, test_semantic_closure.py,
  test_parser_mutation.py]`: `parser.py` operator-v2 full enumeration 1579
  mutants, 1528 killed, 51 survivor rows, 0 timeout, kill rate 0.9677; all 51
  survivor rows map exactly to 51 per-entry entries in
  `parser_equivalents.json` (0 non-equivalent survivors, 0 unused registry
  entries) => **PARSER MODULE IS CLOSED** under operator-v2 full enumeration.
  Clean-room QED suites passed.
- `two-repo-06a-review-evidence-extraction` (`d2ac3cbf3dbd`, tether, review
  approve, commit `ca28ccc`): moved the pure static helper
  `Orchestrator._review_evidence` (~141 lines) from
  `src/tether/orchestrator.py` into a top-level function in
  `src/tether/review_policy.py` with no behavior change; `orchestrator.py`
  shrank 3101->2964 (-137 lines), `review_policy.py` 171->315 (+144), net core
  LOC +7 (explicit payback: isolated pure review-evidence formatting for focused
  coverage and reduced mutable Orchestrator surface; Phase 6 must still bring
  total under 14,886). Preserved module/class re-exports and monkeypatch targets
  with a thin staticmethod wrapper; added tests for identity/behavior/monkeypatch
  forwarding; clean-room full tether suite, ruff, and mypy passed.
- `two-repo-07a-describe-docstring-closure` (`c9c2778d8e26`, tether, review
  approve, commit `c63ed34`): added one generic docstring-presence test for
  `describe.py`; full operator-v2 enumeration of `src/tether/describe.py`
  measured 18 mutants, 18 killed, 0 survivors, 0 timeout =>
  **DESCRIBE MODULE IS CLOSED** under operator-v2 full enumeration.
- `two-repo-07b-manifest-survivor-closure` (`b73c9b4b09a8`, tether, review
  approve, commit `3e973e3`): added `tests/test_manifest_closure.py` (generic
  docstring presence, all excluded dirs, exact 1MB size-limit boundary and
  small hash, unreadable `_sha256_file` returns None, broken-symlink snapshot
  skip, large digest sanity) and created `manifest_equivalents.json` with exact
  entries 13:18 `swap_operands` (commutative 1024*1024) and 20:45
  `constant_perturbation` (chunk size does not alter SHA-256).
- `two-repo-07c-manifest-break-return-equivalence` (`2b8950d257b6`, tether,
  review approve, commit `da39c76`): appended exact 23:8 `break_return` no-op
  entry (`return None` -> return None) giving 3 exact entries. The earlier-pass
  claim that `manifest` was closed under operator-v2 full enumeration (based on
  51 mutants, 48 killed, 3 survivor rows) is superseded by the committed Phase C
  measurement: 51 generated / 36 killed / 15 survived / 0 timeout, with 3 exact
  equivalence entries and 12 non-equivalent survivors (not closed). Clean-room
  full tether suite, ruff, mypy passed.

Historical earlier-pass module-closure claims superseded by committed Phase C
measurements (current numbers in the Current pass update above):

- `AXIOM_AUDIT MODULE IS CLOSED` was an earlier-pass claim and is superseded:
  committed Phase C reports 347 generated / 337 killed / 10 survived / 0 timeout
  with 8 exact equivalence entries and 2 non-equivalent survivors (not closed).
- `CLAIM_BINDING MODULE IS CLOSED` was an earlier-pass claim and is superseded:
  committed Phase C reports 164 generated / 148 killed / 9 survived / 7 timeout
  with 8 unique exact equivalence keys covering 9 survivor rows and 7 timeouts
  (not closed).
- `MANIFEST MODULE IS CLOSED` was an earlier-pass claim and is superseded:
  committed Phase C reports 51 generated / 36 killed / 15 survived / 0 timeout
  with 3 exact equivalence entries and 12 non-equivalent survivors (not closed).

**PARSER MODULE IS CLOSED under operator-v2 full enumeration**: 1579 mutants
enumerated, 1528 killed, 51 survivor rows all mapped to the 51 exact per-entry
entries in `parser_equivalents.json`, 0 non-equivalent survivors, 0 unused
registry entries, 0 timeout. This module-level closure does not change the
overall NOT CLOSED status or close any other module.

**DESCRIBE MODULE IS CLOSED under operator-v2 full enumeration**: 18 mutants
enumerated, 18 killed, 0 survivors, 0 timeout. This module-level closure does
not change the overall NOT CLOSED status or close any other module.

## Mutation kill-rates and survivors

Operator set v2 is implemented by 03a, 03b implements timeout-as-own-status,
the hash-keyed mutation cache, the per-entry equivalence registry, and
per-operator counts, and 03c implements coverage-targeted suite selection and
isolated parallel workers. Live operator-v2 full-enumeration measurements now
exist for all 32 declared core modules under `evidence/mutation_reports`
(Phase C), with the orchestrator report refreshed in Phase D after dead-code
deletion and in Phase G after survivor-closure batches 1-3 (`orchestrator.py`
2964->2963 in Phase D; current Phase G measurement over the six suites at 240s
per-mutant timeout is 2334 generated, 2244 killed, 90 survived, 0 timeout, kill
rate 0.9614, up from batch 1 1692 killed / 642 survivors / 0.7249, batch 2 2145
killed / 189 survivors, and earlier 204 killed / 2130 survivors, all superseded
history). The committed totals after Phase D subtraction and Phase G
orchestrator batches 1-3 are 13387 mutants generated, 6591 killed, 6783 survived
(including 71 equivalence-mapped survivor rows from 70 unique exact registry
entries), 13 timeout, guardrail kill rate 0.4928; registry status counts are
6712 survived, 71 equivalent, 13 timeout. Earlier totals
13387/6039/7335/13/0.4515, 13387/4551/8823/13/0.3403 and
13428/4569/8846/13/0.3406 are superseded history; the per-module table is in
the Current pass update above. Registry checks confirm 0 unused registry
entries, 0 wildcard entries, and 32 measured modules with empty
`missing_modules`.

Current module status from the committed JSON reports and equivalence
registries:
- `describe.py`: 18 generated / 18 killed / 0 survived / 0 timeout (closed).
- `manifest.py`: 51/36/15/0 with 3 exact equivalence entries covering 3 survivor
  rows; 12 non-equivalent survivors (not closed).
- `parser.py`: 1579/1528/51/0 with 51 exact equivalence entries covering 51
  survivor rows (closed).
- `claim_binding.py`: 164/148/9/7 with 8 unique exact equivalence keys covering
  9 survivor rows and 7 timeouts (not closed).
- `axiom_audit.py`: 347/337/10/0 with 8 exact equivalence entries covering 8
  survivor rows; 2 non-equivalent survivors (not closed).
- `src/tether/orchestrator.py`: 2334/2244/90/0 with kill rate 0.9614; 90
  non-equivalent survivors (not closed; Phase G batches 1-3).
- All other 26 declared core modules are measured with no module closure
  claimed.

Totals: `surviving_non_equivalent_mutants` is 6725 (6712 non-equivalent
survived + 13 timeout), measured over all 32 declared core modules after Phase D
subtraction and Phase G orchestrator batches 1-3. That is 6783 survived total
minus 71 committed survivor rows mapped to 70 unique exact equivalence registry
entries (one `claim_binding` survivor key appears twice; 70 unique entries, 71
mapped survivor rows). The four registries contain 70 unique exact entries
total: `axiom_audit` 8, `claim_binding` 8, `parser` 51, `manifest` 3. The 13
timeout entries are `claim_binding.py` 7, `agentic_pipeline.py` 4,
`autoprobes.py` 2. Per-operator breakdowns and survivor lists are stored in each
report JSON. Prior 7277 (7264 + 13 timeout) / 7335 survived values are
superseded history. `semantic_mismatch_count` and `utility_deficit` remain null
(unmeasured, never zero; Phase F no-reveal decision recorded above).

Historical 4-operator (`negate_compare`, `flip_bool`, `arithmetic`,
`break_return`) measurements only — not closure evidence and not renewed:
- `QED/parser.py`: 524/549 killed, 25 surviving (unresolved).
- `QED/claim_binding.py`: 34/35 killed, 1 surviving documented equivalent.
- `QED/axiom_audit.py`: 60/62 killed, 2 surviving documented equivalent.
- `QED/artifact_guard.py`: 7/7 killed.
- `QED/agentic_pipeline.py` and the remaining declared Tether core modules: unmeasured.

## Utility deficit by shape/class

`utility_deficit` is **null (unmeasured, never zero)**; `semantic_mismatch_count`
is also null (unmeasured, never zero). Utility by shape and class remains
null/unmeasured for all declared shapes and fault classes; no shape has a
verified holdout proof yet and the per-shape/per-class utility floor remains
unmet. Phase F decision recorded per plan: no seed-1 out-of-band reveal was
forthcoming and the operator did not provide one; seeds were never searched; as
the plan requires, the pass continued to Phase G. Sealed generator code and seed
hash commitments exist for QED semantic/utility (`qed-20a`/`qed-20b`) and the
Tether fault matrix (`two-repo-05a`), but the raw sealed seeds remain unrevealed
and the sealed holdout corpus was not run. Existing
`tests/test_two_repo_holdout_faults.py` and the historical two-seed runs are
historical fixtures only and are not accepted as the sealed utility corpus.
(Earlier STOP POINT 1 pending-reveal status is superseded history.)

## Rescue events

- This pass: 0 (`human_rescue_events` pass-scoped = 0).
- Historical rescue disclosed separately: 19 = 18 salvage copy-in sessions +
  1 documented bootstrap repair of `scripts/opencode_tty.py` outside a mission.
- Salvage-derived QED Phase 2/3/4 work (listed in
  `salvage_excluded_missions`) is excluded from closure evidence and must be
  redone as genuine missions.

## Exact residual gaps

- **Phase A-C completed; Phase D ends under the blocking-gap clause**: Phase A
  ledger v2 amendment and baseline v2 LOC recount committed (core 14886, tests
  25707, equivalence registries 0, mission files 14582, total 55175 at the
  Phase 0 commits).
  Phase B live objective evidence wiring committed, placeholder seed artifacts
  removed, fail-closed live validation for model/HEAD/salvage goal/allowed_paths
  wildcard/kill-rate/equivalence registries/session contracts, deterministic
  fresh-clone regeneration tests; generated `evidence/mutation_registry.json`
  is now `measured: true` with empty `missing_modules`, while
  `semantic_closure` and `utility_corpus` remain honestly measured `false`.
  Phase C operator-v2 full enumeration committed under
  `evidence/mutation_reports` for all 32 declared core modules, refreshed after
  Phase D subtraction and Phase G orchestrator batches 1-3: 13387 mutants
  generated, 6591 killed, 6783 survived (including 71 equivalence-mapped
  survivor rows from 70 unique exact registry entries), 13 timeout, guardrail
  kill rate 0.4928; registry status counts 6712 survived, 71 equivalent, 13
  timeout; registry checks confirm 0 unused registry entries, 0 wildcard
  entries, and 32 measured modules with empty `missing_modules`. Older totals
  13387/6039/7335/13/0.4515 and 13387/4551/8823/13/0.3403 are superseded
  history.
- **Phase D 727-line ceiling blocking gap**: orchestrator deletion -1 line
  (2964->2963) and verification duplicate-path consolidation -42 lines
  (1204->1162) with cache semantics preserved; `cli.py` and QED
  `agentic_pipeline.py` subtraction not done; core LOC is 15613 (Tether 10695 +
  QED 4918), exactly 727 lines above the 14886 core ceiling. The full per-module
  inventory is in the Phase D blocking-gap itemization section above.
- **Mutation residual**: `surviving_non_equivalent_mutants` 6725 (6712
  non-equivalent survived + 13 timeout) measured over all 32 declared core
  modules after Phase D subtraction and Phase G orchestrator batches 1-3.
  Committed Phase C reports: `describe.py` 18/18/0/0 (closed);
  `manifest.py` 51/36/15/0 with 3 exact equivalence entries and 12
  non-equivalent survivors (not closed); `parser.py` 1579/1528/51/0 with 51
  exact equivalence entries (closed); `claim_binding.py` 164/148/9/7 with 8
  unique exact equivalence keys covering 9 survivor rows and 7 timeouts (not
  closed); `axiom_audit.py` 347/337/10/0 with 8 exact equivalence entries and 2
  non-equivalent survivors (not closed); `src/tether/orchestrator.py`
  2334/2244/90/0 with kill rate 0.9614 and 90 non-equivalent survivors (not
  closed; Phase G batches 1-3); `verification.py` 941/516/425/0 with kill rate
  0.5484. There are 70 unique exact equivalence registry entries total across
  the four registries; 71 survivor rows map to them because one `claim_binding`
  survivor key appears twice. Timeout entries: `claim_binding.py` 7,
  `agentic_pipeline.py` 4, `autoprobes.py` 2. Per-operator breakdowns and
  survivor lists are stored in each report JSON. Registry checks confirm 0
  unused registry entries, 0 wildcard entries, and 32 measured modules with
  empty `missing_modules`. Prior 7277 (7264 + 13 timeout) and 7335 survived
  totals are superseded history. Phase G is incomplete: the 90 orchestrator
  non-equivalent survivors remain; all other modules' non-equivalent survivors
  remain; no module was closed in Phase G.
- **Phase E complete for declared scope**: six real-Lean adversarial missions
  added QED `test_adversarial_nat_truncation.py`,
  `test_adversarial_symbolic_denominator.py`,
  `test_adversarial_binder_order.py`,
  `test_adversarial_implicit_multiplication.py`,
  `test_adversarial_digit_suffixed_identifier.py`, and
  `test_adversarial_unknown_macro_fail_closed.py`, each binding input AST hash,
  elaborated statement hash, binders, positivity assumptions when applicable,
  proof hash, and clean axiom report; QED `TetherInvariants.lean` proves
  `tether_budget_accounting`, `tether_retry_bounds`,
  `tether_objective_vector_computation`, and `tether_kill_rate_arithmetic`,
  audited by `test_tether_invariants.py`; Tether
  `tests/test_qed_tether_invariants.py` runs the QED audit as Tether pytest and
  clean-room verification commands.
- **Phase F no-reveal decision; sealed holdout unrun with null components**:
  no seed-1 out-of-band reveal was forthcoming and the operator did not provide
  one; seeds were never searched; the pass continued to Phase G as the plan
  requires. `semantic_mismatch_count` and `utility_deficit` remain null
  (unmeasured, never zero); utility by shape and class remains null/unmeasured
  for all declared shapes and fault classes and the per-shape/per-class utility
  floor remains unmet.
- **Phase G incomplete**: batch 1 (orchestrator.py, highest risk) added
  `tests/test_orchestrator_survivor_closure.py` (3656 lines, 91 deterministic
  behavioral tests), batch 2 added 3027 lines of behavior tests
  (`tests/test_orchestrator_survivor_closure_batch2.py`), and batch 3 added 637
  lines (`tests/test_orchestrator_survivor_closure_batch3.py`). The current
  orchestrator measurement over the six suites at 240s per-mutant timeout is
  2334 generated / 2244 killed / 90 survived / 0 timeout / kill rate 0.9614
  (progress: 204 -> 1692 -> 2145 -> 2244 killed; survivors 2130 -> 642 -> 189
  -> 90). Orchestrator is STILL NOT CLOSED: 90 non-equivalent survivors remain
  and must be attacked by the next risk-first batch; all other modules'
  non-equivalent survivors remain; no module was closed in Phase G. **Phase H
  not started**; final fresh-clone gate not re-run (`unreproducible_gate_count`
  0 at prior live HEAD only).
- **Component 6 `sibling_repo_dependencies` 0**: no
  `ProjectAurelius`/`VeriTrial`/`DRIFT`/`Emergentia` tokens remain in declared
  Tether/QED core modules.
- **Stopping rule NOT met**: conditions 1-4 unmet; closure is not claimed and no
  closure review is requested.

## Next smallest mission

`two-repo-08g4-orchestrator-survivor-closure-batch4` targeting the remaining 90
orchestrator survivors, then risk-first
verification.py/git_safety.py/cli.py/agentic_pipeline.py. Phase G is incomplete
(orchestrator 90 non-equivalent survivors remain; all other modules'
non-equivalent survivors remain; no module closed in Phase G); Phase D ends
under the blocking-gap clause (core LOC 15613 vs 14886, exactly 727 lines above
ceiling; `cli.py` and QED `agentic_pipeline.py` untouched); Phase E is complete
for its declared scope; Phase F no-reveal decision is recorded and the sealed
holdout is unrun with null components/floor unmet; Phase H is not started;
final fresh-clone gate not re-run. Overall stopping rule NOT met and no closure
claim.

Objectives remain far from closure: remaining gaps above remain open, no
overall closure is claimed, and the bounded stopping rule is NOT met.

Do not edit source by hand outside missions.
No product edits were made outside missions this pass.
