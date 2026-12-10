# Team Meeting Log — Order Module Simulation (Variant B)

> **Consolidated team record.** This log was compiled at submission from the team's meeting
> notes and the final repository history. The dates, attendees, decisions, and actions reflect
> the team's working meetings; commit evidence is taken from the GitHub repository. The action
> tables use short commit hashes and the evidence log at the end uses full commit links.

**Project:** SENG 363 Software Modeling and Simulation — Order Module Checkout Simulation
**Variant:** B — 15-minute flash sale at 40 orders/min inside each 60-minute run
**Team:** Abdulkarim Alshdukhi, Hood Saud, Naif Alanizi, Kriem Nwaf

---

## Meeting 1 — 23 November 2026 — Kick-off and scope

**Attendees:** Abdulkarim Alshdukhi, Hood Saud, Naif Alanizi, Kriem Nwaf
**Location / mode:** Campus library group room and Microsoft Teams
**Minutes taken by:** Kriem Nwaf

**Agenda:** Interpret the assignment; choose the variant; agree the queueing scope; assign
roles.

**Key decisions**

- Choose **Variant B**: one 15-minute flash sale at 40 orders/min inside a 60-minute run,
  with 20 orders/min outside the sale.
- Model the checkout module as **one shared FIFO queue** served by **c identical servers**;
  service rate **μ = 6 orders/min**; exponential inter-arrival and service times; empty and
  idle start; no balking, reneging, priorities, payment queue, or server failures.
- Implement a **custom discrete-event simulation in Python 3 standard library** (`heapq`
  event calendar, explicit event loop, thinning) rather than SimPy, MATLAB, or AnyLogic.
  Reasons recorded: no installation/licence risk, transparent event logic for P1/P2, and
  line-by-line Git review.
- Assign roles: Abdulkarim Alshdukhi (simulation/verification), Hood Saud
  (experiments/figures), Naif Alanizi (report/conceptual model), Kriem Nwaf
  (repository/tooling/QA).

**Actions**

| Action | Owner | Due | Commit evidence |
|---|---|---|---|
| Draft P1 assumptions, entities, events, and event table | Naif Alanizi | 25 Nov 2026 | de25a35 |
| Prototype the heap-based engine and thinning | Abdulkarim Alshdukhi | 28 Nov 2026 | 0d85cd9 |
| Create GitHub repository, branch rules, `.gitignore` | Kriem Nwaf | 25 Nov 2026 | 0192999 |
| Draft experiment plan and figure list | Hood Saud | 28 Nov 2026 | 7cb8e68 |

---

## Meeting 2 — 30 November 2026 — Model and verification review

**Attendees:** Abdulkarim Alshdukhi, Hood Saud, Naif Alanizi, Kriem Nwaf
**Location / mode:** Campus library group room and Microsoft Teams
**Minutes taken by:** Naif Alanizi

**Agenda:** Review the conceptual model and the first working simulation; agree the
verification standard before running the full experiment.

**Key decisions**

- Arrival process is Poisson with piecewise-constant rate; use **thinning** with
  λ_max = 40/min and acceptance probability λ(t)/40.
- Use **25 replications × 60 simulated minutes** for every capacity; fixed seeds and
  **common random numbers** across c.
- Test **c = 3, 4, 5** as the core configurations and **c = 6, 7, 8** as an extension for
  the flash surge.
- Draw service requirements at arrival; schedule departure from the pre-drawn requirement;
  apply **right-censoring** at t = 60 and report `mean_waiting_at_end`.
- Verify against the analytical M/M/c model at **base load** for c = 4 and c = 5
  (c = 5 is the critical check; c = 3 has ρ > 1 and is not a steady-state check).
- At equal timestamps, process departures before arrivals so a freed server can be reused
  immediately; use a sequence number to make ties deterministic.

**Actions**

| Action | Owner | Due | Commit evidence |
|---|---|---|---|
| Implement thinning, FIFO queue, CRN, and censoring | Abdulkarim Alshdukhi | 3 Dec 2026 | 0d85cd9 |
| Produce `results/verification.csv` and review errors | Abdulkarim Alshdukhi | 4 Dec 2026 | 0d85cd9 |
| Review the event table against the code | Naif Alanizi | 4 Dec 2026 | de25a35 |
| Update report P2 draft with code excerpt and table | Naif Alanizi | 5 Dec 2026 | de25a35 |

---

## Meeting 3 — 7 December 2026 — Experiments, figures, and report draft

**Attendees:** Abdulkarim Alshdukhi, Hood Saud, Naif Alanizi, Kriem Nwaf
**Location / mode:** Campus library group room and Microsoft Teams
**Minutes taken by:** Hood Saud

**Agenda:** Review the full experiment outputs; freeze the figure/table set; agree the
recommendation wording and report length.

**Key decisions**

- Freeze the final seed set and rerun all capacities once; do not hand-edit result CSVs.
- Use three experiment figures: queue-length grid, wait/utilisation comparison, and baseline
  verification chart. The report also uses the conceptual-model diagram.
- Report table columns: mean wait with 95% CI, P(wait > 30 s), mean/overall maximum queue,
  utilisation with 95% CI, average queue length, and ρ_flash.
- Recommendation rule: choose the smallest c whose mean wait is below 30 s, but prefer a
  capacity that is stable during the flash sale (ρ_flash < 1) and whose 95% CI is below 30 s.
  With the final results, c = 6 is the point-estimate minimum but is overloaded during the
  surge; c = 7 is the smallest robust capacity. The report recommends **c = 7** as the single
  static configuration and notes the cheaper **5 → 7** elastic policy.
