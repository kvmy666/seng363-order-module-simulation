"""Discrete-event simulation of the online-store Order Module.

Model
-----
The order module has c identical service instances, one shared FIFO queue,
and unlimited waiting room.  Base demand is 20 orders/minute.  Variant B
adds a flash sale during which the arrival rate doubles to 40 orders/minute
for a configurable window (default 20-35 minutes of a 60-minute run).

Arrivals are a non-homogeneous Poisson process with a piecewise-constant
rate lambda(t).  The process is sampled exactly by thinning: candidate
inter-arrival times are exponential with rate lambda_max = max(lambda
values), and a candidate at time t is accepted with probability
lambda(t)/lambda_max.  This is exact for a piecewise-constant NHPP.

Service times are exponential with rate mu = 6/minute.  Each customer's
service requirement is drawn when that customer arrives, before it competes
for a server.  Separate arrival and service random streams therefore give
common random numbers (CRN) for a fixed replication seed across different c:
the accepted arrival times and the per-customer service requirements do not
depend on c.

The event calendar is a heap of departure events; the next arrival comes
from a pre-generated list.  Service starts are implicit: an arrival starts
service when a server is idle, otherwise it joins the FIFO queue, and a
departure immediately pulls the oldest waiting order.

Time-weighted integrals use the right-continuous state (the value after an
event) over [0, minutes].  Wait is service_start - arrival_time, converted to
seconds, and is recorded only for orders that start service before the
horizon; orders still waiting at the horizon are right-censored.  "Served"
counts orders whose service starts before the horizon.  Thus, by construction,
arrivals = served + waiting_at_end at t = minutes.

Run the single-scenario command-line interface, for example:
    "C:\\Program Files\\Python313\\python.exe" code\\order_module_sim.py --c 5 --reps 25
"""

import argparse
import heapq
import math
import random
from collections import deque

DEFAULT_C = 5
DEFAULT_REPS = 25
DEFAULT_MINUTES = 60.0
DEFAULT_LAMBDA_BASE = 20.0
DEFAULT_MU = 6.0
DEFAULT_FLASH_START = 20.0
DEFAULT_FLASH_END = 35.0
DEFAULT_MULTIPLIER = 2.0
DEFAULT_SEED = 2027

# Two-sided 95% t quantiles for small samples.  The n = 25 case uses exactly
# t(0.975, df = 24) = 2.0639.  Values beyond df = 30 use the nearest listed
# upper bound; beyond df = 120 the standard normal value 1.96 is used.
_T975 = {
    1: 12.7062, 2: 4.3027, 3: 3.1824, 4: 2.7764, 5: 2.5706,
    6: 2.4469, 7: 2.3646, 8: 2.3060, 9: 2.2622, 10: 2.2281,
    11: 2.2010, 12: 2.1788, 13: 2.1604, 14: 2.1448, 15: 2.1314,
    16: 2.1199, 17: 2.1098, 18: 2.1009, 19: 2.0930, 20: 2.0860,
    21: 2.0796, 22: 2.0739, 23: 2.0687, 24: 2.0639, 25: 2.0595,
    26: 2.0555, 27: 2.0518, 28: 2.0484, 29: 2.0452, 30: 2.0423,
}


def t_critical_975(n):
    """Return the two-sided 95% t critical value for n observations."""
    df = n - 1
    if df <= 0:
        return 0.0
    if df in _T975:
        return _T975[df]
    if df <= 40:
        return 2.0211
    if df <= 60:
        return 2.0003
    if df <= 120:
        return 1.9799
    return 1.9600


def sample_sd(values):
    """Sample standard deviation (n - 1 denominator); 0 for n < 2."""
    n = len(values)
    if n < 2:
        return 0.0
    mean = sum(values) / float(n)
    variance = sum((value - mean) ** 2 for value in values) / float(n - 1)
    return math.sqrt(variance)


def percentile(sorted_values, p):
    """Linear-interpolated percentile on an already sorted list."""
    n = len(sorted_values)
    if n == 0:
        return 0.0
    if n == 1:
        return float(sorted_values[0])
    position = (n - 1) * p / 100.0
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return float(sorted_values[lower])
    fraction = position - lower
    return (sorted_values[lower] * (1.0 - fraction)
            + sorted_values[upper] * fraction)


