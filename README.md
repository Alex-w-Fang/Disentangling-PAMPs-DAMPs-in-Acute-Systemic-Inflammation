# Disentangling PAMPs and DAMPs in Acute Systemic Inflammation

**Paper 1 (working title):** Disentangling Pathogen-Associated and Tissue-Damage Responses in Acute Systemic Inflammation: A Multicohort Computational Study

**Research question:** To what extent can circulating host-response profiles distinguish bacterial, viral, fungal, and sterile inflammatory states while separately estimating tissue damage and systemic severity across independent clinical cohorts?

## Status

| Step | State |
|---|---|
| 1. Freeze the Phase 0 control plane, move to git + OSF | Done (tag `control-plane-frozen-2026-11-29`) |
| 2. Dataset feasibility audit (fungal cohorts, measured tissue-damage anchors, same-cohort infected vs sterile contrasts) | Next |
| 3. Decomposition and model development on discovery cohorts | Not started |
| 4. Locked external validation, patent check, manuscript | Not started |

## Repository layout

- `00_project_definition_and_architecture/`: the frozen Phase 0 specification (`PHASE_0.md`) and control-plane contracts. The SG1/SG2 scientific sections feed the Paper 1 protocol. See decision `P0-D012` for why the rest is frozen.
- `src/control_plane/`, `scripts/`, `tests/`: the frozen control-plane code (Windows DPAPI key storage; private keys are never in the repo).
