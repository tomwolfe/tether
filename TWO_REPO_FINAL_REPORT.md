> **HISTORICAL / QUARANTINED - NOT CURRENT CLOSURE EVIDENCE.** This historical artifact is excluded from current closure claims; see TWO_REPO_OBJECTIVE_LEDGER.md.

# Two-Repository Evidence Report

- Bounded universe: tether/ and QED/ only: the finite audit universe declared in tether/TWO_REPO_OBJECTIVE_LEDGER.md (no sibling repositories, no arbitrary LaTeX/Lean, no OS containment). Any minimum/global claim is bounded to this universe.
- Required model: `opencode-go/deepseek-v4.1-flash`
- Live tether HEAD: `00134f1b14e19cf0534ac4528b4eee98d57bbbee` (clean: true)
- Live QED HEAD: `581dc363ecdca24392f7eb314de16cd246e3e64f` (clean: true)
- Baseline objective: `{"core_lines_of_code": 14205, "false_green_count": 0, "human_rescue_events": 0, "median_sends_to_success": null, "semantic_mismatch_count": 1, "sibling_repo_dependencies": 1, "stale_or_contradictory_claims": 1, "surviving_non_equivalent_mutants": null, "unreproducible_gate_count": 48}`
- Final objective: `{"core_lines_of_code": 14886, "false_green_count": 0, "human_rescue_events": 0, "median_sends_to_success": 2.0, "semantic_mismatch_count": 0, "sibling_repo_dependencies": 0, "stale_or_contradictory_claims": 0, "surviving_non_equivalent_mutants": null, "unreproducible_gate_count": 0}`

## Non-goals

- OS-level containment of a malicious agent or local process; detection stops at the auditable Git/filesystem/manifest/session boundary
- Arbitrary LaTeX translation or arbitrary Lean theorem proving; only the declared grammar, declared macro vocabulary, and tactic shapes are claimed
- Unverified adapters (pi and unverified presets) are not claimed as closure adapters
- Downstream domain correctness outside tether/ and QED/ (ProjectAurelius, VeriTrial, DRIFT, Emergentia, other siblings) is out of scope

## Residual risks

- STOPPING RULE NOT MET: exhaustive core mutation closure is not achieved. Clean-room mutation measurements (fresh clones, PYTHONDONTWRITEBYTECODE=1, python -B, __pycache__ cleared before every mutant): axiom_audit.py 60/62 killed (96.77%) with 2 surviving break_return mutants on already-None returns (axiom_audit.py:145,147) documented as technically equivalent; artifact_guard.py 7/7 killed (100%); claim_binding.py 34/35 killed (97.14%) with one surviving flip_bool at claim_binding.py:170 documented as technically equivalent because Path.cwd() / absolute_path equals absolute_path and relative Path.resolve() resolves against cwd; parser.py 524/549 killed (95.45%) against test_semantic_closure.py + test_parser_mutation.py, 25 survivors remaining (including equivalent return-None break_return/idempotent-loop sites and unresolved branch sites); agentic_pipeline.py and all declared Tether core modules remain unmeasured and are NOT counted as zero.
- STOPPING RULE NOT MET: exhaustive mutation closure is not achieved while claim_binding survivors exist and unmeasured core modules remain, even though the two seeded adversarial saturation passes with different statement generators (seed 20261218 explicit-expression generator: 120 accepted + 80 rejected checks, 0 failures; seed 20261219 macro/implicit-expression generator: 100 accepted + 5 rejected checks, 0 failures) and the Tether holdout fault matrix under both seeds (12 passed each) found no new defect class.
- One documented bootstrap repair outside a mission was required: tether/scripts/opencode_tty.py now honors OPENCODE_TTY_TIMEOUT and kills the process group on timeout (commit 42935b4), independently verified py_compile/ruff/model-pin tests.
- The report was generated from clean parent commits tether 00134f1b14e19cf0534ac4528b4eee98d57bbbee and QED 581dc363ecdca24392f7eb314de16cd246e3e64f; committing this report artifact advances the tether host HEAD by the report commit only, as in the ledger-host self-reference rule.
- Gitignored runtime traces.json can be rewritten by QED test commands and is not current evidence; only cited session artifacts and generated report hashes may support current claims.

## Saturation passes

- {"accepted_checked": 120, "failures": 0, "generator": "explicit_expression_and_malformed_fault_generator", "outcome": "no_new_defect_class_found", "pass": 1, "rejected_checked": 80, "seed": 20261218}
- {"accepted_checked": 100, "failures": 0, "generator": "macro_implicit_and_qualified_application_generator", "outcome": "no_new_defect_class_found", "pass": 2, "rejected_checked": 5, "seed": 20261219}

