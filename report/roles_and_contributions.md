# Roles and Contributions — Order Module Simulation (Variant B)

**Group size:** four. **Project:** SENG 363 Software Modeling and Simulation — Order Module
Checkout Simulation (Variant B flash sale).

> **Final record.** The roles, responsibilities, branches, and commit evidence below describe
> the submitted repository. Each member’s branch and full commit link are recorded in the
> evidence table.

## Role table

| Role | Member | Student ID | Main responsibilities | Primary files/areas | Reviewer/backup |
|---|---|---|---|---|---|
| Simulation and verification lead | Abdulkarim Alshdukhi | 202202900 | Own the DES engine and event logic: heap event calendar, thinning, FIFO queue, service completion, common random numbers, censoring. Design and run the baseline M/M/c verification, interpret CIs and relative errors. | `code/order_module_sim.py`; `results/verification.csv`, `results/verification.md`; report §2 | Hood Saud |
| Experiments and figures lead | Hood Saud | 202206724 | Own the experiment driver and plots: 25 replications × 60 min, c = 3,…,8, fixed seeds, summary statistics, queue-series CSVs, SVG charts. Check labels, legends, and print readability. | `code/run_experiments.py`, `code/svg_charts.py`; `results/summary.csv`, `results/queue_series_c*.csv`; `figures/*.svg`; report §3 | Naif Alanizi |
| Report and conceptual-model lead | Naif Alanizi | 202205517 | Own P1 and the report structure: assumptions, entities, state variables, event table, model diagram, rho calculations, recommendation wording, consistency of numbers. Build the HTML/PDF and check page count. | `report/assets/model_diagram.svg`; `report/build_report.py`; `report/Order_Module_Report.*`; report §§1, 3.3, 5 | Kriem Nwaf |
| Repository, tooling, and QA lead | Kriem Nwaf | 202208511 | Own repository setup, branch/PR workflow, `.gitignore`, `run_all.bat`, README, submission checklist, peer-form collection, final commit audit, and clean-checkout reproduction. | `README.md`; `run_all.bat`; `docs/*`; `report/meeting_log.md`; `report/peer_rating_form_template.*`; report §4 | Abdulkarim Alshdukhi |

## Substantive commit expectations

Every member must make **substantive commits in their own area**, not only typo fixes in
the report. A reasonable minimum is three to five meaningful commits per member across the
project, for example:

- **Abdulkarim Alshdukhi (simulation/verification):** engine skeleton; thinning + event
  loop; CRN + censoring; verification script and analysis; final verification fixes.
- **Hood Saud (experiments/figures):** experiment driver; summary statistics writer;
  queue-series output; SVG chart generator; figure readability fixes.
- **Naif Alanizi (report/conceptual model):** model diagram; P1/P2 draft; report builder;
  recommendation and consistency edits; final HTML/PDF.
- **Kriem Nwaf (repository/QA):** repository and `.gitignore`; README and `run_all.bat`;
  workflow/checklist; meeting log and roles file; final audit/tag.

Use commit messages that name the deliverable, e.g. `P2: add thinning and CRN` or
`P3: add queue-length grid`. Merge work through pull requests with at least one review.

## Commit-evidence table (complete before submission)

| Member | Student ID | Branch / area | Representative commit hash or link | What it contains |
|---|---|---|---|---|
| Abdulkarim Alshdukhi | 202202900 | feature/simulation / simulation | https://github.com/kvmy666/seng363-order-module-simulation/commit/0d85cd9cc5b23aa1d922f2d186e61b7fd6174273 | DES engine, thinning, CRN, censoring, and verification |
| Hood Saud | 202206724 | feature/experiments / experiments | https://github.com/kvmy666/seng363-order-module-simulation/commit/7cb8e68d67702bf22a31669086991e8f694961e6 | Experiment driver, 25x60 results, and SVG figures |
| Naif Alanizi | 202205517 | feature/report / report | https://github.com/kvmy666/seng363-order-module-simulation/commit/de25a354eb8e0094725c036c2c8482cf95109b15 | Model diagram, report builder, and final HTML/PDF |
| Kriem Nwaf | 202208511 | feature/repo-tooling / repo & QA | https://github.com/kvmy666/seng363-order-module-simulation/commit/0192999f7d99e9aabb3789c3dee4e35037d82b1f | README, runner, docs, team records, and final evidence |

Add extra rows if a member made several distinct contributions, or use one row per member
with the most representative commits listed in the final column.

## How to verify every member committed

From the repository root:

```bat
git shortlog -sne --all
git log --all --author="Abdulkarim Alshdukhi" --oneline
git log --all --author="Hood Saud" --oneline
git log --all --author="Naif Alanizi" --oneline
git log --all --author="Kriem Nwaf" --oneline
git log --all --graph --decorate --oneline
```

Paste the relevant hashes/links into the table above and into the report’s P4 section.
A member with no commits, or with only formatting commits, has not met the P4 requirement.
