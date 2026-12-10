"""Reusable SVG helpers for the order-module figures.

All output is plain SVG text generated with the Python standard library.
No external fonts, images, scripts, or stylesheets are referenced.
Coordinates are in pixels; the figures use explicit width, height, and
viewBox attributes so they scale cleanly when printed.
"""

import math
from xml.sax.saxutils import escape

FONT = "Arial, Helvetica, sans-serif"

INK = "#1a1a1a"
MUTED = "#555555"
GRID = "#e8e8e8"
AXIS = "#333333"
BLUE = "#0072B2"
ORANGE = "#D55E00"
LIGHT_BLUE = "#9ec9e8"
AMBER = "#f3e2b8"


def svg_header(width, height, title=None, subtitle=None):
    """Start an SVG document with a white background and optional headings."""
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d">' % (width, height, width, height),
        '<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>'
        % (width, height),
    ]
    if title:
        parts.append(text(width / 2.0, 30, title, 20, weight="bold"))
    if subtitle:
        parts.append(text(width / 2.0, 51, subtitle, 12, fill=MUTED))
    return parts


def svg_footer():
    return ["</svg>"]


def write_svg(path, parts):
    """Write an SVG element list to *path* with UTF-8 and Unix newlines."""
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(parts) + "\n")


def text(x, y, value, size=12, anchor="middle", weight="normal",
         fill=INK, rotate=None):
    """Return a text element; *rotate* is an optional angle in degrees."""
    transform = ""
    if rotate is not None:
        transform = ' transform="rotate(%g %.1f %.1f)"' % (rotate, x, y)
    return ('<text x="%.1f" y="%.1f" font-family="%s" font-size="%g" '
            'text-anchor="%s" font-weight="%s" fill="%s"%s>%s</text>'
            % (x, y, FONT, size, anchor, weight, fill, transform,
               escape(str(value))))


def line(x1, y1, x2, y2, stroke=AXIS, width=1.0, dash=None):
    dash_attr = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
            'stroke="%s" stroke-width="%g"%s/>'
            % (x1, y1, x2, y2, stroke, width, dash_attr))


def rect(x, y, width, height, fill="#ffffff", stroke="none",
         stroke_width=1.0, opacity=1.0):
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" '
            'fill="%s" stroke="%s" stroke-width="%g" fill-opacity="%g"/>'
            % (x, y, width, height, fill, stroke, stroke_width, opacity))


def circle(cx, cy, radius, fill=BLUE, stroke=INK, stroke_width=1.2):
    return ('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" '
            'stroke="%s" stroke-width="%g"/>'
            % (cx, cy, radius, fill, stroke, stroke_width))


def polyline(points, stroke=BLUE, width=1.8, fill="none", dash=None):
    point_text = " ".join("%.2f,%.2f" % (x, y) for x, y in points)
    dash_attr = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<polyline points="%s" fill="%s" stroke="%s" '
            'stroke-width="%g" stroke-linejoin="round" '
            'stroke-linecap="round"%s/>'
            % (point_text, fill, stroke, width, dash_attr))


def nice_ticks(lo, hi, target=6):
    """Return nice-looking evenly spaced tick values covering [lo, hi]."""
    if hi <= lo:
        hi = lo + 1.0
    raw = (hi - lo) / float(target)
    magnitude = 10.0 ** math.floor(math.log10(raw))
    step = magnitude
    for multiplier in (1.0, 2.0, 2.5, 5.0, 10.0):
        step = multiplier * magnitude
        if step >= raw:
            break
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks = []
    value = start
    while value <= end + step * 1e-9:
        ticks.append(round(value, 10))
        value += step
    return ticks


def log_ticks(lo, hi):
    """Return 1x and 3x powers of ten inside the positive range [lo, hi]."""
    lo = max(float(lo), 1e-12)
    hi = max(float(hi), lo * 1.0001)
    ticks = []
    first = int(math.floor(math.log10(lo))) - 1
    last = int(math.ceil(math.log10(hi))) + 1
    for exponent in range(first, last + 1):
        for multiplier in (1.0, 3.0):
            value = multiplier * (10.0 ** exponent)
            if lo * 0.999 <= value <= hi * 1.001:
                ticks.append(round(value, 10))
    if not ticks:
        ticks = [lo, hi]
    return sorted(set(ticks))