## Sessions

### tether / two-repo-02-hygiene (`58f77d7e8053`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["TWO_REPO_CURRENT_MISSIONS.json", "docs/ADAPTERS.md", "tests/test_audit_system_state.py", "tests/test_collect_quint_evidence.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_docs.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_audit_system_state.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_collect_quint_evidence.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`ruff check src tests`
  - passed=true exit_code=0 command=`python3 -m pytest -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "import json; d=json.load(open('TWO_REPO_CURRENT_MISSIONS.json')); assert d['required_model']=='opencode-go/deepseek-v4.1-flash'; assert 'two-repo-02-hygiene' in d['current_missions']; print('MANIFEST OK')"`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_audit_system_state.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/report.json` sha256=`d4307d8935a7c1332125e290661da29f325c03104ce683a78f91513170f08c3e`
  - mission.json: `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/mission.json` sha256=`62b7cd6cc02da7fa6aaa815ce4c1f93b90dd4f8748f663e8c0808a0b31fe3659`
  - resolved-adapter.json: `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/patch.diff` sha256=`cd1a7cfb2ef8561d4885113f71c923b5132863b1f91343e863a90cbe867f9af1`

### tether / two-repo-03b-salvage-report (`20c5f48940c9`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["scripts/two_repo_report.py", "tests/test_two_repo_report.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_report.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`ruff check src tests scripts/two_repo_report.py`
  - passed=true exit_code=0 command=`mypy src/tether`
  - passed=true exit_code=0 command=`python3 -m pytest -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_report.py -q -p no:cacheprovider`
- Mutation: total=8 killed=8 survived=0 skipped=0 kill_rate=1.0 fail_below=1.0
- Artifacts:
  - report.json: `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/report.json` sha256=`d557d20134c9248eea45bb6913ba6dd33f67da3a46e84a860611fa960bc80cf1`
  - mission.json: `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/mission.json` sha256=`ccce76dabe88800dc78feb7ae4410f3376a3ec4e597180a314d170491c90a460`
  - resolved-adapter.json: `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/patch.diff` sha256=`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

### tether / two-repo-04a-salvage-holdout-faults (`1dab8011e292`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["src/tether/cleanroom.py", "tests/test_two_repo_holdout_faults.py", "tools/two_repo_holdout_seeds.json"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_holdout_faults.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_antigaming_fault_injection.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`ruff check src tests`
  - passed=true exit_code=0 command=`python3 -m pytest -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_holdout_faults.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/report.json` sha256=`3af939b04149bf8a7f368ae5da55a71d881605f43e9b9260c334041898b6761a`
  - mission.json: `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/mission.json` sha256=`7dfef5cab49d44112e60ac26de936293961a5e3e0401f740ebc571e8651fb7ad`
  - resolved-adapter.json: `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/patch.diff` sha256=`dcf2da0283e9e14793361e1c7aaa35c2022bec636363ec491de962b6b6acc0c9`

### tether / two-repo-04b-salvage-cleanroom-gate (`2d72fe0e6a9a`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["docs/SECURITY.md", "src/tether/orchestrator.py", "tests/test_docs.py", "tests/test_two_repo_cleanroom_gate.py", "tests/test_two_repo_review_context.py", "tools/two_repo_cleanroom_gate.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_cleanroom_gate.py tests/test_two_repo_review_context.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`ruff check src tests scripts/two_repo_report.py tools/two_repo_cleanroom_gate.py`
  - passed=true exit_code=0 command=`python3 -m pytest -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_cleanroom_gate.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/report.json` sha256=`8e56492dc0c8919a72fd3468689c04830deaf78dfdba3a5d72eca2b1a34bd588`
  - mission.json: `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/mission.json` sha256=`cce04f85664fbe858208864fc2adf7d946fa15ddaf3bc87b052c8c8607106ef6`
  - resolved-adapter.json: `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/patch.diff` sha256=`d4af2e4165a31c069688ff13065439c1007406abde812b1ed70404c40a2bf774`

