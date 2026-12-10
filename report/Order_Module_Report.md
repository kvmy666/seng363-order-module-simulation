**SENG 363 Software Modeling and Simulation — Group Project**

# Order Module Checkout Simulation: Choosing Capacity for a Flash-Sale Surge (Variant B)

A discrete-event study of one shared FIFO queue with c identical servers, a 15-minute flash sale, and a 30-second average-wait target

| Field | Detail |
| --- | --- |
| Group members | Abdulkarim Alshdukhi — 202202900; Hood Saud — 202206724 |
|  | Naif Alanizi — 202205517; Kriem Nwaf — 202208511 |
| Date / repository | 10 December 2026 · https://github.com/kvmy666/seng363-order-module-simulation |
| Variant | B — 15-minute flash sale at 2× base arrival rate |

> AI assistance: The team used an AI assistant (Kilo) for code scaffolding, SVG chart generation, and drafting/editing the report. The simulation pipeline was executed with the commands in Appendix B, and every reported number comes directly from results/summary.csv and results/verification.csv; no result was hand-edited.

## Executive summary

The checkout order module receives Poisson arrivals at 20 orders/min, rising to 40 orders/min for a 15-minute flash sale (20–35 min) and returning to the base rate afterwards. One shared FIFO queue feeds c identical exponential servers, each at μ=6 orders/min. The team built a Python 3 standard-library discrete-event simulation, verified it against the analytical M/M/c model at base load, and ran 25 replications of 60 simulated minutes for c = 3, 4, 5, 6, 7, 8 with common random numbers.

The static recommendation is c=7: mean wait 5.64 s (95% CI ± 2.05 s), mean utilisation 0.591, and ρ_flash = 0.952, so ρ_flash < 1 is true. At the c=5 baseline, simulated utilisation is 0.663 against ρ = 0.6667, and mean wait is 2.08 s against the analytical M/M/c Wq of 1.96 s. The utilisation relative error is -0.5%. The wait relative error is 6.0%. The literal point-estimate minimum is c=6 (26.53 s, 95% CI ± 5.84 s), but it is overloaded during the flash surge (ρ_flash = 1.111) and its upper confidence limit is 32.37 s, so it does not establish the 30 s target with confidence. c=7 is the smallest capacity that is stable throughout the surge and keeps the whole 95% interval below 30 s. If capacity can be changed during the sale, running c=5 outside the flash window and c=7 during the 15-minute surge is the cost-minimal policy; c=7 remains the single static recommendation.

## 1. P1 — Queuing model

### 1.1 System description and assumptions

The model is M/M/c with a time-varying arrival rate: Poisson arrivals with piecewise-constant λ(t); c identical servers with i.i.d. exponential service at μ = 6/min; one shared FIFO queue of unlimited capacity; empty start; no priorities, balking, reneging, or jockeying; and independent arrival and service streams. The flash sale doubles λ for 15 minutes in the middle of the 60-minute run.

### 1.2 Entities, state variables, and events

**Entities.** The model contains orders (arrival time, pre-drawn service requirement, service-start time), servers (idle or busy, with a completion event), the FIFO queue, and the event calendar. The event calendar is the simulation’s only source of time advance: there is no fixed time step.

**State variables.** At simulated time t the system state is:

- t, Lq(t) (waiting orders), B(t) (busy servers, 0 ≤ B(t) ≤ c), and the arrival-rate regime λ(t) (base 20/min or flash 40/min).
- Cumulative arrivals, departures, censored orders at t = 60, wait samples, and the maximum queue length.
- Time integrals ∫Lq(t)dt and ∫B(t)dt for the time-average queue length and utilisation.

**Table 1. Events, their effect on the system state, and the statistics updated.**

