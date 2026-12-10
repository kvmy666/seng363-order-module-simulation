# Submission Checklist — Order Module Simulation (Variant B)

Tick each item only when it is true in the **final, submitted** repository. Replace every
bracketed placeholder and attach the repository link before submitting. This checklist maps
the brief and the P1–P4 rubric to concrete files/actions.

## 1. Identity, cover, and links

- [ ] Cover has the course title **SENG 363 Software Modeling and Simulation**.
- [ ] Cover title is **Order Module Checkout Simulation: Choosing Capacity for a Flash-Sale
      Surge (Variant B)** (or an agreed equivalent).
- [ ] Every group member’s **full name and student ID** is on the cover; no unused member row
      remains.
- [ ] Date is filled in.
- [ ] **GitHub repository link** is on the cover and in `README.md`.
- [ ] AI-assistance note is completed honestly (tools used, supported parts, how checked);
      it is not left as a blank placeholder and does not claim undisclosed use.

## 2. Report file and length

- [ ] Final report is exported to **PDF** from `report/Order_Module_Report.html`.
- [ ] PDF is **5–8 A4 pages** (check the print preview and page count).
- [ ] A4, 100% scale, background graphics enabled; tables and figures survive grayscale.
- [ ] Markdown and HTML versions both exist and contain the same content.
- [ ] No simulation numbers are invented; all experiment/verification numbers come from
      `results/summary.csv` and `results/verification.csv`.
- [ ] All placeholders are replaced, including the repository link on the cover and in
      `README.md`; the AI-assistance note is completed.

## 3. P1 — Conceptual model

- [ ] Entities, state variables, and events are defined in report §1.
- [ ] Event table maps each event to its state effect and statistics updated (Table 1).
- [ ] Future event list and simultaneous-event ordering are explained.
- [ ] Conceptual model diagram is included as **Figure 1**
      (`report/assets/model_diagram.svg`), readable at A4 width.
- [ ] Diagram shows arrivals λ(t), one FIFO queue, c parallel servers, departures, the
      20/40/20 rate timeline, and the event/state panels.
- [ ] Baseline ρ = 20/(6c) for c = 3, 4, 5 is shown with exact fractions
      (10/9, 5/6, 2/3) and stability is explained.
- [ ] Flash load ρ_flash = 40/(6c) for c = 3,…,8 is shown with exact fractions, and the
      c ≤ 6 overload / c = 7 first stable point is interpreted.

## 4. P2 — DES implementation and verification

- [ ] Code is Python 3 **standard library only**; no external packages.
- [ ] `code/order_module_sim.py` uses a heap event calendar, exponential draws, one FIFO
      queue, c servers, and thinning for the piecewise-constant rate.
- [ ] Report §2 includes a short event-loop/thinning excerpt consistent with the code.
- [ ] Thinning is explained mathematically (λ_max = 40, acceptance λ(t)/40, exact for
      piecewise-constant λ).
- [ ] Separate arrival/service RNG streams, fixed seeds, common random numbers, and
      right-censoring at 60 min are explained.
- [ ] Verification table (Table 3) is generated from `results/verification.csv`.
- [ ] Critical c = 5 baseline check (ρ = 0.6667) and second c = 4 check (ρ = 0.8333) are
      discussed with simulated values, CIs, theoretical values, and relative errors.
- [ ] Automated sanity check states whether utilisation relative errors are within 5%.
- [ ] Full-size verification chart is available at `figures/verification.svg` and is consistent with Table 3.
- [ ] Baseline rows, not the flash experiments, are used to validate P1.

## 5. P3 — Experiments, figures, and recommendation

- [ ] **25 replications** of **60 simulated minutes** per capacity (meets the 20+ requirement).
- [ ] Capacities cover **c = 3, 4, 5** and the extension **c = 6, 7, 8**.
- [ ] Flash sale is 40/min for 15 min inside the 60-min run (default 20–35 min).
- [ ] Fixed seeds and common random numbers across c are documented.
- [ ] Results table (Table 4) includes c, mean wait ± 95% CI, P(wait > 30 s), mean/overall
      maximum queue, utilisation ± 95% CI, average queue length, and ρ_flash.
- [ ] Queue-length-over-time grid (Figure 2, `figures/queue_length_grid.svg`) is included
      and discussed (growth during 20–35, drain afterwards).