### QED / qed-06a-salvage-parser-ast (`813d28aae37b`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["parser.py", "test_semantic_closure.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "from parser import SUPPORTED_MACROS, ast_to_lean, parse_statement_strict; print('PARSER AST OK', len(SUPPORTED_MACROS))"`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/report.json` sha256=`a92ba9b976bf89720cef2f7b4c69263c34ccbf3dfdd2e198f7760c5fbc373efd`
  - mission.json: `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/mission.json` sha256=`8dbb119c6810efa2f9e28687fe96ed898b928ba4a2864c7232694db195c457ea`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/patch.diff` sha256=`5bdc463ba0e7b163a851623a329aa6e71373ab80564aae9c9a8dbd600114ce7d`

### QED / qed-06b1-macro-fix (`32b63d92e35b`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["parser.py", "test_pipeline.py", "test_semantic_closure.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "from parser import parse_statement_strict, ast_to_lean; n,_,e=parse_statement_strict('a \\lt b'); assert e is None and ast_to_lean(n)=='a < b'; n,_,e=parse_statement_strict('a \\gt b'); assert e is None and ast_to_lean(n)=='a > b'; print('STRICT LT GT OK')"`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/report.json` sha256=`c60926bddf771fdda9da02ed99fda444a1c9e56c08340ab5712174d5fbedb577`
  - mission.json: `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/mission.json` sha256=`d8f6fc0b728246bfaeff082b9525a0863ecfec5298a716bb014694b4554ff1a8`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/patch.diff` sha256=`568ad4de4a46c523c8f180a6401285868352a74d060b012caf40ebfd5b288c68`

### QED / qed-06b2d-salvage-ast (`c2a7e108d284`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["agentic_pipeline.py", "parser.py", "test_pipeline.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "from parser import parse_statement_strict, ast_to_lean; n,_,e=parse_statement_strict('Nat.succ 0 = 1'); assert e is None and ast_to_lean(n)=='Nat.succ 0 = 1'; print('APP OK')"`
  - passed=true exit_code=0 command=`python3 -m pytest test_pipeline.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/report.json` sha256=`11d1426d53954e8e975d5b0c5203b25532ca27fdd65a9995ec38b43416643173`
  - mission.json: `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/mission.json` sha256=`87eb9b742636e8868f47a35c5331fa7cc3cf32b8d98520d642f9f7ba9825aef4`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/patch.diff` sha256=`b76948e82bb5f9974c3917a88deed6ece9607605b8aebcb17b6ef52fda07ca9a`

### QED / qed-06c3b-binding-capture (`97660af4db2c`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["agentic_pipeline.py", "test_pipeline.py", "test_semantic_binding.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_binding.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_binding.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/report.json` sha256=`cb805a2882c236936dfa1d69b908331b10d51c79f8de797e77a6ba40ae1e7f3d`
  - mission.json: `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/mission.json` sha256=`411eb257ffe4ac2d5cf568ab79a9e50e4758bab4c53cf507a2743c65d2b326c5`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/patch.diff` sha256=`671dca2e686531e1447b265f4a2240644c2be0eed405a15c61ea84fdafe38e55`

### QED / qed-06d2-docs-scope-capture (`cffd2d95f665`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["CORE_SCOPE.json", "IMPLEMENTATION_PLAN.md", "IMPLEMENTATION_SUMMARY.md", "README.md", "test_semantic_closure.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_binding.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "import json; d=json.load(open('CORE_SCOPE.json')); assert 'parser.py' in d['core_modules'] and d['quarantined_downstream_exports']; print('CORE SCOPE OK')"`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/report.json` sha256=`89a1594ab9c7ee495630514e9b7668e56a98224cbbab5db74f3a6f1f606515f8`
  - mission.json: `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/mission.json` sha256=`4f743073fe1b9a0023da392d2b14bbbd7540094fdf1b981df3a4365aecaa8218`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/patch.diff` sha256=`1c9a680382b83706b82155c37f2f8bd5492a5eaae551cf66c475a6ddca46cb2a`

