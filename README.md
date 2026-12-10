# Online Store Order Module - Discrete-Event Simulation (Variant B Flash Sale)

This project simulates the order-processing module of an online store as an
M/M/c queue with `c` identical service instances, one shared FIFO queue, and
an unlimited waiting room. In the baseline, orders arrive as a Poisson process
at `lambda = 20` orders/minute and each instance processes orders at
`mu = 6` orders/minute, with exponential inter-arrival and service times.
Variant B adds a flash sale: for a 15-minute window inside each 60-minute run
the arrival rate doubles to 40 orders/minute, then returns to 20 orders/minute.
The simulation compares `c = 3, 4, 5` with the extension `c = 6, 7, 8`, using
25 independent replications per configuration, and includes a no-flash
verification against the analytical M/M/c Erlang-C formulas.

All code uses the Python 3 standard library only. No third-party packages
(SimPy, NumPy, Matplotlib, etc.) are required. The simulator uses a true
discrete-event event calendar (`heapq`) and draws exponential random variates
with `random.Random`. Charts are hand-authored SVG files.

## Team

| Member | Student ID | Main role |
|---|---|---|
| Abdulkarim Alshdukhi | 202202900 | Simulation and verification |
| Hood Saud | 202206724 | Experiments and figures |
| Naif Alanizi | 202205517 | Report and conceptual model |
| Kriem Nwaf | 202208511 | Repository, tooling, and QA |

Group size is four. **Repository:** https://github.com/kvmy666/seng363-order-module-simulation

## Headline result

Across 25 replications of 60 simulated minutes per capacity, c = 3, 4, and 5 fail the 30 s
average-wait target once the 15-minute flash sale is included. c = 6 is the cheapest
configuration that meets the 60-minute point estimate (26.53 s), but it is overloaded during
the surge (ρ_flash = 1.111), 30.8% of orders wait more than 30 s, and its 95% CI crosses 30 s.
**c = 7** is the smallest robust configuration: mean wait 5.64 s (95% CI 3.59–7.69 s), mean
utilisation 0.591, and ρ_flash = 0.952. The report recommends **c = 7** as the single static
design, with **c = 5 outside the sale and c = 7 during the flash window** as the cost-minimal
elastic alternative. All figures come from `results/summary.csv` and
`results/verification.csv`.

## Quick start on Windows

From this project folder, either double-click `run_all.bat`, or run:

```bat
"C:\Program Files\Python313\python.exe" code\run_experiments.py
```

`run_all.bat` changes to the project folder, enables UTF-8 console output,
finds a Python 3 interpreter (`py -3`, then `python`, then the full path), runs
the full study, and, if `report\build_report.py` exists, runs the report
builder. It pauses at the end so a double-click window stays open.

No third-party packages are installed or needed.

## What the program does

For every replication the simulation:

1. Generates the non-homogeneous Poisson arrival process by thinning. The
   candidate inter-arrival times are exponential with rate
   `lambda_max = max(lambda_base, lambda_flash) = 40`/minute. A candidate at
   time `t` is accepted with probability `lambda(t) / lambda_max`, where
   `lambda(t) = 40` during the flash window and `20` otherwise. This is exact
   for a piecewise-constant arrival rate.
2. Draws each accepted customer's exponential service requirement at that
   customer's arrival time, before the customer competes for a server.
3. Runs a discrete-event loop over a heap of departure events. An arrival
   starts service immediately if a server is idle; otherwise it joins the
   shared FIFO queue. A departure frees its server and immediately starts the
   oldest waiting order, if any.
4. Records the right-continuous state `(time, queue_length, busy_servers)` at
   every event and integrates queue length and busy servers exactly over
   `[0, horizon]`.
5. Stops creating arrivals at the horizon. Wait is recorded only for orders
   whose service starts before the horizon; orders still waiting at the
   horizon are right-censored. `Served` counts orders whose service starts
   before the horizon, so `arrivals = served + waiting_at_end` exactly.
