"""Run the complete Order Module simulation study and write all artefacts.

The study:
  * flash-sale experiments: 25 replications x 60 min for c = 3..8, with
    lambda_base = 20/min and lambda_flash = 40/min from 20 to 35 min;
  * baseline verification: no flash, 25 replications x 60 min for c = 5
    (primary) and c = 4 (second check);
  * CSV tables (per replication, aggregates, verification);
  * Markdown summaries;
  * three hand-authored SVG figures;
  * run metadata including parameters, seeds, Python version, and runtime.

Standard library only.  Run from the project folder:
    "C:\\Program Files\\Python313\\python.exe" code\\run_experiments.py
"""

import csv
import datetime
import math
import platform
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import svg_charts as svg
from order_module_sim import aggregate_runs, erlang_c, simulate

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RESULTS_DIR = PROJECT_DIR / "results"
FIGURES_DIR = PROJECT_DIR / "figures"

C_VALUES = (3, 4, 5, 6, 7, 8)
REPLICATIONS = 25
HORIZON_MIN = 60.0
LAMBDA_BASE = 20.0
MU = 6.0
FLASH_START = 20.0
FLASH_END = 35.0
MULTIPLIER = 2.0
LAMBDA_FLASH = LAMBDA_BASE * MULTIPLIER

EXPERIMENT_SEED = 2027
VERIFICATION_SEED = 12027
VERIFICATION_C_VALUES = (5, 4)

SUMMARY_HEADER = [
    "c", "replications", "horizon_min", "lambda_base", "lambda_flash",
    "flash_start_min", "flash_end_min", "mean_wait_sec", "ci95_wait_sec",
    "median_wait_sec", "p90_wait_sec", "p_wait_over_30", "mean_max_queue",
    "overall_max_queue", "mean_utilization", "ci95_utilization",
    "avg_queue_length", "mean_arrivals", "mean_served", "mean_waiting_at_end",
    "rho_base", "rho_flash",
]

EXPERIMENT_HEADER = [
    "c", "replication", "seed", "arrivals", "served", "waiting_at_end",
    "mean_wait_sec", "median_wait_sec", "p90_wait_sec", "max_queue",
    "utilization", "avg_queue_length", "p_wait_over_30",
]

VERIFICATION_HEADER = [
    "c", "replications", "horizon_min", "mean_utilization",
    "ci95_utilization", "theoretical_rho", "relative_error_utilization",
    "mean_wait_sec", "ci95_wait_sec", "theoretical_wait_sec",
    "relative_error_wait",
]


def _f6(value):
    return "%.6f" % value


def _f4(value):
    return "%.4f" % value


def _f1(value):
    return "%.1f" % value


