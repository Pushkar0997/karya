# karya — AST-Guided, Execution-Verified Harbor v0.25.x Coding Task Factory

**Team:** Vimarsha · **Track 1:** Coding Task Factory (Innodata AI Hackathon 2026)

`karya` is a reusable, automated task-factory pipeline that analyzes a target Python repository (`pallets/click` at pinned release commit `934813e4d421071a1b3db3973c02fe2721359a6e`) via AST and synthesizes **Harbor v0.25.x** containerized feature-development benchmark tasks—complete with `instruction.md`, `solution/solve.sh`, `tests/`, `environment/Dockerfile`, `task.toml`, and automated `nop` / `oracle` / mutation-testing validation.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e . "pytest>=8.0,<9.0"

# Clone pinned pallets/click 8.1.8
git clone --branch 8.1.8 --depth 5 https://github.com/pallets/click.git .cache/click

# Inspect, generate 5 Harbor v0.25.x tasks, validate (nop/oracle/mutant), and emit reports
karya run-all --repo .cache/click --slug pallets/click --out output
```

## Generated Harbor v0.25.x Tasks (`output/`)

| Task ID | Subsystem | `nop` | `oracle` | `mutant` |
|---|---|---:|---:|---:|
| `click-env-prefix-cascade` | Context & Option Envvar Resolution | `0.00` | `1.00` | `0.60` |
| `click-group-command-aliases` | Group Command Routing & Help | `0.00` | `1.00` | `0.75` |
| `click-option-mutually-exclusive` | Option Constraint Validation | `0.00` | `1.00` | `0.75` |
| `click-json-help-formatter` | Help Formatting & Schema Introspection | `0.00` | `1.00` | `0.50` |
| `click-result-structured-metrics` | Testing & Observability | `0.00` | `1.00` | `0.67` |

## Harbor CLI Verification (Docker)

```bash
pip install "harbor==0.25.*"
harbor run -p output/click-env-prefix-cascade -a nop -k 1 -o logs/nop --no-delete -y
harbor run -p output/click-env-prefix-cascade -a oracle -k 1 -o logs/oracle --no-delete -y
```

Automated Docker + `harbor==0.25.*` verification also runs on every push via `.github/workflows/harbor-verify.yml`.