| Event | Effect on state | Statistics updated |
| --- | --- | --- |
| Order arrival | If B < c, increment B and start service; otherwise increment Lq. The accepted arrival schedule is prepared in advance by thinning. | Arrival count; immediate wait sample if service starts at once; queue-length integral. |
| Service start (implicit) | Decrement Lq (if the order waited), increment B, record wait W = start − arrival. | Wait samples and wait integral; queue and busy-time integrals. |
| Service completion | Decrement B; if Lq > 0, remove the FIFO head and start it at the same simulated time; schedule its completion. | Departure count; busy time; next wait sample; queue-length integral. |
| Rate change at 20/35 min | The λ(t) used by the thinning test switches between 20/min and 40/min. No separate runtime event is required because each candidate uses the rate at its proposed time. | No direct statistic; it changes which thinning candidates are accepted. |
| End of simulation | Stop the event loop at t = 60; record orders still waiting as censored. | Horizon marker, waiting-at-end count, final integrals. |

### 1.3 Event list and conceptual diagram

The future event list (FEL) merges the next pre-generated arrival with a binary min-heap of service completions, ordered by (time, priority, sequence). The loop pops the earliest timestamp, advances the clock, and processes the event; ties are deterministic, with departures before arrivals at equal times. Figure 1 shows the model, rate timeline, and event/state panels.

### 1.4 Baseline utilisation and flash-sale load

For a stable M/M/c queue, ρ = λ/(cμ). At base load λ = 20/min and μ = 6/min; during the sale λ = 40/min. Table 2 gives the exact base and flash loads. ρ < 1 is necessary for stability; at ρ ≥ 1 demand meets or exceeds capacity and the queue grows without bound over time. Thus c=3 is unstable at base load, c=4 is stable but heavy, and c=5 has headroom. During the sale c ≤ 6 is overloaded; c=7 is the first configuration below 1 (20/21 ≈ 0.952), and c=8’s flash load equals c=4’s base load (5/6). A 15-minute overload can still meet a 60-minute average target, so the plan extends to c=6–8.

**Table 2. Utilisation at base load and during the flash sale. Base columns cover the three core configurations; flash columns cover all tested c.**

| c | ρ_base | Exact | Base status | ρ_flash | Exact | Flash status |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 1.111… | 10/9 | Unstable (ρ > 1) | 2.222… | 20/9 | Severe overload |
| 4 | 0.833… | 5/6 | Stable, heavy | 1.667… | 5/3 | Overload |
| 5 | 0.667… | 2/3 | Stable, headroom | 1.333… | 4/3 | Overload |
| 6 | — | — | Extension | 1.111… | 10/9 | Slight overload |
| 7 | — | — | Extension | 0.952… | 20/21 | Stable |
| 8 | — | — | Extension | 0.833… | 5/6 | Stable |

![Figure 1. Conceptual model of the order module: Poisson arrivals with a piecewise-constant rate, one shared FIFO queue, c identical exponential servers, and departures. The inset timeline shows the 20/min base load, the 40/min flash sale from 20 to 35 min, and the return to 20/min.](assets/model_diagram.svg)

*Figure 1. Conceptual model of the order module: Poisson arrivals with a piecewise-constant rate, one shared FIFO queue, c identical exponential servers, and departures. The inset timeline shows the 20/min base load, the 40/min flash sale from 20 to 35 min, and the return to 20/min.*

## 2. P2 — Discrete-event implementation and verification

The simulation is Python 3 standard library only. `code/order_module_sim.py` contains the engine and `code/run_experiments.py` drives the replications and writes `results/`.

### 2.1 Engine and event logic

The engine is a true discrete-event simulation: simulated time jumps from event to event, with no time-stepping. The accepted arrival schedule for [0, 60] is generated first by thinning; each accepted order carries its pre-drawn service requirement. The runtime loop then merges that sorted arrival schedule with a heap of service-completion events. This two-phase design keeps the exogenous arrival stream identical across c (common random numbers) and avoids resampling at the 20- and 35-minute rate switches.