def fmt_tick(value):
    return "%g" % value


def linear_map(value, domain_lo, domain_hi, range_lo, range_hi):
    """Map a value linearly from a data domain to a pixel range."""
    return (range_lo + (value - domain_lo) / (domain_hi - domain_lo)
            * (range_hi - range_lo))


def log_map(value, domain_lo, domain_hi, range_lo, range_hi):
    """Map a positive value logarithmically from data to pixels."""
    value = max(float(value), 1e-12)
    lo = math.log10(domain_lo)
    hi = math.log10(domain_hi)
    return range_lo + (math.log10(value) - lo) / (hi - lo) * (range_hi - range_lo)


def step_vertices(xs, ys, xmap, ymap):
    """Build vertices for a right-continuous step line.

    Each state change produces a horizontal segment at the old level followed
    by a vertical segment at the event time, matching the simulation's
    right-continuous state convention.
    """
    vertices = []
    previous_y = None
    for x, y in zip(xs, ys):
        px = xmap(x)
        py = ymap(y)
        if previous_y is None:
            vertices.append((px, py))
        else:
            vertices.append((px, previous_y))
            vertices.append((px, py))
        previous_y = py
    return vertices


def draw_axes(parts, left, top, width, height, xticks, yticks,
              xmap, ymap, xlabel=None, ylabel=None,
              show_xtick_labels=True, show_ytick_labels=True,
              grid=True, x_fmt=fmt_tick, y_fmt=fmt_tick):
    """Append grid lines, tick labels, axis lines, and optional axis titles."""
    if grid:
        for tick in yticks:
            y = ymap(tick)
            parts.append(line(left, y, left + width, y, GRID, 1.0))
        for tick in xticks:
            x = xmap(tick)
            parts.append(line(x, top, x, top + height, GRID, 1.0))
    if show_ytick_labels:
        for tick in yticks:
            parts.append(text(left - 8, ymap(tick) + 4, y_fmt(tick), 11,
                              anchor="end", fill=MUTED))
    if show_xtick_labels:
        for tick in xticks:
            parts.append(text(xmap(tick), top + height + 18, x_fmt(tick), 11,
                              fill=MUTED))
    parts.append(line(left, top, left, top + height, AXIS, 1.3))
    parts.append(line(left, top + height, left + width, top + height,
                      AXIS, 1.3))
    if xlabel:
        parts.append(text(left + width / 2.0, top + height + 42, xlabel, 14))
    if ylabel:
        parts.append(text(22, top + height / 2.0, ylabel, 14, rotate=-90))


def shade_span(parts, x0, x1, top, bottom, xmap, fill=AMBER, opacity=0.7):
    """Append a light vertical band covering the time window [x0, x1]."""
    x_left = xmap(x0)
    x_right = xmap(x1)
    parts.append(rect(x_left, top, x_right - x_left, bottom - top,
                      fill=fill, opacity=opacity))


def error_bar(parts, x, y_lo, y_hi, cap=8, color=INK, width=1.6):
    """Append a vertical confidence interval with end caps."""
    parts.append(line(x, y_lo, x, y_hi, color, width))
    parts.append(line(x - cap, y_lo, x + cap, y_lo, color, width))
    parts.append(line(x - cap, y_hi, x + cap, y_hi, color, width))


def bar(parts, center_x, bar_width, y_base, y_value, fill=BLUE,
        stroke=INK, opacity=0.9):
    """Append a bar between two pixel y coordinates (for linear or log axes)."""
    top = min(y_base, y_value)
    parts.append(rect(center_x - bar_width / 2.0, top, bar_width,
                      abs(y_base - y_value), fill=fill, stroke=stroke,
                      stroke_width=1.0, opacity=opacity))