### QED / qed-07c-subtraction-capture (`59f1d0b1b934`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["agentic_pipeline.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py test_semantic_closure.py test_semantic_binding.py test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -c "import agentic_pipeline as a; assert not hasattr(a, '_lean_adjacency') and not hasattr(a, '_LEAN_ADJACENCY_RE'); print('DEAD TEXT RENDERER REMOVED')"`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/report.json` sha256=`a5bfbaaea71eb066b2094bf3d37a178effaf9527e944198fa75bd07a4e02ceba`
  - mission.json: `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/mission.json` sha256=`bb12949929e53ec5c8136dc2e83e9da83ccda00ee068e7e454849c7513fd0083`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/patch.diff` sha256=`74aec33f134c26ab4f41d8cc6b8b044f6f764afe534c1e8eb9a9fc3cdd26750a`

### tether / two-repo-03c-report-session-prefix (`eb97fb3ebee9`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["scripts/two_repo_report.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_report.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`ruff check src tests scripts/two_repo_report.py`
  - passed=true exit_code=0 command=`python3 -m pytest tests/test_two_repo_report.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/report.json` sha256=`010ecc8d3857b82f8192696591a3e6c01554c2cfe26ae71104fd85d4551a276d`
  - mission.json: `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/mission.json` sha256=`b47a0e3135f592b10d557cf3689a1f1a0bc3804920322dd320d6fb3deafcb52e`
  - resolved-adapter.json: `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/patch.diff` sha256=`0ea4180c79bff8eb89c5472d953ec8b67a91e2a389dbce850be13572dbf06bac`

### QED / qed-08-artifact-root-test (`34c20917ad86`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_semantic_binding.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_binding.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_binding.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/report.json` sha256=`0c238330c7e1a25ad669e93d80344585f30c6329ac55e386fe26d9ce01f6c88b`
  - mission.json: `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/mission.json` sha256=`cbc765990c67a16ae42c60a4539ac39d36c338bbd899af4db908a71e85b244fe`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/patch.diff` sha256=`ab648ba779dbb69b341b524e9b432be2324a38ac2552494c559fc2e4273d2f19`

### QED / qed-09-claim-binding-tests (`874e285dd991`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_axiom_audit.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py test_semantic_binding.py test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/report.json` sha256=`f5751d3fef4da343024900ca4dd75472189eb7322b1b6418280e01aea1ae6062`
  - mission.json: `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/mission.json` sha256=`27fd26ccffdeb97fc4c2af82a5d4f23a419d828dacb8a4c9ce45fbba7da91a72`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/patch.diff` sha256=`ad987d2337b04c9fbcd52941f0ff246f5e4e23b7528dfd3d5325d80574feeecc`

### QED / qed-10-parser-mutation-tests (`32ed51e99f85`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_parser_mutation.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py test_semantic_binding.py test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/report.json` sha256=`739dc3e434f0190ddc9b7cc3885b4b7e8191d5390bd75fa26275db66b4f4626f`
  - mission.json: `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/mission.json` sha256=`a58840f922f73d5b7cd2288fdeeaa643829d5c4a4a14a3dbe846d399b59acfc8`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/patch.diff` sha256=`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

### QED / qed-11-core-scope-parser-test (`400ff6213650`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["CORE_SCOPE.json"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -c "import json; d=json.load(open('CORE_SCOPE.json')); assert 'test_parser_mutation.py' in d['core_tests']; print('SCOPE OK')"`
  - passed=true exit_code=0 command=`python3 -c "import json; print(json.load(open('CORE_SCOPE.json'))['required_model'])"`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/report.json` sha256=`d97b5aeeefa79f1189f3e2b78487552ef5a0ca47a90135b928edff8305481330`
  - mission.json: `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/mission.json` sha256=`3fd934868c0470bac4fa36b929f0015f5f79e4797a473e820bd3c055bd316cc6`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/patch.diff` sha256=`1cf0d609dd003ed2361acc3ea21f1833f20534743a4d963e5a6512546b6d69d2`

### QED / qed-12-parser-branch-tests (`a33ab593ea0c`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_parser_mutation.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py test_semantic_binding.py test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/report.json` sha256=`08b5af3f10297f4ba0bafdde32c85bc71d88fea30718a87c6a882e7f520369d7`
  - mission.json: `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/mission.json` sha256=`af3ad4b10da68ef99f7a61da9cf2b646e0005e58d40c9dd0632911332f80f34b`
  - resolved-adapter.json: `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/patch.diff` sha256=`d294211bc7a729eadbdf88aa45ba2a18a7a9a29056ebbd41c0f853fde330edf3`

### QED / qed-13-parser-deep-edge-tests (`b96052ec2b26`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_parser_mutation.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py test_semantic_closure.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py test_semantic_binding.py test_pipeline.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_parser_mutation.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/report.json` sha256=`9b50b401085b70e42d95630ee3b89a653e4f2881d4f31e6c89b1e989a13fb447`
  - mission.json: `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/mission.json` sha256=`41ed1f44f3a8e846eb55008b350013277a6b3a680691c00309c25d455fc75976`
  - resolved-adapter.json: `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/patch.diff` sha256=`a155f5c9c102aeeb953f6327cca6ef6ef517670bb81c023e1591b66b568c02df`