- **Initialisation:** t = 0, servers idle, FIFO empty; generate the accepted arrival schedule; merge the first arrival with the (initially empty) departure heap; stop at t = 60.
- **Arrival:** pull the next accepted order; start service immediately if a server is idle, otherwise enqueue it in FIFO order.
- **Completion:** free the server and start the FIFO head at the same simulated time; at t = 60 stop and censor orders still waiting.

A simplified excerpt of the runtime event merge is shown below; the thinning helper is described in §2.2 and the full implementation is in `code/order_module_sim.py`.

```python
while True:
    next_arrival = arrivals[i][0] if i < len(arrivals) else HORIZON + 1
    next_departure = departures[0][0] if departures else HORIZON + 1
    if next_arrival > HORIZON and next_departure > HORIZON:
        break
    t = min(next_arrival, next_departure)
    if t >= HORIZON:
        break
    if next_departure <= next_arrival:          # departures win ties
        _, server = heapq.heappop(departures)
        busy -= 1
        free_servers.append(server)
        if waiting:
            start_service(waiting.popleft(), free_servers.pop(), t)
    else:
        order = arrivals[i]
        i += 1
        if free_servers:
            start_service(order, free_servers.pop(), t)
        else:
            waiting.append(order)
```

### 2.2 Arrival thinning

Candidates come from a homogeneous Poisson process at λ_max = 40/min; a candidate at time t is accepted with probability λ(t)/40. The accepted points form a non-homogeneous Poisson process with intensity λ(t). Because λ(t) is piecewise constant, evaluating it at the proposed time is exact at the 20- and 35-minute boundaries; rejected candidates cost only a random draw. Service requirements are drawn independently from `expovariate(6)` and stored with each order at arrival.

### 2.3 Random streams, reproducibility, and censoring

Arrival and service streams are separate `random.Random` instances with fixed seeds per replication. The same seeds are used for every c, so common random numbers offer the same orders and service requirements to each capacity; differences are not confounded by different draws. There is no separate warm-up—the first 20 base-load minutes are part of the 60-minute scenario and all statistics. Orders still waiting at t = 60 are right-censored: their waits are excluded from the mean and counted in `mean_waiting_at_end`, which makes the reported mean a lower bound for an overloaded c.

### 2.4 Verification against the analytical model

Verification uses the baseline λ = 20 orders/min, where exact M/M/c results exist. Table 3 compares simulated utilisation and mean wait with the values in `results/verification.csv`; Appendix B points to the full-size chart in `figures/verification.svg`. The flash experiments run at a higher average load, so the baseline rows—not the P3 results—are the correct check of P1.

**Table 3. Verification at base load: simulated utilisation and mean wait versus the analytical M/M/c values supplied in results/verification.csv.**

| c | Sim. utilisation ± 95% CI | Theoretical ρ | Util. rel. error | Sim. mean wait (s) ± 95% CI | Theoretical Wq (s) | Wait rel. error |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 0.663 ± 0.01 | 0.6667 | -0.5% | 2.08 ± 0.34 | 1.96 | 6.0% |
| 4 | 0.828 ± 0.02 | 0.8333 | -0.7% | 9.13 ± 1.56 | 9.87 | -7.5% |

At c=5 (ρ = 0.6667), simulated utilisation is 0.663 (95% CI ± 0.01, error -0.5%) and mean wait is 2.08 s (95% CI ± 0.34, error 6.0% against Wq = 1.96 s). The utilisation CI contains ρ and the wait CI contains Wq. The utilisation error is inside the 5% tolerance, supporting the event logic and utilisation integral.

At c=4 (ρ = 0.8333), utilisation is 0.828 (95% CI ± 0.02, error -0.7%) and mean wait is 9.13 s against 9.87 s (error -7.5%); its heavier load makes c=4 a stricter test. The utilisation CI contains ρ and the wait CI contains Wq.