def _write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def run_flash_experiments():
    """Run c = 3..8 flash-sale experiments and return rows plus aggregates."""
    print("Running flash-sale experiments (c = 3..8, %d reps, %.0f min) ..."
          % (REPLICATIONS, HORIZON_MIN))
    experiment_rows = []
    summary_rows = []
    summary_entries = []
    series_by_c = {}

    for c in C_VALUES:
        runs = []
        for replication in range(1, REPLICATIONS + 1):
            seed = EXPERIMENT_SEED + replication - 1
            run = simulate(
                c=c, minutes=HORIZON_MIN, lam_base=LAMBDA_BASE,
                lam_flash=LAMBDA_FLASH, flash_start=FLASH_START,
                flash_end=FLASH_END, seed=seed, mu=MU,
                collect_series=(replication == 1))
            if run["arrivals"] != run["served"] + run["waiting_at_end"]:
                raise RuntimeError(
                    "accounting mismatch for c=%d rep=%d" % (c, replication))
            if replication == 1:
                series_by_c[c] = run["series"]
            runs.append(run)
            experiment_rows.append([
                c, replication, seed, run["arrivals"], run["served"],
                run["waiting_at_end"], _f6(run["mean_wait_sec"]),
                _f6(run["median_wait_sec"]), _f6(run["p90_wait_sec"]),
                run["max_queue"], _f6(run["utilization"]),
                _f6(run["avg_queue_length"]), _f6(run["p_wait_over_30"]),
            ])

        aggregate = aggregate_runs(runs)
        rho_base = LAMBDA_BASE / (c * MU)
        rho_flash = LAMBDA_FLASH / (c * MU)
        summary_entries.append({
            "c": c,
            "agg": aggregate,
            "rho_base": rho_base,
            "rho_flash": rho_flash,
        })
        summary_rows.append([
            c, REPLICATIONS, _f1(HORIZON_MIN), _f1(LAMBDA_BASE),
            _f1(LAMBDA_FLASH), _f1(FLASH_START), _f1(FLASH_END),
            _f6(aggregate["mean_wait_sec"]),
            _f6(aggregate["ci95_wait_sec"]),
            _f6(aggregate["median_wait_sec"]),
            _f6(aggregate["p90_wait_sec"]),
            _f6(aggregate["p_wait_over_30"]),
            _f4(aggregate["mean_max_queue"]),
            aggregate["overall_max_queue"],
            _f6(aggregate["mean_utilization"]),
            _f6(aggregate["ci95_utilization"]),
            _f6(aggregate["avg_queue_length"]),
            _f4(aggregate["mean_arrivals"]),
            _f4(aggregate["mean_served"]),
            _f4(aggregate["mean_waiting_at_end"]),
            _f6(rho_base), _f6(rho_flash),
        ])
        print("  c=%d done: mean wait %.2f s, mean max queue %.1f, "
              "utilization %.4f" %
              (c, aggregate["mean_wait_sec"], aggregate["mean_max_queue"],
               aggregate["mean_utilization"]))

    _write_csv(RESULTS_DIR / "experiments.csv", EXPERIMENT_HEADER,
               experiment_rows)
    _write_csv(RESULTS_DIR / "summary.csv", SUMMARY_HEADER, summary_rows)
    for c in C_VALUES:
        _write_queue_series(
            RESULTS_DIR / ("queue_series_c%d.csv" % c), series_by_c[c])
    _write_summary_md(RESULTS_DIR / "summary.md", summary_entries)
    print("  wrote experiments.csv, summary.csv, summary.md, queue series")
    return summary_entries, series_by_c


def run_verification():
    """Run the no-flash c = 5 and c = 4 baseline verification."""
    print("Running baseline verification (no flash, c = 5 and c = 4) ...")
    rows = []
    entries = []
    for c in VERIFICATION_C_VALUES:
        runs = []
        for replication in range(1, REPLICATIONS + 1):
            seed = VERIFICATION_SEED + replication - 1
            run = simulate(
                c=c, minutes=HORIZON_MIN, lam_base=LAMBDA_BASE,
                lam_flash=LAMBDA_BASE, flash_start=0.0, flash_end=0.0,
                seed=seed, mu=MU)
            if run["arrivals"] != run["served"] + run["waiting_at_end"]:
                raise RuntimeError(
                    "accounting mismatch for verification c=%d rep=%d"
                    % (c, replication))
            runs.append(run)
        aggregate = aggregate_runs(runs)
        theory = erlang_c(LAMBDA_BASE, MU, c)
        if not theory["stable"]:
            raise RuntimeError("verification configuration c=%d is unstable" % c)
        relative_utilization = (
            (aggregate["mean_utilization"] - theory["rho"]) / theory["rho"]
            * 100.0)
        theory_wait_sec = theory["Wq"] * 60.0
        relative_wait = (
            (aggregate["mean_wait_sec"] - theory_wait_sec) / theory_wait_sec
            * 100.0)
        entry = {
            "c": c, "agg": aggregate, "theory": theory,
            "relative_utilization": relative_utilization,
            "theory_wait_sec": theory_wait_sec,
            "relative_wait": relative_wait,
        }
        entries.append(entry)
        rows.append([
            c, REPLICATIONS, _f1(HORIZON_MIN),
            _f6(aggregate["mean_utilization"]),
            _f6(aggregate["ci95_utilization"]), _f6(theory["rho"]),
            _f6(relative_utilization), _f6(aggregate["mean_wait_sec"]),
            _f6(aggregate["ci95_wait_sec"]), _f6(theory_wait_sec),
            _f6(relative_wait),
        ])
        print("  c=%d: utilization %.4f +/- %.4f (theory %.4f, rel err %+.2f%%), "
              "wait %.2f s (theory %.2f s, rel err %+.2f%%)" %
              (c, aggregate["mean_utilization"],
               aggregate["ci95_utilization"], theory["rho"],
               relative_utilization, aggregate["mean_wait_sec"],
               theory_wait_sec, relative_wait))

    _write_csv(RESULTS_DIR / "verification.csv", VERIFICATION_HEADER, rows)
    _write_verification_md(RESULTS_DIR / "verification.md", entries)
    print("  wrote verification.csv and verification.md")
    return entries


