# Git / GitHub Workflow for P4

This guide is for the **Order Module Simulation (Variant B)** project. It assumes Windows,
Git for Windows, and one GitHub repository for the whole group. The goal is a repository
where every member has substantive commits, the report and numbers are reproducible, and
the marker can audit the history.

## 1. Create the repository and push this folder

Create an **empty** repository on GitHub (do not let GitHub add a README or `.gitignore`,
because this folder already contains them), then from the project folder:

```bat
cd "C:\Users\krom3\Desktop\2027 last semester\simulation\order_module_project"
git init
git add .
git commit -m "Initial project skeleton: code, results, figures, report, docs"
git branch -M main
git remote add origin https://github.com/<your-account>/<repo-name>.git
git push -u origin main
```

If Git asks for your identity:

```bat
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Do **not** commit secrets, tokens, or personal data. The repository may be public or private
according to the course rules; if private, add the instructor/marker as a collaborator.

## 2. Branch model

Use **branch-per-member** for simplicity, or **feature branches** if members touch the same
area. Never work directly on `main` for substantive changes.

```bat
git switch main
git pull
git switch -c feature/simulation
```

Name branches by deliverable, for example:

- `feature/model` — P1 model diagram and assumptions
- `feature/simulation` — DES engine, thinning, CRN
- `feature/experiments` — run driver, summary CSVs, figures
- `feature/report` — report builder and final PDF
- `feature/repo-tooling` — README, `run_all.bat`, docs, checklist

Commit in small, meaningful steps:

```bat
git status
git add code/order_module_sim.py results/verification.csv
git commit -m "P2: add heap event loop, thinning, and baseline verification"
git push -u origin feature/simulation
```

## 3. Suggested substantive commit sequence per role

Aim for **three to five substantive commits per member**, not one giant commit and not only
report typos.

**Simulation/verification lead**

1. `P2: add order/server state and heapq event calendar`
2. `P2: add thinning, FIFO service start, and departure scheduling`
3. `P2: add CRN streams, fixed seeds, and right-censoring`
4. `P2: add baseline M/M/c verification and relative-error checks`

**Experiments/figures lead**

1. `P3: add 25x60 experiment driver for c=3..8`
2. `P3: write summary.csv and queue_series_c*.csv`
3. `P3: add queue-length grid and comparison SVGs`
4. `P3: fix figure labels, legends, and grayscale readability`

**Report/conceptual-model lead**

1. `P1: add conceptual model diagram and rho calculations`
2. `P2: add event table, code excerpt, and verification section`
3. `P3: add results table, figures, and recommendation`
4. `Report: add self-contained HTML builder and A4 print styling`
5. `Report: final consistency pass against summary.csv and verification.csv`

**Repository/tooling/QA lead**

1. `Repo: add README, folder layout, and .gitignore`
2. `Repo: add run_all.bat and reproduction instructions`
3. `Docs: add git workflow and submission checklist`
4. `Team: add meeting log, roles, and peer-rating templates`
5. `QA: audit all members' commits and final PDF`

## 4. Review and merge

Push the branch and ask at least one teammate to review it. The submitted repository uses the
reviewed-feature-branch flow: after review, merge into `main` with a merge commit and push.

```bat
git switch main
git merge --no-ff feature/simulation -m "Merge P2 simulation and verification"
git push origin main
```

The branch name and merge commit are the evidence, and the review decision is recorded in
`report/meeting_log.md`. If the team uses GitHub pull requests, the equivalent flow is:

```bat
git push -u origin feature/simulation
gh pr create --base main --head feature/simulation --title "P2 simulation and verification" --body "Adds the DES engine, thinning, CRN, and verification outputs."
```

A reviewer should check out the branch, run `run_all.bat` and `python report\build_report.py`,
confirm the CSV columns are unchanged, and compare the report numbers with the CSVs. Approve
and merge:

```bat
gh pr review --approve
gh pr merge --merge --delete-branch
```

If `gh` is unavailable, do the same through the GitHub web interface. Do not merge your own
unreviewed work unless the group has explicitly agreed.

## 5. Evidence to capture

The P4 mark depends on visible evidence. Capture:

- Feature-branch names and merge commits for each member.
- Pull-request links if the team used GitHub PRs.
- Commit hashes for each member.
- The branch that delivered each P1–P4 component.
- `git shortlog -sne --all` output (commit counts by author).
- A final tag, e.g. `v1.0-submission`.

Put representative hashes/links in `report/roles_and_contributions.md` and summarise them in
report §4.2. The meeting log records the same commit evidence.

Useful commands:

```bat
git log --oneline --graph --decorate --all
git log --all --author="Member Name" --oneline
git shortlog -sne --all
git diff main...feature/simulation --stat
```

On GitHub, the **Insights → Contributors** page and the PR history provide the same evidence
in a form the marker can inspect.

## 6. .gitignore guidance

The team’s stated choice: **exclude generated Python caches but commit `results/` and
`figures/` intentionally.** This means the submitted report can be rebuilt and the exact
numbers inspected without rerunning the experiment. `run_all.bat` and
`code/run_experiments.py` still regenerate the same files deterministically from the
recorded seeds.

Suggested `.gitignore`:

```gitignore
__pycache__/
*.py[cod]
.venv/
.vscode/
.idea/
.DS_Store
Thumbs.db
```

Do not ignore `results/` or `figures/` under this choice. If the team instead decides to
regenerate them, ignore `results/*.csv` and `figures/*.svg` and state that choice in the
report; in that case `run_all.bat` must run before `report/build_report.py` on a clean
checkout.

## 7. Verify every member committed

From the repository root:

```bat
git shortlog -sne --all
git log --all --author="Abdulkarim Alshdukhi" --oneline
git log --all --author="Hood Saud" --oneline
git log --all --author="Naif Alanizi" --oneline
git log --all --author="Kriem Nwaf" --oneline
```

Every member should appear with substantive commits in their area. If someone only has
report typo commits, ask them to take ownership of a concrete code/experiment/documentation
task and commit it. Record the results in the roles/contributions file.

## 8. Final commit checklist

- [ ] `git status` is clean; no unintended files, caches, or secrets staged.
- [ ] `run_all.bat` succeeds from the project root.
- [ ] `python report\build_report.py` succeeds and writes both report files.
- [ ] `results/summary.csv` and `results/verification.csv` are committed and unedited.
- [ ] Figures are committed and referenced by the report.
- [ ] Every member has substantive commits; hashes/links are in the roles file.
- [ ] Report is 5–8 A4 pages, placeholders replaced, repository link filled.
- [ ] Peer-rating forms are completed privately (not committed with sensitive comments).
- [ ] Final PDF exported from the self-contained HTML with background graphics.
- [ ] Tag and push the submission:

```bat
git tag -a v1.0-submission -m "Final submission"
git push origin main --tags
```