def erlang_c(lam, mu, c):
    """Analytical M/M/c queue metrics using the Erlang-C formula.

    The tail term is built iteratively (a^c / c!) rather than by evaluating
    large factorials directly, so the calculation stays well-conditioned for
    c up to 8 (and beyond).  If rho >= 1 the system has no steady state and
    the result is marked unstable; Lq and Wq are returned as infinity.
    """
    if c < 1:
        raise ValueError("c must be at least 1")
    if lam <= 0.0 or mu <= 0.0:
        raise ValueError("lam and mu must be positive")
    rho = lam / (c * mu)
    if rho >= 1.0:
        return {
            "c": c, "lambda": lam, "mu": mu, "rho": rho,
            "offered_load": lam / mu, "P0": 0.0, "P_wait": 1.0,
            "Lq": math.inf, "Wq": math.inf, "W": math.inf,
            "stable": False,
        }

    offered = lam / mu
    term = 1.0
    partial = 1.0
    for k in range(1, c):
        term *= offered / k
        partial += term
    term_c = term * offered / c
    tail = term_c / (1.0 - rho)
    p0 = 1.0 / (partial + tail)
    p_wait = tail * p0
    lq = p_wait * rho / (1.0 - rho)
    wq = lq / lam
    return {
        "c": c, "lambda": lam, "mu": mu, "rho": rho,
        "offered_load": offered, "P0": p0, "P_wait": p_wait,
        "Lq": lq, "Wq": wq, "W": wq + 1.0 / mu,
        "stable": True,
    }


def generate_customers(minutes, lam_base, lam_flash, flash_start, flash_end,
                       rng_arrival, rng_service, mu):
    """Generate accepted arrivals and their pre-drawn service requirements.

    Thinning uses candidate rate lambda_max = max(lam_base, lam_flash).  At a
    candidate time t the arrival is kept with probability lambda(t)/lambda_max,
    where lambda(t) = lam_flash on [flash_start, flash_end) and lam_base
    otherwise.  A service time is drawn from the service stream immediately
    after acceptance, in arrival order, before any server competition.
    """
    lam_max = max(lam_base, lam_flash)
    if lam_max <= 0.0:
        raise ValueError("at least one arrival rate must be positive")
    customers = []
    time = 0.0
    while True:
        time += rng_arrival.expovariate(lam_max)
        if time >= minutes:
            break
        rate = lam_flash if flash_start <= time < flash_end else lam_base
        if rng_arrival.random() < rate / lam_max:
            customers.append((time, rng_service.expovariate(mu)))
    return customers


def simulate_customers(customers, c, minutes, collect_series=False):
    """Run the FIFO M/M/c event loop over pre-generated customers.

    Departure events are kept in a heap of (completion_time, server_id).
    Free server ids are kept on a stack.  The queue stores (arrival_time,
    service_time) pairs.  Metrics are exact time-weighted integrals of the
    right-continuous queue-length and busy-server step functions.
    """
    if c < 1:
        raise ValueError("c must be at least 1")
    if minutes <= 0.0:
        raise ValueError("minutes must be positive")

    waiting = deque()
    free_servers = list(range(c))
    departures = []
    busy = 0
    waits = []
    served = 0
    max_queue = 0
    queue_area = 0.0
    busy_area = 0.0
    previous_time = 0.0
    next_index = 0
    total_arrivals = len(customers)
    series = [(0.0, 0, 0)] if collect_series else None

    while True:
        next_arrival = (customers[next_index][0]
                        if next_index < total_arrivals else math.inf)
        next_departure = departures[0][0] if departures else math.inf
        if next_arrival == math.inf and next_departure == math.inf:
            break
        event_time = (next_departure if next_departure <= next_arrival
                      else next_arrival)
        if event_time >= minutes:
            break

        elapsed = event_time - previous_time
        if elapsed > 0.0:
            queue_area += len(waiting) * elapsed
            busy_area += busy * elapsed
        previous_time = event_time

        if next_departure <= next_arrival:
            _, server_id = heapq.heappop(departures)
            busy -= 1
            free_servers.append(server_id)
            if waiting:
                arrival_time, service_time = waiting.popleft()
                waits.append((event_time - arrival_time) * 60.0)
                served += 1
                busy += 1
                server_id = free_servers.pop()
                heapq.heappush(departures,
                               (event_time + service_time, server_id))
        else:
            arrival_time, service_time = customers[next_index]
            next_index += 1
            if free_servers:
                waits.append(0.0)
                served += 1
                busy += 1
                server_id = free_servers.pop()
                heapq.heappush(departures,
                               (arrival_time + service_time, server_id))
            else:
                waiting.append((arrival_time, service_time))
                if len(waiting) > max_queue:
                    max_queue = len(waiting)

        if collect_series:
            series.append((event_time, len(waiting), busy))

    remaining = minutes - previous_time
    if remaining > 0.0:
        queue_area += len(waiting) * remaining
        busy_area += busy * remaining
    if collect_series:
        series.append((minutes, len(waiting), busy))

    if served + len(waiting) != total_arrivals:
        raise RuntimeError("internal accounting error: arrivals != served + waiting")

    waits.sort()
    count = len(waits)
    return {
        "arrivals": total_arrivals,
        "served": served,
        "waiting_at_end": len(waiting),
        "mean_wait_sec": (sum(waits) / count) if count else 0.0,
        "median_wait_sec": percentile(waits, 50.0) if count else 0.0,
        "p90_wait_sec": percentile(waits, 90.0) if count else 0.0,
        "p_wait_over_30": ((sum(1 for wait in waits if wait > 30.0) / count)
                           if count else 0.0),
        "max_queue": max_queue,
        "utilization": busy_area / (c * minutes),
        "avg_queue_length": queue_area / minutes,
        "series": series,
    }