def _write_queue_series(path, series):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_min", "queue_length", "busy"])
        for time_min, queue_length, busy in series:
            writer.writerow(["%.6f" % time_min, queue_length, busy])


def _write_summary_md(path, entries):
    lines = [
        "# Flash-sale experiment summary",
        "",
        "Generated by `code/run_experiments.py`. Each row aggregates %d "
        "independent replications of a %.0f-minute run, each starting empty "
        "and idle." % (REPLICATIONS, HORIZON_MIN),
        "",
        "Parameters: lambda_base = %.0f orders/min; flash multiplier = %.0f "
        "(lambda_flash = %.0f orders/min) from t = %.0f to %.0f min; "
        "mu = %.0f orders/min." %
        (LAMBDA_BASE, MULTIPLIER, LAMBDA_FLASH, FLASH_START, FLASH_END, MU),
        "",
        "| c | Mean wait (s) | 95% CI (s) | Median wait (s) | P90 wait (s) | "
        "P(wait > 30 s) | Mean max queue | Overall max queue | "
        "Mean utilization | 95% CI | Avg queue | Arrivals | Served | "
        "Waiting at end | rho_base | rho_flash |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for entry in entries:
        agg = entry["agg"]
        lines.append(
            "| %d | %.3f | %.3f | %.3f | %.3f | %.4f | %.2f | %d | %.4f | "
            "%.4f | %.3f | %.2f | %.2f | %.2f | %.4f | %.4f |" %
            (entry["c"], agg["mean_wait_sec"], agg["ci95_wait_sec"],
             agg["median_wait_sec"], agg["p90_wait_sec"],
             agg["p_wait_over_30"], agg["mean_max_queue"],
             agg["overall_max_queue"], agg["mean_utilization"],
             agg["ci95_utilization"], agg["avg_queue_length"],
             agg["mean_arrivals"], agg["mean_served"],
             agg["mean_waiting_at_end"], entry["rho_base"],
             entry["rho_flash"]))
    unsupported_base = [entry["c"] for entry in entries
                        if entry["rho_base"] >= 1.0]
    unsupported_flash = [entry["c"] for entry in entries
                         if entry["rho_flash"] >= 1.0]
    stable_flash = [entry["c"] for entry in entries
                    if entry["rho_flash"] < 1.0]
    base_text = ", ".join("c = %d" % c for c in unsupported_base) or "none"
    flash_text = ", ".join("c = %d" % c for c in unsupported_flash) or "none"
    stable_text = ", ".join("c = %d" % c for c in stable_flash) or "none"
    lines += [
        "",
        "`rho_base` and `rho_flash` are instantaneous loads, "
        "lambda/(c*mu), not loads averaged over the whole run. Because the "
        "flash window is 15 of 60 minutes, the whole-run mean arrival rate "
        "is 25 orders/min, i.e. rho_avg = 25/(c*mu).",
        "",
        "Stability notes from these parameters:",
        "",
        "- Base load is at or above capacity for %s (rho_base >= 1)."
        % base_text,
        "- Flash-period load is at or above capacity for %s."
        % flash_text,
        "- Capacities that remain below capacity during the whole flash "
        "window are %s." % stable_text,
        "",
        "A wait is recorded only when service starts before t = %.0f min. "
        "Orders still waiting at the horizon are right-censored. `Served` "
        "means service started before the horizon." % HORIZON_MIN,
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_verification_md(path, entries):
    lines = [
        "# Baseline verification without the flash sale",
        "",
        "The flash-sale experiments are intentionally overloaded for some "
        "capacities, so they are not a check of the M/M/c formulas. This "
        "verification disables the flash window and compares %d independent "
        "%.0f-minute runs per configuration with rho = lambda/(c*mu) and the "
        "Erlang-C steady-state mean wait Wq." %
        (REPLICATIONS, HORIZON_MIN),
        "",
        "The c = 5 baseline (rho = %.4f) is the primary check because it is "
        "well below capacity. The c = 4 baseline (rho = %.4f) is a second, "
        "higher-load check." %
        (LAMBDA_BASE / (5.0 * MU), LAMBDA_BASE / (4.0 * MU)),
        "",
        "| c | Simulated utilization | 95% CI | Theoretical rho | "
        "Rel. error util. | Simulated mean wait (s) | 95% CI (s) | "
        "Analytical Wq (s) | Rel. error wait |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for entry in entries:
        agg = entry["agg"]
        lines.append(
            "| %d | %.4f | %.4f | %.4f | %+.2f%% | %.3f | %.3f | %.3f | "
            "%+.2f%% |" %
            (entry["c"], agg["mean_utilization"], agg["ci95_utilization"],
             entry["theory"]["rho"], entry["relative_utilization"],
             agg["mean_wait_sec"], agg["ci95_wait_sec"],
             entry["theory_wait_sec"], entry["relative_wait"]))
    lines += [
        "",
        "`relative_error = (simulated - theoretical) / theoretical * 100%%`. "
        "Waits are in seconds; analytical Wq is converted from minutes to "
        "seconds. Because every run starts empty and idle, simulated mean "
        "waits are expected to be close to or slightly below the steady-state "
        "Wq; deviations within the reported 95%% CI are consistent with "
        "sampling noise. Utilization is time-weighted over the whole "
        "[0, %.0f] minute horizon." % HORIZON_MIN,
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _log_domain(min_value, max_value):
    """Choose a positive log-axis domain with one 1x/3x tick above the data."""
    lower = max(float(min_value), 0.1)
    lo = 10.0 ** math.floor(math.log10(lower))
    exponent = int(math.floor(math.log10(max_value)))
    candidates = []
    for exp in range(exponent - 1, exponent + 3):
        for multiplier in (1.0, 3.0):
            candidates.append(multiplier * (10.0 ** exp))
    hi = min(value for value in candidates if value >= max_value * 1.05)
    return lo, hi


def _category_centers(left, width, count):
    slot = width / float(count)
    return [left + slot * (index + 0.5) for index in range(count)], slot


def build_queue_grid(series_by_c, path):
    """2 x 3 small-multiple step chart for c = 3..8 (replication 1)."""
    width, height = 1240, 880
    left_margin, right_margin, top_margin, bottom_margin = 95, 30, 112, 88
    gap_x, gap_y = 34, 58
    panel_w = (width - left_margin - right_margin - 2 * gap_x) / 3.0
    panel_h = (height - top_margin - bottom_margin - gap_y) / 2.0

    parts = svg.svg_header(
        width, height,
        "Queue length over time by number of service instances",
        "Variant B flash sale, replication 1; shaded band = 20-35 min at "
        "40 orders/min; queue excludes orders in service")

    legend_y = 75
    legend_x = width - 430
    parts.append(svg.rect(legend_x, legend_y - 9, 18, 11,
                          fill=svg.AMBER, opacity=0.85))
    parts.append(svg.text(legend_x + 24, legend_y,
                          "Flash window (20-35 min)", 11, anchor="start"))
    parts.append(svg.line(legend_x + 196, legend_y - 4,
                          legend_x + 224, legend_y - 4, svg.BLUE, 2.2))
    parts.append(svg.text(legend_x + 230, legend_y,
                          "queue length", 11, anchor="start"))

    xticks = [0, 10, 20, 30, 40, 50, 60]
    for index, c in enumerate(C_VALUES):
        row, column = divmod(index, 3)
        left = left_margin + column * (panel_w + gap_x)
        top = top_margin + row * (panel_h + gap_y)
        series = series_by_c[c]
        xs = [point[0] for point in series]
        ys = [point[1] for point in series]
        ymax = max(1.0, max(ys))
        yticks = svg.nice_ticks(0.0, ymax * 1.08, 5)
        y_domain_hi = yticks[-1]
        y_domain_lo = -0.06 * y_domain_hi

        def xmap(value, left=left):
            return svg.linear_map(value, 0.0, HORIZON_MIN,
                                  left, left + panel_w)

        def ymap(value, top=top, y_lo=y_domain_lo, y_hi=y_domain_hi):
            return svg.linear_map(value, y_lo, y_hi,
                                  top + panel_h, top)

        svg.shade_span(parts, FLASH_START, FLASH_END, top, top + panel_h, xmap)
        svg.draw_axes(parts, left, top, panel_w, panel_h, xticks,
                      [tick for tick in yticks if tick >= 0.0],
                      xmap, ymap, show_xtick_labels=(row == 1),
                      show_ytick_labels=True)
        parts.append(svg.line(left, ymap(0.0), left + panel_w, ymap(0.0),
                              "#888888", 1.0, dash="4,3"))
        vertices = svg.step_vertices(xs, ys, xmap, ymap)
        parts.append(svg.polyline(vertices, svg.BLUE, 1.7))
        parts.append(svg.text(left + panel_w / 2.0, top - 14,
                              "c = %d" % c, 15, weight="bold"))

    grid_top = top_margin
    grid_bottom = top_margin + 2 * panel_h + gap_y
    parts.append(svg.text(22, (grid_top + grid_bottom) / 2.0,
                          "Orders waiting in queue", 14, rotate=-90))
    parts.append(svg.text(left_margin + (3 * panel_w + 2 * gap_x) / 2.0,
                          height - 24, "Time (min)", 14))
    parts.extend(svg.svg_footer())
    svg.write_svg(path, parts)


def build_comparison(summary_entries, path):
    """Three-panel comparison of wait, max queue, and utilization."""
    width, height = 1380, 640
    left_margin, right_margin, top_margin, bottom_margin = 88, 30, 112, 92
    gap = 70
    panel_w = (width - left_margin - right_margin - 2 * gap) / 3.0
    panel_h = height - top_margin - bottom_margin
    centers, _ = _category_centers(left_margin, panel_w, len(summary_entries))

    parts = svg.svg_header(
        width, height,
        "Flash-sale experiment comparison (25 replications)",
        "Error bars are 95% t-based confidence intervals; c = 3 to 8; "
        "60-minute runs with the 20-35 min surge")

    # Panel 1: mean wait on a log scale, with the 30 s target.
    left = left_margin
    top = top_margin
    means = [entry["agg"]["mean_wait_sec"] for entry in summary_entries]
    cis = [entry["agg"]["ci95_wait_sec"] for entry in summary_entries]
    lowers = [max(0.1, mean - ci) for mean, ci in zip(means, cis)]
    uppers = [mean + ci for mean, ci in zip(means, cis)]
    y_lo, y_hi = _log_domain(min(lowers), max(uppers))
    yticks = svg.log_ticks(y_lo, y_hi)

    def wait_xmap(value):
        return svg.linear_map(value, 0.0, float(len(centers)),
                              left, left + panel_w)

    def wait_ymap(value):
        return svg.log_map(value, y_lo, y_hi, top + panel_h, top)

    svg.draw_axes(parts, left, top, panel_w, panel_h, [], yticks,
                  wait_xmap, wait_ymap, show_xtick_labels=False)
    target_y = wait_ymap(30.0)
    parts.append(svg.line(left, target_y, left + panel_w, target_y,
                          svg.ORANGE, 1.4, dash="6,4"))
    parts.append(svg.text(left + 8, target_y - 7, "30 s target", 11,
                          anchor="start", fill=svg.ORANGE))
    for x, mean, ci, lower, upper in zip(centers, means, cis, lowers, uppers):
        svg.error_bar(parts, x, wait_ymap(lower), wait_ymap(upper), cap=7)
        parts.append(svg.circle(x, wait_ymap(mean), 5, fill=svg.BLUE))
        label_y = max(top + 13, wait_ymap(upper) - 9)
        parts.append(svg.text(x, label_y, "%.1f" % mean, 11, weight="bold"))
    parts.append(svg.text(left + panel_w / 2.0, top - 17,
                          "Mean wait (95% CI)", 15, weight="bold"))
    parts.append(svg.text(left - 55, top + panel_h / 2.0,
                          "Mean wait (s, log scale)", 13, rotate=-90))
    if any(mean - ci < 0.1 for mean, ci in zip(means, cis)):
        parts.append(svg.text(width / 2.0, height - 10,
                              "Note: CI lower bounds below 0.1 s are clipped "
                              "for the log scale.", 10, fill=svg.MUTED))

    # Panel 2: mean of per-run maximum queue lengths on a log scale.
    left = left_margin + panel_w + gap
    max_means = [entry["agg"]["mean_max_queue"] for entry in summary_entries]
    y_lo2, y_hi2 = _log_domain(1.0, max(max_means))
    yticks2 = svg.log_ticks(y_lo2, y_hi2)
    centers2, slot2 = _category_centers(left, panel_w, len(summary_entries))

    def queue_xmap(value):
        return svg.linear_map(value, 0.0, float(len(centers2)),
                              left, left + panel_w)

    def queue_ymap(value):
        return svg.log_map(value, y_lo2, y_hi2, top + panel_h, top)

    svg.draw_axes(parts, left, top, panel_w, panel_h, [], yticks2,
                  queue_xmap, queue_ymap, show_xtick_labels=False)
    bar_width = slot2 * 0.52
    for x, value in zip(centers2, max_means):
        svg.bar(parts, x, bar_width, queue_ymap(y_lo2), queue_ymap(value),
                fill=svg.BLUE, opacity=0.85)
        parts.append(svg.text(x, max(top + 14, queue_ymap(value) - 9),
                              "%.1f" % value, 11, weight="bold"))
    overall_max = max(entry["agg"]["overall_max_queue"]
                      for entry in summary_entries)
    overall_c = max(summary_entries,
                    key=lambda entry: entry["agg"]["overall_max_queue"])["c"]
    parts.append(svg.text(left + panel_w / 2.0, top - 17,
                          "Mean of per-run max queue", 15, weight="bold"))
    parts.append(svg.text(left - 55, top + panel_h / 2.0,
                          "Orders (log scale)", 13, rotate=-90))
    parts.append(svg.text(left + panel_w / 2.0, top + panel_h + 52,
                          "overall max across reps: %d (c = %d)" %
                          (overall_max, overall_c), 11, fill=svg.MUTED))

    # Panel 3: mean utilization with 95% CI, linear 0-1 axis.
    left = left_margin + 2 * (panel_w + gap)
    utilizations = [entry["agg"]["mean_utilization"]
                    for entry in summary_entries]
    util_cis = [entry["agg"]["ci95_utilization"]
                for entry in summary_entries]
    centers3, slot3 = _category_centers(left, panel_w, len(summary_entries))
    yticks3 = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]

    def util_xmap(value):
        return svg.linear_map(value, 0.0, float(len(centers3)),
                              left, left + panel_w)

    def util_ymap(value):
        return svg.linear_map(value, 0.0, 1.05, top + panel_h, top)

    svg.draw_axes(parts, left, top, panel_w, panel_h, [], yticks3,
                  util_xmap, util_ymap, show_xtick_labels=False)
    capacity_y = util_ymap(1.0)
    parts.append(svg.line(left, capacity_y, left + panel_w, capacity_y,
                          svg.ORANGE, 1.4, dash="6,4"))
    parts.append(svg.text(left + panel_w - 6, capacity_y - 7, "capacity",
                          11, anchor="end", fill=svg.ORANGE))
    bar_width3 = slot3 * 0.55
    for x, value, ci in zip(centers3, utilizations, util_cis):
        svg.bar(parts, x, bar_width3, util_ymap(0.0), util_ymap(value),
                fill=svg.BLUE, opacity=0.85)
        svg.error_bar(parts, x, util_ymap(max(0.0, value - ci)),
                      util_ymap(min(1.05, value + ci)), cap=7)
        parts.append(svg.text(x, max(top + 14, util_ymap(value + ci) - 9),
                              "%.3f" % value, 11, weight="bold"))
    parts.append(svg.text(left + panel_w / 2.0, top - 17,
                          "Mean utilization (95% CI)", 15, weight="bold"))
    parts.append(svg.text(left - 55, top + panel_h / 2.0,
                          "Utilization (busy fraction)", 13, rotate=-90))

    for x, entry in zip(centers, summary_entries):
        parts.append(svg.text(x, top + panel_h + 28,
                              "c = %d" % entry["c"], 13, weight="bold"))
    for x, entry in zip(centers2, summary_entries):
        parts.append(svg.text(x, top + panel_h + 28,
                              "c = %d" % entry["c"], 13, weight="bold"))
    for x, entry in zip(centers3, summary_entries):
        parts.append(svg.text(x, top + panel_h + 28,
                              "c = %d" % entry["c"], 13, weight="bold"))

    parts.extend(svg.svg_footer())
    svg.write_svg(path, parts)


def build_verification(verification_entries, path):
    """Grouped bars: simulated utilization vs theoretical rho, with 95% CI."""
    width, height = 920, 620
    left_margin, right_margin, top_margin, bottom_margin = 100, 40, 118, 100
    panel_w = width - left_margin - right_margin
    panel_h = height - top_margin - bottom_margin
    centers, slot = _category_centers(left_margin, panel_w,
                                      len(verification_entries))

    parts = svg.svg_header(
        width, height,
        "Baseline verification without the flash sale",
        "25 replications x 60 min; simulated utilization with 95% CI vs "
        "theoretical rho = lambda/(c*mu)")

    legend_y = 78
    legend_x = width / 2.0 - 255
    parts.append(svg.rect(legend_x, legend_y - 10, 18, 12,
                          fill=svg.BLUE, opacity=0.9))
    parts.append(svg.text(legend_x + 25, legend_y,
                          "Simulated mean (95% CI)", 11, anchor="start"))
    parts.append(svg.rect(legend_x + 235, legend_y - 10, 18, 12,
                          fill=svg.LIGHT_BLUE, stroke=svg.INK,
                          opacity=0.75))
    parts.append(svg.text(legend_x + 260, legend_y,
                          "Theoretical rho", 11, anchor="start"))

    yticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]

    def xmap(value):
        return svg.linear_map(value, 0.0, float(len(centers)),
                              left_margin, left_margin + panel_w)

    def ymap(value):
        return svg.linear_map(value, 0.0, 1.05,
                              top_margin + panel_h, top_margin)

    svg.draw_axes(parts, left_margin, top_margin, panel_w, panel_h, [],
                  yticks, xmap, ymap, show_xtick_labels=False)
    bar_width = min(95.0, slot * 0.26)
    offset = bar_width * 0.62
    for x, entry in zip(centers, verification_entries):
        aggregate = entry["agg"]
        theory = entry["theory"]
        sim_x = x - offset
        theory_x = x + offset
        sim_value = aggregate["mean_utilization"]
        sim_ci = aggregate["ci95_utilization"]
        theory_value = theory["rho"]

        svg.bar(parts, sim_x, bar_width, ymap(0.0), ymap(sim_value),
                fill=svg.BLUE, opacity=0.9)
        svg.bar(parts, theory_x, bar_width, ymap(0.0),
                ymap(theory_value), fill=svg.LIGHT_BLUE, stroke=svg.INK,
                opacity=0.75)
        svg.error_bar(parts, sim_x, ymap(max(0.0, sim_value - sim_ci)),
                      ymap(min(1.05, sim_value + sim_ci)), cap=8)
        parts.append(svg.text(sim_x, max(top_margin + 14,
                                         ymap(sim_value + sim_ci) - 9),
                              "%.4f" % sim_value, 10, weight="bold"))
        parts.append(svg.text(theory_x, max(top_margin + 14,
                                            ymap(theory_value) - 9),
                              "%.4f" % theory_value, 10, weight="bold"))
        parts.append(svg.text(x, top_margin + panel_h + 28,
                              "c = %d" % entry["c"], 14, weight="bold"))
        parts.append(svg.text(x, top_margin + panel_h + 52,
                              "util. rel. error %+.2f%%" %
                              entry["relative_utilization"], 11,
                              fill=svg.MUTED))

    parts.append(svg.text(24, top_margin + panel_h / 2.0,
                          "Utilization (busy fraction)", 14, rotate=-90))
    parts.extend(svg.svg_footer())
    svg.write_svg(path, parts)


def validate_svg(paths):
    """Parse each SVG with ElementTree and report its size."""
    for path in paths:
        tree = ET.parse(path)
        root = tree.getroot()
        if not root.tag.endswith("svg"):
            raise RuntimeError("not an SVG document: %s" % path)
        print("  SVG OK: %s (%d bytes)" % (path.name, path.stat().st_size))


def write_metadata(path, runtime_seconds):
    experiment_seeds = [EXPERIMENT_SEED + index
                        for index in range(REPLICATIONS)]
    verification_seeds = [VERIFICATION_SEED + index
                          for index in range(REPLICATIONS)]
    lines = [
        "Order Module simulation - run metadata",
        "======================================",
        "",
        "Generated: %s" % datetime.datetime.now().isoformat(timespec="seconds"),
        "Python version: %s" % sys.version.replace("\n", " "),
        "Python executable: %s" % sys.executable,
        "Platform: %s" % platform.platform(),
        "Runtime: %.3f seconds" % runtime_seconds,
        "",
        "Model parameters",
        "----------------",
        "c values: %s" % ", ".join(str(c) for c in C_VALUES),
        "replications per configuration: %d" % REPLICATIONS,
        "horizon_min: %.1f" % HORIZON_MIN,
        "lambda_base (orders/min): %.1f" % LAMBDA_BASE,
        "mu (orders/min): %.1f" % MU,
        "flash window (min): %.1f to %.1f" % (FLASH_START, FLASH_END),
        "flash multiplier: %.1f" % MULTIPLIER,
        "lambda_flash (orders/min): %.1f" % LAMBDA_FLASH,
        "thinning lambda_max (orders/min): %.1f" % max(LAMBDA_BASE,
                                                       LAMBDA_FLASH),
        "verification configurations (no flash): %s" %
        ", ".join(str(c) for c in VERIFICATION_C_VALUES),
        "",
        "Seeds and random streams",
        "------------------------",
        "experiment base seed: %d" % EXPERIMENT_SEED,
        "experiment replication seeds: %s" %
        ", ".join(str(seed) for seed in experiment_seeds),
        "verification base seed: %d" % VERIFICATION_SEED,
        "verification replication seeds: %s" %
        ", ".join(str(seed) for seed in verification_seeds),
        "For replication seed s: arrival stream = random.Random(2*s + 1); "
        "service stream = random.Random(2*s + 2).",
        "Service requirements are drawn at arrival time, in arrival order, "
        "before server competition, so arrival and service streams are "
        "common random numbers across c for a fixed seed.",
        "",
        "Intervals",
        "---------",
        "95% confidence intervals use the t distribution with n-1 degrees "
        "of freedom; for n = 25 the critical value is "
        "t(0.975, 24) = 2.0639.",
        "",
        "Outputs",
        "-------",
        "results/experiments.csv, results/summary.csv, results/summary.md,",
        "results/verification.csv, results/verification.md,",
        "results/queue_series_c{3..8}.csv, results/run_metadata.txt",
        "figures/queue_length_grid.svg, figures/comparison.svg,",
        "figures/verification.svg",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    start_time = time.perf_counter()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    summary_entries, series_by_c = run_flash_experiments()
    verification_entries = run_verification()

    print("Building SVG figures ...")
    queue_path = FIGURES_DIR / "queue_length_grid.svg"
    comparison_path = FIGURES_DIR / "comparison.svg"
    verification_path = FIGURES_DIR / "verification.svg"

    build_queue_grid(series_by_c, queue_path)
    build_comparison(summary_entries, comparison_path)
    build_verification(verification_entries, verification_path)
    validate_svg([queue_path, comparison_path, verification_path])

    runtime_seconds = time.perf_counter() - start_time
    write_metadata(RESULTS_DIR / "run_metadata.txt", runtime_seconds)
    print("Wrote run_metadata.txt")
    print("Total runtime: %.2f seconds" % runtime_seconds)
    print("Results folder: %s" % RESULTS_DIR)
    print("Figures folder: %s" % FIGURES_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