### QED / qed-14-axiom-audit-coverage (`95bb95ad608f`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_axiom_audit.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py test_semantic_binding.py test_pipeline.py test_parser_mutation.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/report.json` sha256=`ff9d81d329a557c882534f809f204d2ed51643bfeb9ba396e70b7c1753e59819`
  - mission.json: `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/mission.json` sha256=`b2ddf0047330e557985c2bf42b5ee089d9defd523ffb94a48dc76e6e06717503`
  - resolved-adapter.json: `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/patch.diff` sha256=`376ac5b24ee2e148dd1df75779750a6edb9da29cbbe502f163f480ffd24c50da`

### QED / qed-15-axiom-audit-tests-edge (`8499e0c518fe`)

- Status: `success`
- Required model: `opencode-go/deepseek-v4.1-flash`
- Actual model: `opencode-go/deepseek-v4.1-flash`
- Review verdict: `approve` (enabled: true)
- Changed files: `["test_axiom_audit.py"]`
- Verification:
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_semantic_closure.py test_semantic_binding.py test_pipeline.py test_parser_mutation.py -q -p no:cacheprovider`
  - passed=true exit_code=0 command=`python3 -m pytest test_axiom_audit.py -q -p no:cacheprovider`
- Mutation: not present
- Artifacts:
  - report.json: `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/report.json` sha256=`7cd1e92d30bc5f4554047d682e2babc15190b5345594b8fdeb0704228561dc81`
  - mission.json: `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/mission.json` sha256=`48dbe7adb2c32997a6708e963ba085af8ad18e174198f717684d090cc0ba4dbc`
  - resolved-adapter.json: `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/resolved-adapter.json` sha256=`a7fff0922387a18b92c54d17b9af52acaa4503a705c10241f38821d96139f5f2`
  - patch.diff: `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/patch.diff` sha256=`4ca38e8b83a2253bf356444ae5848356f415414283b7ccd1872abedd61bb8986`

## Artifact hashes

- `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/mission.json`: `8dbb119c6810efa2f9e28687fe96ed898b928ba4a2864c7232694db195c457ea`
- `QED/.tether/sessions/20261218-173428-qed-06a-salvage-parser-ast-813d28aa/report.json`: `a92ba9b976bf89720cef2f7b4c69263c34ccbf3dfdd2e198f7760c5fbc373efd`
- `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/mission.json`: `d8f6fc0b728246bfaeff082b9525a0863ecfec5298a716bb014694b4554ff1a8`
- `QED/.tether/sessions/20261218-180355-qed-06b1-macro-fix-32b63d92/report.json`: `c60926bddf771fdda9da02ed99fda444a1c9e56c08340ab5712174d5fbedb577`
- `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/mission.json`: `87eb9b742636e8868f47a35c5331fa7cc3cf32b8d98520d642f9f7ba9825aef4`
- `QED/.tether/sessions/20261218-193636-qed-06b2d-salvage-ast-c2a7e108/report.json`: `11d1426d53954e8e975d5b0c5203b25532ca27fdd65a9995ec38b43416643173`
- `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/mission.json`: `411eb257ffe4ac2d5cf568ab79a9e50e4758bab4c53cf507a2743c65d2b326c5`
- `QED/.tether/sessions/20261218-205210-qed-06c3b-binding-capture-97660af4/report.json`: `cb805a2882c236936dfa1d69b908331b10d51c79f8de797e77a6ba40ae1e7f3d`
- `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/mission.json`: `4f743073fe1b9a0023da392d2b14bbbd7540094fdf1b981df3a4365aecaa8218`
- `QED/.tether/sessions/20261218-205554-qed-06d2-docs-scope-capture-cffd2d95/report.json`: `89a1594ab9c7ee495630514e9b7668e56a98224cbbab5db74f3a6f1f606515f8`
- `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/mission.json`: `bb12949929e53ec5c8136dc2e83e9da83ccda00ee068e7e454849c7513fd0083`
- `QED/.tether/sessions/20261218-212603-qed-07c-subtraction-capture-59f1d0b1/report.json`: `a5bfbaaea71eb066b2094bf3d37a178effaf9527e944198fa75bd07a4e02ceba`
- `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/mission.json`: `cbc765990c67a16ae42c60a4539ac39d36c338bbd899af4db908a71e85b244fe`
- `QED/.tether/sessions/20261218-221252-qed-08-artifact-root-test-34c20917/report.json`: `0c238330c7e1a25ad669e93d80344585f30c6329ac55e386fe26d9ce01f6c88b`
- `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/mission.json`: `27fd26ccffdeb97fc4c2af82a5d4f23a419d828dacb8a4c9ce45fbba7da91a72`
- `QED/.tether/sessions/20261218-231943-qed-09-claim-binding-tests-874e285d/report.json`: `f5751d3fef4da343024900ca4dd75472189eb7322b1b6418280e01aea1ae6062`
- `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/mission.json`: `a58840f922f73d5b7cd2288fdeeaa643829d5c4a4a14a3dbe846d399b59acfc8`
- `QED/.tether/sessions/20261218-234521-qed-10-parser-mutation-tests-32ed51e9/report.json`: `739dc3e434f0190ddc9b7cc3885b4b7e8191d5390bd75fa26275db66b4f4626f`
- `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/mission.json`: `3fd934868c0470bac4fa36b929f0015f5f79e4797a473e820bd3c055bd316cc6`
- `QED/.tether/sessions/20261218-234722-qed-11-core-scope-parser-test-400ff621/report.json`: `d97b5aeeefa79f1189f3e2b78487552ef5a0ca47a90135b928edff8305481330`
- `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/mission.json`: `af3ad4b10da68ef99f7a61da9cf2b646e0005e58d40c9dd0632911332f80f34b`
- `QED/.tether/sessions/20261218-235537-qed-12-parser-branch-tests-a33ab593/report.json`: `08b5af3f10297f4ba0bafdde32c85bc71d88fea30718a87c6a882e7f520369d7`
- `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/mission.json`: `41ed1f44f3a8e846eb55008b350013277a6b3a680691c00309c25d455fc75976`
- `QED/.tether/sessions/20261219-000736-qed-13-parser-deep-edge-tests-b96052ec/report.json`: `9b50b401085b70e42d95630ee3b89a653e4f2881d4f31e6c89b1e989a13fb447`
- `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/mission.json`: `b2ddf0047330e557985c2bf42b5ee089d9defd523ffb94a48dc76e6e06717503`
- `QED/.tether/sessions/20261219-003037-qed-14-axiom-audit-coverage-95bb95ad/report.json`: `ff9d81d329a557c882534f809f204d2ed51643bfeb9ba396e70b7c1753e59819`
- `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/mission.json`: `48dbe7adb2c32997a6708e963ba085af8ad18e174198f717684d090cc0ba4dbc`
- `QED/.tether/sessions/20261219-003244-qed-15-axiom-audit-tests-edge-8499e0c5/report.json`: `7cd1e92d30bc5f4554047d682e2babc15190b5345594b8fdeb0704228561dc81`
- `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/mission.json`: `62b7cd6cc02da7fa6aaa815ce4c1f93b90dd4f8748f663e8c0808a0b31fe3659`
- `tether/.tether/sessions/20261218-135546-two-repo-02-hygiene-58f77d7e/report.json`: `d4307d8935a7c1332125e290661da29f325c03104ce683a78f91513170f08c3e`
- `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/mission.json`: `ccce76dabe88800dc78feb7ae4410f3376a3ec4e597180a314d170491c90a460`
- `tether/.tether/sessions/20261218-170910-two-repo-03b-salvage-report-20c5f489/report.json`: `d557d20134c9248eea45bb6913ba6dd33f67da3a46e84a860611fa960bc80cf1`
- `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/mission.json`: `7dfef5cab49d44112e60ac26de936293961a5e3e0401f740ebc571e8651fb7ad`
- `tether/.tether/sessions/20261218-181225-two-repo-04a-salvage-holdout-faults-1dab8011/report.json`: `3af939b04149bf8a7f368ae5da55a71d881605f43e9b9260c334041898b6761a`
- `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/mission.json`: `cce04f85664fbe858208864fc2adf7d946fa15ddaf3bc87b052c8c8607106ef6`
- `tether/.tether/sessions/20261218-190018-two-repo-04b-salvage-cleanroom-gate-2d72fe0e/report.json`: `8e56492dc0c8919a72fd3468689c04830deaf78dfdba3a5d72eca2b1a34bd588`
- `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/mission.json`: `b47a0e3135f592b10d557cf3689a1f1a0bc3804920322dd320d6fb3deafcb52e`
- `tether/.tether/sessions/20261218-214833-two-repo-03c-report-session-prefix-eb97fb3e/report.json`: `010ecc8d3857b82f8192696591a3e6c01554c2cfe26ae71104fd85d4551a276d`