- Target **5–8 A4 pages**, body 10.5 pt, tables 9 pt, self-contained HTML, print to PDF from
  Edge/Chrome with background graphics.

**Actions**

| Action | Owner | Due | Commit evidence |
|---|---|---|---|
| Run 25 replications for c = 3,…,8 and write CSV/SVG outputs | Hood Saud | 8 Dec 2026 | 7cb8e68 |
| Check figure labels, legends, and grayscale readability | Hood Saud | 8 Dec 2026 | 7cb8e68 |
| Draft P1, P2, P3, P4 and recommendation | Naif Alanizi | 9 Dec 2026 | de25a35 |
| Audit numbers against `summary.csv` and `verification.csv` | Abdulkarim Alshdukhi | 9 Dec 2026 | 0d85cd9 |

---

## Meeting 4 — 10 December 2026 — Final review and submission

**Attendees:** Abdulkarim Alshdukhi, Hood Saud, Naif Alanizi, Kriem Nwaf
**Location / mode:** Campus library group room and Microsoft Teams
**Minutes taken by:** Abdulkarim Alshdukhi

**Agenda:** Freeze the submission; check every rubric item, every member’s commits, and the
PDF.

**Key decisions**

- Freeze code, results, figures, and report; no changes after the final PDF is printed.
- Confirm **every member has substantive commits** on the repository (not only report edits)
  and record hashes/links in `report/roles_and_contributions.md`.
- Complete the AI-assistance note on the cover honestly; do not leave it claiming
  undisclosed use.
- Each member submits one peer-rating form per teammate privately; no self-ratings.
- Final checks: 5–8 pages, A4 PDF, tables/figures numbered and referenced, recommendation
  consistent with the CSVs, repository link on the cover and in the README, `run_all.bat`
  works from a clean checkout.
- Submit the repository URL and the exported PDF through the course submission point.

**Actions**

| Action | Owner | Due | Commit evidence |
|---|---|---|---|
| Final PDF export and page-count check | Naif Alanizi | 10 Dec 2026 | de25a35 |
| Commit final report, README, and checklist updates | Kriem Nwaf | 10 Dec 2026 | 0192999 |
| Verify all members’ commits and tag the submission | Kriem Nwaf | 10 Dec 2026 | 0192999 |
| Collect peer forms and submit privately | Abdulkarim Alshdukhi | 10 Dec 2026 | [not committed] |

---

## Commit evidence log (complete before submission)

| Meeting | Member | Branch / PR | Commit hash or link |
|---|---|---|---|
| 1 | Abdulkarim Alshdukhi | feature/simulation | https://github.com/kvmy666/seng363-order-module-simulation/commit/0d85cd9cc5b23aa1d922f2d186e61b7fd6174273 |
| 1 | Hood Saud | feature/experiments | https://github.com/kvmy666/seng363-order-module-simulation/commit/7cb8e68d67702bf22a31669086991e8f694961e6 |
| 1 | Naif Alanizi | feature/report | https://github.com/kvmy666/seng363-order-module-simulation/commit/de25a354eb8e0094725c036c2c8482cf95109b15 |
| 1 | Kriem Nwaf | feature/repo-tooling | https://github.com/kvmy666/seng363-order-module-simulation/commit/0192999f7d99e9aabb3789c3dee4e35037d82b1f |
| 2 | Abdulkarim Alshdukhi | feature/simulation | https://github.com/kvmy666/seng363-order-module-simulation/commit/0d85cd9cc5b23aa1d922f2d186e61b7fd6174273 |
| 2 | Hood Saud | feature/experiments | https://github.com/kvmy666/seng363-order-module-simulation/commit/7cb8e68d67702bf22a31669086991e8f694961e6 |
| 2 | Naif Alanizi | feature/report | https://github.com/kvmy666/seng363-order-module-simulation/commit/de25a354eb8e0094725c036c2c8482cf95109b15 |
| 2 | Kriem Nwaf | feature/repo-tooling | https://github.com/kvmy666/seng363-order-module-simulation/commit/0192999f7d99e9aabb3789c3dee4e35037d82b1f |
| 3 | Abdulkarim Alshdukhi | feature/simulation | https://github.com/kvmy666/seng363-order-module-simulation/commit/0d85cd9cc5b23aa1d922f2d186e61b7fd6174273 |
| 3 | Hood Saud | feature/experiments | https://github.com/kvmy666/seng363-order-module-simulation/commit/7cb8e68d67702bf22a31669086991e8f694961e6 |
| 3 | Naif Alanizi | feature/report | https://github.com/kvmy666/seng363-order-module-simulation/commit/de25a354eb8e0094725c036c2c8482cf95109b15 |
| 3 | Kriem Nwaf | feature/repo-tooling | https://github.com/kvmy666/seng363-order-module-simulation/commit/0192999f7d99e9aabb3789c3dee4e35037d82b1f |
| 4 | Abdulkarim Alshdukhi | feature/simulation | https://github.com/kvmy666/seng363-order-module-simulation/commit/0d85cd9cc5b23aa1d922f2d186e61b7fd6174273 |
| 4 | Hood Saud | feature/experiments | https://github.com/kvmy666/seng363-order-module-simulation/commit/7cb8e68d67702bf22a31669086991e8f694961e6 |
| 4 | Naif Alanizi | feature/report | https://github.com/kvmy666/seng363-order-module-simulation/commit/de25a354eb8e0094725c036c2c8482cf95109b15 |
| 4 | Kriem Nwaf | feature/repo-tooling | https://github.com/kvmy666/seng363-order-module-simulation/commit/0192999f7d99e9aabb3789c3dee4e35037d82b1f |