> Automated check: all 2 stable row(s) are within the 5% utilisation tolerance (max |error| 0.7%). Wait errors range -7.5–6.0%.

## 3. P3 — Experiments, results, and recommendation

### 3.1 Design and metrics

The experiment covers c = 3, 4, 5, 6, 7, 8. The core configurations are c = 3, 4, 5. Configurations above c=5 are an extension that tests whether extra capacity absorbs the flash surge. Each uses 25 replications of 60 simulated minutes with fixed seeds and common random numbers. Every run starts empty, applies 20 min base load, 15 min flash sale, then base load to t = 60.

- **Mean wait:** average of start − arrival over orders served in [0, 60], with a 95% CI.
- **Queue:** mean of per-run maximum Lq and the overall maximum over all runs.
- **Utilisation and tail:** time-weighted B(t)/c and the share of waits above 30 s.
- **Average queue and load:** time-average Lq(t), and analytical ρ_flash = 40/(6c).

Simulation numbers come from `results/summary.csv` and `results/queue_series_c*.csv`.

### 3.2 Results

**Table 4. Simulation results for 25 replications of 60 simulated minutes. Mean wait uses orders that start service before t=60. The highlighted row is the recommended static configuration (stable through the surge and 95% CI below 30 s); c=6 is the lowest mean-wait point estimate but is overloaded during the sale.**

| c | Mean wait (s) ± 95% CI | P(wait > 30 s) | Mean max queue | Overall max queue | Utilisation ± 95% CI | Avg queue length | ρ_flash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | 506.57 ± 16.01 | 92.8% | 423.1 | 502 | 0.994 ± <0.01 | 224.32 | 2.222 |
| 4 | 265.89 ± 19.05 | 70.2% | 246.5 | 303 | 0.939 ± 0.01 | 108.94 | 1.667 |
| 5 | 90.57 ± 12.39 | 52.9% | 152.9 | 213 | 0.827 ± 0.01 | 37.81 | 1.333 |
| 6 | 26.53 ± 5.84 | 30.8% | 70.6 | 125 | 0.690 ± 0.01 | 11.09 | 1.111 |
| **7** | **5.64 ± 2.05** | **5.2%** | **26.3** | **58** | **0.591 ± 0.01** | **2.36** | **0.952** |
| 8 | 1.37 ± 0.36 | 0.3% | 15.6 | 36 | 0.517 ± 0.01 | 0.57 | 0.833 |

Figure 2 shows the flash-sale build-up (20–35 min) and drain. The largest mean maximum queue is at c=3 (423.1 orders); c=3 also has the highest analytical flash load (2.222). Censoring makes the reported wait a lower bound. c=7 and c=8 have ρ_flash < 1 and bounded queues in expectation, while c=3, 4, 5 and 6 are overloaded during the sale and accumulate a transient backlog.

Figure 3 shows the capacity trade-off against the 30 s target: the recommended point c=7 sits below the line, and utilisation falls as capacity rises, so extra servers buy shorter waits at the cost of idle capacity.

Changing from c=7 to c=8 moves the mean wait from 5.64 s to 1.37 s and mean utilisation from 0.591 to 0.517; Table 4 makes that trade-off explicit for the next increment.

### 3.3 Recommendation

We recommend c=7 as the static configuration: mean wait 5.64 s (95% CI ± 2.05 s), mean utilisation 0.591, and ρ_flash = 0.952. This is the smallest capacity that is stable during the flash sale (ρ_flash < 1) and keeps the whole 95% confidence interval for the mean wait below the 30 s target. The literal point-estimate rule (smallest mean wait below 30 s) would choose c=6: 26.53 s (95% CI ± 5.84 s), but that capacity is overloaded during the 15-minute surge (ρ_flash = 1.111), its upper confidence limit is 32.37 s, and 30.8% of orders wait more than 30 s. We therefore do not recommend it for a flash-sale design. The entire 95% confidence interval lies below 30 s, so the target is met with statistical margin at this replication count.

