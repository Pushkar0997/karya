# CONTRACT — karya

**The correctness core. Every generated Harbor v0.25.x task package must satisfy these invariants.**

---

## Invariants

### INV-1 — Valid Harbor v0.25.x Task Layout
**Rule:** Every generated task directory `<out>/<task_id>/` must contain:
- `task.toml` (with valid `version`, `[metadata]` including 40-char `base_commit`, `[verifier]`, `[agent]`, `[environment]`)
- `instruction.md` (feature specification only; zero solution code or patch leakage)
- `environment/Dockerfile` (clones or uses pinned `base_commit` of `pallets/click` and installs editable package + `pytest`)
- `solution/solve.sh` (deterministic script applying the reference patch cleanly)
- `tests/test.sh` (runs regression + feature tests, writes numeric reward to `/logs/verifier/reward.txt`)
- `tests/fail_to_pass.json` and `tests/pass_to_pass.json` (SWE-bench-style test lists)

### INV-2 — Validation Matrix (`nop` = 0.0, `oracle` = 1.0)
**Rule:**
- **Baseline (`nop`)**: On untouched `base_commit`, all `pass_to_pass` regression tests MUST pass and all `fail_to_pass` feature tests MUST fail → `reward == 0.0`.
- **Oracle (`oracle`)**: After applying `solution/solve.sh`, all `pass_to_pass` AND all `fail_to_pass` tests MUST pass → `reward == 1.0`.
- **Reward formula**: If any regression (`pass_to_pass`) test fails, `reward = 0.0`. Otherwise `reward = passed_feature_tests / total_feature_tests`.

### INV-3 — Feature Development Only (No Bug-Fixes, No Upstream Leakage)
**Rule:** Generated tasks must add new features or extend existing behavior on `pallets/click` at the pinned `base_commit`. The feature must not already exist at `base_commit`, and `instruction.md` must never leak test names or implementation patches.

### INV-4 — Meaningful Task Variation (5+ Distinct Tasks)
**Rule:** The factory must generate at least 5 substantively different feature-development tasks across distinct Click subsystems (e.g. parameter validation/envvar handling, formatting/help output, command/group routing, shell completion/diagnostics, context/lifecycle hooks)—never mere rewording or renaming.

### INV-5 — Mutation Testing Evidence
**Rule:** Every task must have at least one verified mutant (deliberately broken implementation) where `reward < 1.0`, proving the generated feature tests actually discriminate correct vs. broken implementations.

---

## Never do this

- **Never commit secrets, API keys, or `.cache/` clones.**
- **Never claim a Harbor `nop`/`oracle` result without executing it and saving the output artifact.**
- **Never run unbounded parallel workers locally** on 7.77 GB RAM / 2-core i3.