6. Aggregates replication-level metrics with sample standard deviations and
   two-sided 95% t confidence intervals. For `n = 25`, the critical value is
   exactly `t(0.975, df = 24) = 2.0639`. The code uses a small t table for
   degrees of freedom 1-30, nearest t values up to 120, and 1.96 beyond that.
7. Compares the no-flash baselines with analytical M/M/c results. The
   Erlang-C implementation builds `a^c / c!` iteratively, which is numerically
   stable for `c` up to 8, and marks `rho >= 1` as unstable (no steady state).

The full study writes CSV tables, Markdown summaries, three SVG figures, and
run metadata (parameters, seeds, Python version, timestamp, runtime).

## Default parameters

| Parameter | Default |
|---|---|
| Service instances in the experiment | `c = 3, 4, 5, 6, 7, 8` |
| Replications per configuration | 25 |
| Horizon per replication | 60 minutes |
| Base arrival rate | `lambda_base = 20` orders/minute |
| Service rate per instance | `mu = 6` orders/minute |
| Flash window | `t = 20` to `35` minutes |
| Flash multiplier | 2 (`lambda_flash = 40` orders/minute) |
| Experiment base seed | 2027 |
| Verification base seed | 12027 |
| Verification configurations | no flash, `c = 5` (primary) and `c = 4` |
| Confidence level | 95% (t interval) |

Every replication starts empty and idle.

## Single-scenario CLI

`code/order_module_sim.py` runs one configuration and prints per-replication
and aggregate results:

```bat
"C:\Program Files\Python313\python.exe" code\order_module_sim.py --c 5 --reps 25
```

| Option | Meaning | Default |
|---|---|---|
| `--c` | number of service instances | 5 |
| `--reps` | number of replications | 25 |
| `--minutes` | simulated horizon in minutes | 60 |
| `--flash-start` | flash-window start minute | 20 |
| `--flash-end` | flash-window end minute | 35 |
| `--multiplier` | flash arrival-rate multiplier | 2 |
| `--seed` | base seed; replication `r` uses `seed + r - 1` | 2027 |
| `--no-flash` | disable the flash window (plain 20/min baseline) | off |

Examples:

```bat
"C:\Program Files\Python313\python.exe" code\order_module_sim.py --c 7 --reps 10 --flash-start 15 --flash-end 30
"C:\Program Files\Python313\python.exe" code\order_module_sim.py --c 5 --reps 25 --no-flash
```

To change the full study (for example, a different `c` list, replication
count, or flash window), edit the constants near the top of
`code/run_experiments.py`: `C_VALUES`, `REPLICATIONS`, `HORIZON_MIN`,
`LAMBDA_BASE`, `MU`, `FLASH_START`, `FLASH_END`, `MULTIPLIER`,
`EXPERIMENT_SEED`, and `VERIFICATION_SEED`.

## Seeds and common random numbers (CRN)

Replication `r` uses replication seed `s = base_seed + r - 1`. The simulation
creates two independent streams:

- arrivals: `random.Random(2*s + 1)`
- service times: `random.Random(2*s + 2)`

Each accepted arrival draws one service time from the service stream
immediately, in arrival order, before any server competition. Therefore, for a
fixed seed, the accepted arrival times and the per-customer service
requirements are identical across `c`. This is common random numbers: the
comparison between capacities is not confounded by different random draws.
The verification uses a separate base seed (12027) so it is independent of the
flash-sale runs.

All results are deterministic given the seeds. Re-running the pipeline
reproduces the same CSV values and SVG figures (timestamps and runtime in the
metadata naturally change).

## Output file map