At c=7, 5.2% of recorded orders waited more than 30 s and the mean number still waiting at t=60 is 0.00; those figures expose the tail and censored workload that the average hides.

Because ρ_flash = 0.952 < 1, the recommended capacity is stable during the flash window as well; no emergency server is required by this model.

If staffing can change during the sale, the cost-minimal policy is c=5 outside the flash window and c=7 during the 20–35 min surge. The no-flash baseline verifies c=5 at mean wait 2.08 s and ρ=0.667, while the surge run at c=7 has ρ_flash=0.952. This avoids paying for surge capacity for the full hour; the single static recommendation remains c=7.

The recommendation is robustness-first rather than wait-minimal: c=7 is the smallest capacity that eliminates the surge overload. c=8 would reduce the mean wait from 5.64 s to 1.37 s but lower mean utilisation from 0.591 to 0.517; the additional idle capacity is not justified by the 30 s target.

![Figure 2. Queue length over simulated time for each capacity, from results/queue_series_c*.csv. The sale begins at 20 min and ends at 35 min; the vertical growth and later drain are the flash-sale signature.](../figures/queue_length_grid.svg)

*Figure 2. Queue length over simulated time for each capacity, from results/queue_series_c*.csv. The sale begins at 20 min and ends at 35 min; the vertical growth and later drain are the flash-sale signature.*

![Figure 3. Comparison of mean wait and utilisation by capacity, including the 30 s wait target, from results/summary.csv and figures/comparison.svg.](../figures/comparison.svg)

*Figure 3. Comparison of mean wait and utilisation by capacity, including the 30 s wait target, from results/summary.csv and figures/comparison.svg.*

## 4. P4 — Tools, repository practice, and teamwork

### 4.1 Tool justification

Table 5 compares the realistic options. The team optimised for transparency, zero installation risk, and Git-reviewable artefacts rather than animation.

**Table 5. Tool comparison and the team’s decision.**

| Tool | Strengths for this project | Limitations | Decision |
| --- | --- | --- | --- |
| Python 3 standard library (custom DES) | Free and preinstalled; transparent event loop; exact thinning; no dependency or version risk; easy line-by-line Git review; full control of CRN and statistics. | More code to write; no built-in animation or statistical library; the team owns correctness. | Chosen |
| SimPy | Mature process-oriented DES; concise generator syntax. | Requires pip install and version pinning; hides the future event list; less direct mapping to the P1 event table. | Not used |
| MATLAB | Strong numerical and statistical tooling; familiar from coursework. | Licence required; less portable across lab machines; still needs a custom event loop. | Not used |
| AnyLogic | Visual modelling, animation, and built-in experiment tools. | Heavy and licensed; binary model files diff poorly in Git; overkill for an M/M/c study. | Not used |

The standard-library engine keeps every event explicit for P1 and P2, avoids install risk, and is easy to diff; the alternatives either hide the FEL, need a licence, or are hard to version.

### 4.2 Repository workflow and evidence

All work is in one GitHub repository (link on the cover). Each member works on a feature branch that is reviewed by the team and merged into `main` with `--no-ff`; the branch names and commit hashes are recorded in `report/roles_and_contributions.md`, and the review decisions are in `report/meeting_log.md`. Commands, branch rules, and .gitignore guidance are in `docs/git_workflow.md`. The team commits `results/` and `figures/` intentionally so the report and exact numbers can be inspected; `run_all.bat` still regenerates them deterministically.

### 4.3 Teamwork, meetings, and peer rating

Roles in `report/roles_and_contributions.md` cover simulation/verification, experiments/figures, report/conceptual model, and repository/tooling; every member makes substantive commits in their area.

