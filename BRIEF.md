# BRIEF — karya

**What this is:** An automated, execution-verified **Coding Task Factory** that analyzes a target Python repository (`pallets/click`) via AST and generates **Harbor v0.25.x** containerized feature-development benchmark tasks—complete with `instruction.md`, `solution/solve.sh`, `tests/`, `environment/Dockerfile`, `task.toml`, and automated `nop` / `oracle` / mutation-testing verification.

**Repo:** `https://github.com/Pushkar0997/karya` (Team: `Vimarsha` · Innodata AI Hackathon 2026 — Track 1: Coding Task Factory)

---

## Where things stand

**Milestone:** M1 — Spec & Target Baseline Lock
**Exit criteria:** `pallets/click` pinned at a verified release commit (`pytest` 100% pass), `karya` pipeline generating 5 substantively distinct Harbor v0.25.x tasks, verified `nop` (`reward=0.0`), `oracle` (`reward=1.0`), and mutation-testing kills locally + in GitHub Actions Docker (`harbor==0.25.*`).
**Hard Deadline:** `2026-12-06 23:59 IST` (`2026-12-06 18:29 UTC`)
**Active remote resources:** GitHub Actions CI (`ubuntu-latest` with Docker + `harbor==0.25.*`)

---

## Three things most likely to break

1. **Harbor v0.25.x schema / reward path mismatch** — `tests/test.sh` must write exact float reward (`0.0`–`1.0`) to `/logs/verifier/reward.txt` and strictly follow Harbor's `task.toml`, `solution/solve.sh`, `tests/test.sh`, `fail_to_pass.json`, `pass_to_pass.json` contract.
2. **Baseline commit drift or failing upstream tests** — Must pin exact 40-char `base_commit` SHA in `task.toml` and `Dockerfile` where all existing `click` tests pass.
3. **Local Docker absence on 7.77 GB RAM Windows** — Local Python runs unit + `nop`/`oracle`/mutation verification in isolated temp worktrees; full Docker `harbor run` verification runs in GitHub Actions CI.

---

## Standing rules

- Cost ceiling: `₹0` / `$0` out-of-pocket spend.
- Local PC limit: `7.77 GB RAM` / `2C-4T i3` — cap `n_jobs=2`, keep local tests fast, offload Docker `harbor run` to GitHub Actions CI.
- Author: `Pushkar Kumar` only (no `Co-Authored-By:` or AI attribution in commits/code).