def simulate(c, minutes=DEFAULT_MINUTES, lam_base=DEFAULT_LAMBDA_BASE,
             lam_flash=None, flash_start=DEFAULT_FLASH_START,
             flash_end=DEFAULT_FLASH_END, seed=DEFAULT_SEED,
             mu=DEFAULT_MU, collect_series=False):
    """Simulate one replication with separate arrival and service streams.

    For replication seed s the arrival stream is random.Random(2*s + 1) and
    the service stream is random.Random(2*s + 2).  These streams depend only
    on s, so the same seed reproduces the same arrivals and per-customer
    service requirements for every c (common random numbers).
    """
    if lam_flash is None:
        lam_flash = lam_base
    if lam_base <= 0.0 or lam_flash < 0.0 or mu <= 0.0:
        raise ValueError("lam_base, mu must be positive and lam_flash non-negative")
    if flash_start < 0.0 or flash_end < flash_start or flash_end > minutes:
        raise ValueError("flash window must lie inside [0, minutes]")

    rng_arrival = random.Random(2 * seed + 1)
    rng_service = random.Random(2 * seed + 2)
    customers = generate_customers(
        minutes, lam_base, lam_flash, flash_start, flash_end,
        rng_arrival, rng_service, mu)
    return simulate_customers(customers, c, minutes, collect_series)


def aggregate_runs(runs):
    """Aggregate replication-level metrics into means and 95% t intervals."""
    if not runs:
        raise ValueError("runs must not be empty")
    n = len(runs)
    t_critical = t_critical_975(n)

    def mean(key):
        return sum(run[key] for run in runs) / float(n)

    wait_means = [run["mean_wait_sec"] for run in runs]
    utilizations = [run["utilization"] for run in runs]
    mean_wait = sum(wait_means) / float(n)
    mean_utilization = sum(utilizations) / float(n)
    ci_wait = (t_critical * sample_sd(wait_means) / math.sqrt(n)
               if n > 1 else 0.0)
    ci_utilization = (t_critical * sample_sd(utilizations) / math.sqrt(n)
                      if n > 1 else 0.0)

    return {
        "replications": n,
        "mean_wait_sec": mean_wait,
        "ci95_wait_sec": ci_wait,
        "median_wait_sec": mean("median_wait_sec"),
        "p90_wait_sec": mean("p90_wait_sec"),
        "p_wait_over_30": mean("p_wait_over_30"),
        "mean_max_queue": mean("max_queue"),
        "overall_max_queue": max(run["max_queue"] for run in runs),
        "mean_utilization": mean_utilization,
        "ci95_utilization": ci_utilization,
        "avg_queue_length": mean("avg_queue_length"),
        "mean_arrivals": mean("arrivals"),
        "mean_served": mean("served"),
        "mean_waiting_at_end": mean("waiting_at_end"),
    }


def build_parser():
    """Build the single-scenario command-line parser."""
    parser = argparse.ArgumentParser(
        description="Discrete-event simulation of the online-store Order "
                    "Module (variant B flash sale).")
    parser.add_argument("--c", type=int, default=DEFAULT_C,
                        help="number of service instances (default 5)")
    parser.add_argument("--reps", type=int, default=DEFAULT_REPS,
                        help="number of independent replications (default 25)")
    parser.add_argument("--minutes", type=float, default=DEFAULT_MINUTES,
                        help="simulated horizon in minutes (default 60)")
    parser.add_argument("--flash-start", type=float,
                        default=DEFAULT_FLASH_START,
                        help="flash-sale start minute (default 20)")
    parser.add_argument("--flash-end", type=float, default=DEFAULT_FLASH_END,
                        help="flash-sale end minute (default 35)")
    parser.add_argument("--multiplier", type=float, default=DEFAULT_MULTIPLIER,
                        help="flash arrival-rate multiplier (default 2)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED,
                        help="base seed; replication r uses seed + r - 1")
    parser.add_argument("--no-flash", action="store_true",
                        help="disable the flash window and run the base rate")
    return parser