| File | Contents |
|---|---|
| `results/experiments.csv` | One row per replication: `c`, replication, seed, arrivals, served, waiting at end, mean/median/P90 wait, max queue, utilization, average queue length, P(wait > 30 s). |
| `results/summary.csv` | One row per `c` (3-8) with the aggregate metrics, 95% CIs, mean/overall max queue, counts, and `rho_base` / `rho_flash`. Exact schema used by the report builder. |
| `results/summary.md` | Human-readable aggregate table plus stability notes. |
| `results/verification.csv` | No-flash baseline rows for `c = 5` and `c = 4`: simulated utilization and mean wait with CIs, theoretical rho, analytical Erlang-C Wq, and relative errors. |
| `results/verification.md` | Human-readable verification table and explanation. |
| `results/queue_series_c3.csv` ... `queue_series_c8.csv` | Replication 1 time series for each `c`: `time_min, queue_length, busy`. Queue length excludes orders in service. |
| `results/run_metadata.txt` | Parameters, Python version/executable, platform, timestamp, all seeds, RNG-stream rule, runtime. |
| `figures/queue_length_grid.svg` | 2 x 3 small multiples for `c = 3..8`; queue length vs time, flash window shaded, own y-scale per panel. |
| `figures/comparison.svg` | Three panels: mean wait with 95% CI and 30 s target (log scale), mean per-run max queue (log scale), and mean utilization with 95% CI. |
| `figures/verification.svg` | Simulated vs theoretical utilization for the no-flash `c = 5` and `c = 4` baselines, with 95% CI error bars. |
| `README.md` | This file. |
| `run_all.bat` | Windows one-click runner. |
| `.gitignore` | Ignores Python caches and local virtual environments. |

`results/` and `figures/` are populated by `code/run_experiments.py`.

## Verification: why the no-flash baseline is the right check

The flash-sale experiments intentionally have a higher average load. The
whole-run mean arrival rate is

```text
(20 * 45 + 40 * 15) / 60 = 25 orders/minute,
```

so the whole-run average load is `25 / (c * mu)`, not `20 / (c * mu)`. During
the flash window itself, `rho_flash = 40 / (c * mu)` exceeds 1 for `c = 3` to
`c = 6`, so those capacities build queues during the surge and are not
stationary M/M/c systems over the whole run. Comparing their flash-period
metrics with a single steady-state Erlang-C value would therefore be
misleading.

The correct check of the simulator and the analytical formulas is the
**no-flash baseline**:

- `c = 5`: `rho = 20 / (5 * 6) = 0.6667` (primary check, comfortably stable).
- `c = 4`: `rho = 20 / (4 * 6) = 0.8333` (second, higher-load check).

For both, the run has no flash window, so the arrival process is a plain
Poisson process at 20/minute and the M/M/c steady-state formulas apply (apart
from the start-empty transient). `results/verification.csv` reports the
simulated time-weighted utilization and mean wait with 95% CIs, the theoretical
`rho` and Erlang-C `Wq`, and relative errors:

```text
relative error = (simulated - theoretical) / theoretical * 100%.
```

Because every replication starts empty and idle, simulated mean waits are
expected to be close to or slightly below the steady-state `Wq`. Utilization
is time-weighted over the full `[0, 60]` minute horizon and should be close to
`rho`; the `c = 5` utilization is the primary check, and the verification table
reports the actual relative error and CI. Seeds are not tuned to force
agreement.

## Metric definitions and censoring

- **Queue length**: number of orders waiting in the FIFO queue only. Orders
  currently in service are not counted.
- **Busy servers**: number of servers currently processing an order.
- **Utilization**: integral of busy-server count over `[0, H]`, divided by
  `c * H`. This is the time-average fraction of instances that are busy.
- **Average queue length**: integral of queue length over `[0, H]`, divided by
  `H`.
- **Wait**: service start time minus arrival time, in seconds. A wait is
  recorded only if service starts before `t = H` (60 minutes). Orders still in
  the queue at the horizon are right-censored; their eventual waits are not
  observed.
- **Served**: number of orders whose service starts before `t = H`. With this
  definition, `arrivals = served + waiting_at_end`.
- **Waiting at end**: queue length at `t = H` (orders not yet in service).
- **Max queue**: maximum queue length observed during the run.
- **Median and P90 wait**: per-replication percentiles using linear
  interpolation on the sorted observed waits. The summary table reports the
  mean of the per-run medians/P90s over the 25 replications.