- [ ] Comparison chart (Figure 3, `figures/comparison.svg`) shows the wait target and
      utilisation trade-off.
- [ ] Recommendation rule is explicit: choose the smallest c that is stable during the flash
      sale (ρ_flash < 1) and whose whole 95% wait CI is below 30 s. With the final results this is
      **c = 7**.
- [ ] Recommendation sentence states the actual mean wait, CI, utilisation, and ρ_flash for the
      recommended c.
- [ ] The report explains why **c = 6** (the literal point-estimate minimum, 26.53 s) is not
      recommended: ρ_flash = 1.111, P(wait > 30 s) = 30.8%, and the upper CI crosses 30 s.
- [ ] The cost-minimal **c = 5 outside the sale / c = 7 during the 15-minute sale** policy is
      stated as the alternative when staffing can change.
- [ ] Recommendation addresses idle-server cost/utilisation and is decisive, not “it
      depends”.
- [ ] No number in P3 is absent from the CSVs.

## 6. P4 — Repository, tools, and teamwork

- [ ] Tool comparison table (Table 5) justifies Python 3 stdlib DES versus SimPy, MATLAB,
      and AnyLogic.
- [ ] Repository is on GitHub and the link works for the marker (public or shared private).
- [ ] `README.md` explains the project, folder layout, and how to run `run_all.bat`.
- [ ] `.gitignore` excludes `__pycache__/`, `*.pyc`, and local IDE/venv files.
- [ ] Team chose and documented whether `results/` and `figures/` are committed; the
      submitted report can be rebuilt from this repository.
- [ ] **Every member has substantive commits** (not only report typos); evidence is in
      `report/roles_and_contributions.md` and report §4.2.
- [ ] `docs/git_workflow.md` describes branches, feature-branch reviews, evidence, and the
      final checklist.
- [ ] `report/roles_and_contributions.md` is completed: roles, responsibilities, member
      names, branch/area, commit hashes/links.
- [ ] `report/meeting_log.md` is completed with four real meetings dated Nov–Dec 2026,
      attendees, decisions, and commit evidence; the verification note is removed.
- [ ] Peer-rating forms are used: each member completes their prefilled per-rater form for the
      other three teammates, 1–5 criteria with comments, submitted privately; **no
      self-ratings**.
- [ ] Final commit/tag exists (e.g. `v1.0-submission`) and `git status` is clean.

## 7. Code, data, and reproduction

- [ ] `run_all.bat` runs from the project root on a clean checkout.
- [ ] `python code\run_experiments.py` regenerates `results/summary.csv`,
      `results/verification.csv`, `results/queue_series_c*.csv`, and metadata.
- [ ] `python report\build_report.py` regenerates both report files and prints a success
      line with the output paths.
- [ ] `results/summary.csv` has the required headers and all c = 3,…,8 rows.
- [ ] `results/verification.csv` has the required headers and baseline verification rows
      (at least c = 4 and c = 5).
- [ ] `figures/queue_length_grid.svg`, `figures/comparison.svg`, and
      `figures/verification.svg` exist and are valid SVG.
- [ ] `report/assets/model_diagram.svg` exists and is valid standalone SVG.
- [ ] No code or results were hand-edited after the final run.

## 8. Final package to submit

- [ ] Repository URL attached to the submission (and on the cover).
- [ ] Final PDF attached/uploaded with the required filename.
- [ ] Source repository contains `code/`, `results/`, `figures/`, `report/`, `docs/`,
      `README.md`, and `run_all.bat`.
- [ ] Peer-rating forms submitted privately through the instructed channel.
- [ ] Submission made before the deadline; keep the final tag and PDF copy.

## Quick rubric map

| Rubric | Report location | Repository evidence |
|---|---|---|
| P1 conceptual model | §1, Figure 1, Tables 1–2 | `report/assets/model_diagram.svg`; report |
| P2 DES and verification | §2, Table 3, `figures/verification.svg` | `code/order_module_sim.py`, `code/run_experiments.py`, `results/verification.csv` |
| P3 experiments and recommendation | §3, Table 4, Figures 2–3 | `results/summary.csv`, `results/queue_series_c*.csv`, `figures/*.svg` |
| P4 repository, tools, teamwork | §4, Appendices A–C | `README.md`, `run_all.bat`, `docs/*`, `report/meeting_log.md`, `report/roles_and_contributions.md`, prefilled peer forms |