def main(argv=None):
    """Run the CLI, print per-replication and aggregate results."""
    args = build_parser().parse_args(argv)
    if args.c < 1:
        raise SystemExit("--c must be at least 1")
    if args.reps < 1:
        raise SystemExit("--reps must be at least 1")
    if args.minutes <= 0.0:
        raise SystemExit("--minutes must be positive")

    if args.no_flash:
        lam_flash = DEFAULT_LAMBDA_BASE
        flash_start = 0.0
        flash_end = 0.0
        window_text = "disabled"
    else:
        if args.multiplier < 1.0:
            raise SystemExit("--multiplier must be at least 1")
        if not (0.0 <= args.flash_start < args.flash_end <= args.minutes):
            raise SystemExit(
                "flash window must satisfy 0 <= start < end <= minutes")
        lam_flash = DEFAULT_LAMBDA_BASE * args.multiplier
        flash_start = args.flash_start
        flash_end = args.flash_end
        window_text = "%.1f-%.1f min at %.1f/min" % (
            flash_start, flash_end, lam_flash)

    print("Order Module DES - c=%d, %d replications, %.1f min" %
          (args.c, args.reps, args.minutes))
    print("lambda_base=%.1f/min  mu=%.1f/min  flash=%s" %
          (DEFAULT_LAMBDA_BASE, DEFAULT_MU, window_text))
    print("Seeds: replication r uses seed %d + r - 1; "
          "arrival stream Random(2s+1), service stream Random(2s+2)." %
          args.seed)
    print("")
    print("rep   seed  arrivals  served  wait@end  mean_wait_s   util   avg_queue")
    print("-" * 78)

    runs = []
    for replication in range(1, args.reps + 1):
        seed = args.seed + replication - 1
        run = simulate(
            c=args.c, minutes=args.minutes, lam_base=DEFAULT_LAMBDA_BASE,
            lam_flash=lam_flash, flash_start=flash_start,
            flash_end=flash_end, seed=seed, mu=DEFAULT_MU)
        runs.append(run)
        print("%3d  %6d  %8d  %6d  %8d  %13.3f  %6.3f  %10.3f" %
              (replication, seed, run["arrivals"], run["served"],
               run["waiting_at_end"], run["mean_wait_sec"],
               run["utilization"], run["avg_queue_length"]))

    agg = aggregate_runs(runs)
    print("")
    print("Aggregate over %d replications" % agg["replications"])
    print("  mean wait            : %10.3f s  (95%% CI +/- %.3f)" %
          (agg["mean_wait_sec"], agg["ci95_wait_sec"]))
    print("  median wait          : %10.3f s  (mean of per-run medians)" %
          agg["median_wait_sec"])
    print("  P90 wait             : %10.3f s  (mean of per-run P90s)" %
          agg["p90_wait_sec"])
    print("  P(wait > 30 s)       : %10.4f    (mean of per-run proportions)" %
          agg["p_wait_over_30"])
    print("  mean of max queue    : %10.3f    orders" % agg["mean_max_queue"])
    print("  overall max queue    : %10d    orders" % agg["overall_max_queue"])
    print("  mean utilization     : %10.4f    (95%% CI +/- %.4f)" %
          (agg["mean_utilization"], agg["ci95_utilization"]))
    print("  time-average queue   : %10.3f    orders" % agg["avg_queue_length"])
    print("  mean arrivals        : %10.2f" % agg["mean_arrivals"])
    print("  mean served          : %10.2f" % agg["mean_served"])
    print("  mean waiting at end  : %10.2f" % agg["mean_waiting_at_end"])
    print("")
    print("Analytical M/M/c reference (steady state, same mu=%.1f/min):"
          % DEFAULT_MU)
    references = [("base %.1f/min" % DEFAULT_LAMBDA_BASE, DEFAULT_LAMBDA_BASE)]
    if not args.no_flash and lam_flash != DEFAULT_LAMBDA_BASE:
        references.append(("flash %.1f/min" % lam_flash, lam_flash))
    for label, rate in references:
        theory = erlang_c(rate, DEFAULT_MU, args.c)
        if theory["stable"]:
            print("  %-15s rho=%.4f  Lq=%.4f  Wq=%.4f min (%.3f s)  "
                  "P(wait)=%.4f" %
                  (label, theory["rho"], theory["Lq"], theory["Wq"],
                   theory["Wq"] * 60.0, theory["P_wait"]))
        else:
            print("  %-15s rho=%.4f  UNSTABLE (rho >= 1; no steady state)" %
                  (label, theory["rho"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