Four working meetings covered scope and variant, model and verification, experiments and figures, and final review. The recorded decisions include Variant B, the Python standard-library engine, λ = 20/40, μ = 6, the 20–35 min flash window, 25 replications of 60 minutes, c = 3,…,8, baseline verification, and the final recommendation. Appendix A summarises the log; the full record is `report/meeting_log.md`, with per-member commit evidence recorded in `report/roles_and_contributions.md`. Peer rating uses the four prefilled forms `report/peer_rating_<name>.md` and the combined CSV: each member rates the other three privately on five 1–5 criteria, with no self-rating.

## 5. Limitations

- **Horizon and right-censoring:** orders still waiting at 60 min are excluded from the mean wait, which flatters overloaded configurations; for c=3 the reported mean is a lower bound. Read `mean_waiting_at_end` with the average.
- **Fixed scenario and exponential assumptions:** one 20–35 min sale and an empty start; independent exponential arrivals and service. Different sale timing, bursty arrivals, or order-dependent service would change the backlog and could change the recommendation.
- **Scope of Variant B:** no balking, reneging, priority, payment queue, or server failures; those features would require additional state and events.
- **Input and statistical risk:** λ = 20/40 and μ = 6 are assumed inputs, and 25 replications quantify simulation noise under the model, not input uncertainty. CRN improves comparisons but does not remove censoring bias.
- **Target interpretation:** the recommendation meets a 60-minute average-wait target; it does not guarantee that every order waits under 30 s. P(wait > 30 s) is the relevant tail-risk measure.

## 6. Grading map

**Table 6. Mapping of rubric items to report sections and repository evidence.**

| Rubric item | Where addressed | Repository evidence |
| --- | --- | --- |
| P1 — Conceptual model | Section 1; Figure 1; Tables 1–2 | report/assets/model_diagram.svg; report/Order_Module_Report.html |
| P2 — DES implementation and verification | Section 2; Table 3 | code/*.py; results/verification.csv; figures/verification.svg |
| P3 — Experiments and recommendation | Section 3; Table 4; Figures 2–3 | results/*.csv; figures/queue_length_grid.svg; figures/comparison.svg |
| P4 — Repository, tools, and teamwork | Section 4; Appendices A–C | README.md; run_all.bat; docs/*; report/meeting_log.md; report/roles_and_contributions.md; peer forms |

## Appendix A — Meeting log summary

The full record is `report/meeting_log.md`; per-member commit hashes, branch names, and repository links are recorded in `report/roles_and_contributions.md`.

**Table A1. Four-meeting summary. Commit evidence is recorded in the team log and roles file referenced above.**

| Meeting/date | Focus | Decisions and actions |
| --- | --- | --- |
| 1 — 23 Nov 2026 | Scope and variant | Variant B; Python 3 stdlib; one FIFO queue; four roles assigned. Evidence: meeting log and roles file. |
| 2 — 30 Nov 2026 | Model and verification | λ = 20/40, μ = 6, flash 20–35 min; 25×60 min; c = 3,…,8; CRN; verify c=4 and c=5; censor at 60. Evidence: meeting log and roles file. |
| 3 — 7 Dec 2026 | Experiments and figures | Final seeds; table/figure set; c=7 is the smallest robust capacity (c=6 meets the point estimate but is surge-overloaded); 5–8 pages. Evidence: meeting log and roles file. |
| 4 — 10 Dec 2026 | Final review | Freeze results; audit every member’s commits; peer forms; AI note; A4 PDF; submit repository. Evidence: meeting log and roles file. |

## Appendix B — Reproduction commands and file map

Reproduction: run `run_all.bat` (or `python code\run_experiments.py` then `python report\build_report.py`) and print `Order_Module_Report.html` to A4 PDF with background graphics. The full-size verification chart is `figures/verification.svg`; Table 3 gives the numerical check. File map: `code/`, `results/`, `figures/`, `report/`, `docs/`, `README.md`, `run_all.bat`.

## Appendix C — Peer-rating process

Each member rates the other three privately on five 1–5 criteria; no self-ratings.