- **P(wait > 30 s)**: fraction of observed waits strictly greater than 30
  seconds in a replication. The summary table reports the mean of the per-run
  fractions.
- **Mean wait and mean utilization CIs**: two-sided 95% t intervals across
  replications, using sample standard deviation and `t(0.975, df = n - 1)`.
  For `n = 25`, `t = 2.0639`.

## Building the report

The report builder is included. From the project folder, run:

```bat
"C:\Program Files\Python313\python.exe" report\build_report.py
```

Then open `report\Order_Module_Report.html` in Edge or Chrome and print it to PDF
(A4, margins default, background graphics on). The builder reads
`results/summary.csv` and `results/verification.csv`; it never invents numbers.

## Reproducibility and evidence notes

- Python 3 standard library only; no pip install step.
- Deterministic given the recorded seeds.
- The pipeline prints a runtime and records it in `results/run_metadata.txt`.
- Intended as simulation evidence for the P2/P3 sections of the group report.
- Team names and student IDs are recorded in the Team section above; replace the
  GitHub repository placeholder before submission.

## File tree

```text
order_module_project/
  code/
    order_module_sim.py       # DES model, Erlang-C, single-scenario CLI
    run_experiments.py        # full study, aggregation, CSV/MD/SVG output
    svg_charts.py             # reusable stdlib SVG helpers
  results/
    experiments.csv           # generated: one row per replication
    summary.csv               # generated: aggregate per c
    summary.md                # generated: human-readable summary
    verification.csv          # generated: no-flash c=5 and c=4 baselines
    verification.md           # generated: verification explanation
    queue_series_c3.csv       # generated: rep 1 series for c=3
    queue_series_c4.csv       # generated: rep 1 series for c=4
    queue_series_c5.csv       # generated: rep 1 series for c=5
    queue_series_c6.csv       # generated: rep 1 series for c=6
    queue_series_c7.csv       # generated: rep 1 series for c=7
    queue_series_c8.csv       # generated: rep 1 series for c=8
    run_metadata.txt          # generated: parameters, seeds, runtime
  figures/
    queue_length_grid.svg     # generated: 2 x 3 queue-length panels
    comparison.svg            # generated: wait / max queue / utilization
    verification.svg          # generated: sim vs theory utilization
  report/
    build_report.py           # self-contained HTML/Markdown report builder
    Order_Module_Report.md    # generated report source
    Order_Module_Report.html  # generated printable report
    Order_Module_Report.pdf   # 8-page A4 submission PDF
    assets/model_diagram.svg  # conceptual model figure (P1)
    meeting_log.md            # four-meeting log template (complete commit links)
    roles_and_contributions.md
    peer_rating_Abdulkarim.md # prefilled per-rater peer forms
    peer_rating_Hood.md
    peer_rating_Naif.md
    peer_rating_Kriem.md
    peer_rating_form_template.md
    peer_rating_form_template.csv
  docs/
    git_workflow.md           # repository/branch/commit evidence guide
    submission_checklist.md   # rubric and submission checklist
  README.md
  run_all.bat
  .gitignore
```

## Troubleshooting

- **Python not found**: use `py -3 code\run_experiments.py` or the full path
  `"C:\Program Files\Python313\python.exe" code\run_experiments.py`.
- **`py` opens the Microsoft Store**: use the full path above, or `python` if
  a real Python 3 is on PATH.
- **`run_all.bat` closes immediately**: it is designed to pause at the end.
  Run it from a command prompt to see all messages.
- **Figures do not render**: open the SVG files in a modern browser. They are
  plain XML with inline fonts and no external resources.
- **CSV columns**: do not rename or reorder columns in `summary.csv`,
  `experiments.csv`, or `verification.csv`; the report builder depends on the
  exact headers.
- **Runtime**: the full study is light (about 225,000 arrivals in total) and
  should finish in a few seconds on a normal laptop. The actual runtime is
  printed and stored in `results/run_metadata.txt`.
