# AGENTS.md — karya

**Rigor level:** `spec-lite`

## Identity & Git
- Sole author: `Pushkar Kumar`. Never add `Co-Authored-By:` or AI attribution.

## Hardware & Compute Routing
- Local machine: `7.77 GB RAM`, `2-core / 4-thread Intel i3`, no Docker.
- Local runs: AST analysis, task generation, isolated git-worktree `nop`/`oracle`/mutation verification (`OMP_NUM_THREADS=2`, `n_jobs=2`).
- Remote Docker + `harbor==0.25.*` verification: GitHub Actions CI (`.github/workflows/harbor-verify.yml`).

## Quality Gates
- Zero bare `except:` or silent mock fallbacks.
- All generated tasks must pass `karya validate` (`nop=0.0`, `oracle=1.0`, `mutant_killed=True`).
