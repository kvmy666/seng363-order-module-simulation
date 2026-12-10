#!/usr/bin/env python3
"""Build the Order Module report from the experiment CSV files and SVG figures."""

import argparse
import csv
import html
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

SUMMARY_REQUIRED = [
    "c", "replications", "horizon_min", "lambda_base", "lambda_flash",
    "flash_start_min", "flash_end_min", "mean_wait_sec", "ci95_wait_sec",
    "median_wait_sec", "p90_wait_sec", "p_wait_over_30", "mean_max_queue",
    "overall_max_queue", "mean_utilization", "ci95_utilization",
    "avg_queue_length", "mean_arrivals", "mean_served", "mean_waiting_at_end",
    "rho_base", "rho_flash",
]

VERIFICATION_REQUIRED = [
    "c", "replications", "horizon_min", "mean_utilization",
    "ci95_utilization", "theoretical_rho", "relative_error_utilization",
    "mean_wait_sec", "ci95_wait_sec", "theoretical_wait_sec",
    "relative_error_wait",
]

SUMMARY_NUMERIC = [
    "replications", "horizon_min", "lambda_base", "lambda_flash",
    "flash_start_min", "flash_end_min", "mean_wait_sec", "ci95_wait_sec",
    "median_wait_sec", "p90_wait_sec", "p_wait_over_30", "mean_max_queue",
    "overall_max_queue", "mean_utilization", "ci95_utilization",
    "avg_queue_length", "mean_arrivals", "mean_served", "mean_waiting_at_end",
    "rho_base", "rho_flash",
]

SUMMARY_REQUIRED_NUMERIC = [
    "replications", "horizon_min", "lambda_base", "lambda_flash",
    "flash_start_min", "flash_end_min", "mean_wait_sec", "ci95_wait_sec",
    "p_wait_over_30", "mean_max_queue", "overall_max_queue",
    "mean_utilization", "ci95_utilization", "avg_queue_length", "rho_flash",
]

VERIFICATION_NUMERIC = [
    "replications", "horizon_min", "mean_utilization", "ci95_utilization",
    "theoretical_rho", "relative_error_utilization", "mean_wait_sec",
    "ci95_wait_sec", "theoretical_wait_sec", "relative_error_wait",
]

MISSING = object()
INVALID = object()


class BuildError(Exception):
    pass


def die(message):
    raise BuildError(message)


def read_csv_rows(path, required, label):
    if not path.is_file():
        die("required input not found: {} (expected {})".format(path, label))
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames or []
            missing = [name for name in required if name not in headers]
            if missing:
                die("{} is missing required column(s): {}".format(path, ", ".join(missing)))
            rows = []
            for row in reader:
                if None in row:
                    die("{} row {}: too many fields".format(path, reader.line_num))
                rows.append((reader.line_num, row))
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        die("cannot read {}: {}".format(path, exc))
    if not rows:
        die("{} contains no data rows".format(path))
    return rows


def parse_float(value, allow_blank):
    if value is None or str(value).strip() == "":
        if allow_blank:
            return None
        return MISSING
    try:
        number = float(str(value).strip())
    except ValueError:
        return INVALID
    if math.isnan(number):
        return None if allow_blank else MISSING
    return number


def parse_c(value, path, line):
    if value is None or str(value).strip() == "":
        die("{} row {}: missing value for 'c'".format(path, line))
    text = str(value).strip()
    text = re.sub(r"^c\s*=\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^c(?=\d)", "", text, flags=re.IGNORECASE)
    try:
        number = float(text)
    except ValueError:
        die("{} row {}: cannot interpret c value {!r}".format(path, line, value))
    if not math.isfinite(number) or number <= 0:
        die("{} row {}: c must be a positive finite number, got {!r}".format(path, line, value))
    return int(number) if float(number).is_integer() else number


def load_summary(path):
    parsed = []
    seen = set()
    for line, row in read_csv_rows(path, SUMMARY_REQUIRED, "results/summary.csv"):
        c_value = parse_c(row.get("c"), path, line)
        if c_value in seen:
            die("{} row {}: duplicate c value {}".format(path, line, fmt_c(c_value)))
        seen.add(c_value)
        record = {"_c": c_value, "_line": line}
        for key in SUMMARY_NUMERIC:
            required = key in SUMMARY_REQUIRED_NUMERIC
            value = parse_float(row.get(key), allow_blank=not required)
            if value is MISSING:
                die("{} row {}: missing value for '{}'".format(path, line, key))
            if value is INVALID:
                die("{} row {}: invalid numeric value {!r} for '{}'".format(
                    path, line, row.get(key), key))
            record["_" + key] = value
        parsed.append(record)
    parsed.sort(key=lambda item: item["_c"])
    return parsed


def load_verification(path):
    parsed = []
    seen = set()
    for line, row in read_csv_rows(path, VERIFICATION_REQUIRED, "results/verification.csv"):
        c_value = parse_c(row.get("c"), path, line)
        if c_value in seen:
            die("{} row {}: duplicate c value {}".format(path, line, fmt_c(c_value)))
        seen.add(c_value)
        record = {"_c": c_value, "_line": line}
        for key in VERIFICATION_NUMERIC:
            value = parse_float(row.get(key), allow_blank=True)
            if value is INVALID:
                die("{} row {}: invalid numeric value {!r} for '{}'".format(
                    path, line, row.get(key), key))
            record["_" + key] = value
        parsed.append(record)
    parsed.sort(key=lambda item: item["_c"])
    return parsed


def fmt_c(value):
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return "{:g}".format(number)


def fmt_number(value, digits, blank="—"):
    if value is None:
        return blank
    if isinstance(value, float):
        if math.isinf(value):
            return "∞" if value > 0 else "−∞"
        if math.isnan(value):
            return blank
    return "{:.{}f}".format(value, digits)


def fmt_wait(value):
    return fmt_number(value, 2)


def fmt_util(value):
    return fmt_number(value, 3)


def fmt_ci(value):
    if value is not None and math.isfinite(value) and 0 < value < 0.005:
        return "<0.01"
    return fmt_number(value, 2)


def as_percent(value):
    if value is None:
        return None
    return value * 100.0 if abs(value) <= 1.0 else value


def fmt_pct(value):
    percent = as_percent(value)
    if percent is None:
        return "—"
    return "{:.1f}%".format(percent)


def computed_rel_error(row, sim_key, theory_key):
    sim = row.get(sim_key)
    theory = row.get(theory_key)
    if sim is None or theory is None or not math.isfinite(theory) or theory == 0:
        return None
    return (sim - theory) / theory * 100.0


def fmt_rel_percent(value):
    if value is None:
        return "—"
    if value < 0:
        return "{:+.1f}%".format(value)
    return "{:.1f}%".format(value)


def fmt_rel(value):
    percent = as_percent(value)
    if percent is None:
        return "—"
    if percent < 0:
        return "{:+.1f}%".format(percent)
    return "{:.1f}%".format(percent)


def fmt_count(value):
    if value is None:
        return "—"
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return "{:.1f}".format(number)


def join_cs(values):
    return ", ".join(fmt_c(value) for value in values)


def find_row(rows, c_value):
    for row in rows:
        if abs(float(row["_c"]) - float(c_value)) < 1e-9:
            return row
    return None


def namespace_svg(text, prefix):
    ids = set(re.findall(r'\bid="([^"]+)"', text))
    for old in sorted(ids, key=len, reverse=True):
        new = "{}-{}".format(prefix, old)
        text = text.replace('id="{}"'.format(old), 'id="{}"'.format(new))
        text = text.replace("url(#{})".format(old), "url(#{})".format(new))
        text = text.replace('href="#{}"'.format(old), 'href="#{}"'.format(new))
        text = text.replace('xlink:href="#{}"'.format(old), 'xlink:href="#{}"'.format(new))

    class_tokens = set()
    for match in re.finditer(r'class="([^"]+)"', text):
        class_tokens.update(match.group(1).split())
    if class_tokens:
        def replace_class(match):
            tokens = match.group(1).split()
            return 'class="{}"'.format(" ".join("{}-{}".format(prefix, token) for token in tokens))
        text = re.sub(r'class="([^"]+)"', replace_class, text)

        def replace_style(match):
            head, css, tail = match.group(1), match.group(2), match.group(3)
            for old in sorted(ids, key=len, reverse=True):
                css = css.replace("#{}".format(old), "#{}-{}".format(prefix, old))
            for token in sorted(class_tokens, key=len, reverse=True):
                css = re.sub(r"\.{}(?![\w-])".format(re.escape(token)),
                             ".{}-{}".format(prefix, token), css)
            return head + css + tail
        text = re.sub(r"(<style[^>]*>)(.*?)(</style>)", replace_style, text, flags=re.S | re.I)
    return text


def read_svg_asset(path, prefix, label, max_height_mm):
    if not path.is_file():
        die("required figure not found: {} ({})".format(path, label))
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        die("cannot read {}: {}".format(path, exc))
    text = re.sub(r"<\?xml[^>]*\?>", "", text, flags=re.I).strip()
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I).strip()
    if not re.search(r"<svg\b", text, re.I):
        die("{} is not an SVG file".format(path))
    opening = text.split(">", 1)[0]
    if "xmlns=" not in opening:
        text = re.sub(r"<svg\b", '<svg xmlns="http://www.w3.org/2000/svg"', text, count=1)
    if re.search(r"<script\b", text, re.I):
        die("{} contains a script; figures must be static".format(path))
    if re.search(r'(?:href|src)\s*=\s*["\']https?://', text, re.I):
        die("{} contains an external URL; figures must be self-contained".format(path))
    text = namespace_svg(text, prefix)
    try:
        ET.fromstring(text)
    except ET.ParseError as exc:
        die("{} is not valid SVG/XML: {}".format(path, exc))

    aspect = None
    viewbox = re.search(r'viewBox\s*=\s*"([^"]+)"', text)
    if viewbox:
        parts = [part for part in re.split(r"[\s,]+", viewbox.group(1).strip()) if part]
        if len(parts) == 4:
            try:
                width = float(parts[2])
                height = float(parts[3])
                if height:
                    aspect = width / height
            except ValueError:
                aspect = None
    if aspect is None:
        width_match = re.search(r'\bwidth\s*=\s*"([0-9.]+)', text)
        height_match = re.search(r'\bheight\s*=\s*"([0-9.]+)', text)
        if width_match and height_match:
            aspect = float(width_match.group(1)) / float(height_match.group(1))
    if aspect is None or aspect <= 0:
        aspect = 1.5
    return text, aspect, max_height_mm * aspect
HTML_HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="report/build_report.py">
<title>Order Module Checkout Simulation: Choosing Capacity for a Flash-Sale Surge (Variant B)</title>
<style>
@page {
  size: A4;
  margin: 16mm 17mm 17mm 17mm;
  @bottom-left {
    content: "SENG 363 — Order Module Simulation (Variant B)";
    font-family: Arial, Helvetica, sans-serif;
    font-size: 7.5pt;
    color: #718096;
  }
  @bottom-right {
    content: "Page " counter(page) " of " counter(pages);
    font-family: Arial, Helvetica, sans-serif;
    font-size: 7.5pt;
    color: #718096;
  }
}
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; color-scheme: light; }
body {
  margin: 0 auto;
  padding: 10mm 12mm 14mm;
  max-width: 210mm;
  background: #ffffff;
  color: #1a202c;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 10.5pt;
  line-height: 1.35;
}
h1, h2, h3 { color: #1a365d; line-height: 1.2; }
h1 { font-size: 20pt; margin: 0 0 8pt; }
h2 {
  font-size: 14pt;
  margin: 14pt 0 5pt;
  padding-bottom: 2pt;
  border-bottom: 1.2pt solid #1a365d;
  page-break-after: avoid;
  break-after: avoid;
}
h3 { font-size: 11.5pt; margin: 10pt 0 3pt; page-break-after: avoid; break-after: avoid; }
p { margin: 0 0 6pt; text-align: left; }
ul, ol { margin: 0 0 6pt; padding-left: 16pt; }
li { margin-bottom: 2pt; text-align: left; }
strong { color: #1a202c; }
a { color: #2b6cb0; }
.screen-note {
  background: #1a365d;
  color: #ffffff;
  font-size: 9pt;
  padding: 4pt 8pt;
  margin: 0 0 8mm;
  border-radius: 3pt;
}
.cover { padding-top: 4mm; }
.course {
  font-size: 10.5pt;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #2b6cb0;
  font-weight: bold;
  margin: 0 0 9mm;
}
.cover-title { font-size: 25pt; line-height: 1.12; margin: 0 0 5mm; color: #1a365d; }
.cover-subtitle { font-size: 12.5pt; line-height: 1.35; color: #4a5568; margin: 0 0 12mm; }
.meta-table { width: 100%; border-collapse: collapse; font-size: 9.8pt; margin: 0 0 10mm; }
.meta-table th, .meta-table td {
  border: 0.6pt solid #a0aec0;
  padding: 4pt 6pt;
  text-align: left;
  vertical-align: top;
}
.meta-table th { width: 27%; background: #edf2f7; }
.meta-table td.repo { white-space: nowrap; font-size: 8.6pt; }
.ai-note {
  font-size: 8.8pt;
  line-height: 1.35;
  color: #4a5568;
  border: 0.6pt dashed #a0aec0;
  background: #f7fafc;
  padding: 6pt 8pt;
}
.table-wrap { margin: 4pt 0 9pt; }
.table-caption { font-size: 9pt; color: #2d3748; margin-bottom: 3pt; page-break-after: avoid; break-after: avoid; }
table.data tr { page-break-inside: avoid; break-inside: avoid; }
table.data { width: 100%; border-collapse: collapse; font-size: 8.8pt; line-height: 1.25; }
table.data th, table.data td {
  border: 0.6pt solid #4a5568;
  padding: 2.8pt 3.5pt;
  vertical-align: top;
  text-align: left;
}
table.data th { background: #e8eef6; font-weight: bold; }
table.data tr.recommended td { background: #fff4d6; font-weight: bold; }
.num { text-align: right; white-space: nowrap; }
.center { text-align: center; }
.figure {
  margin: 6pt auto 9pt;
  text-align: center;
  page-break-inside: avoid;
  break-inside: avoid;
}
.figure svg { display: block; width: 100% !important; height: auto !important; }
figcaption {
  font-size: 9pt;
  font-style: italic;
  line-height: 1.3;
  color: #2d3748;
  margin-top: 3pt;
  text-align: left;
}
pre {
  background: #f7fafc;
  border: 0.6pt solid #cbd5e0;
  border-left: 2.5pt solid #2b6cb0;
  padding: 6pt 8pt;
  margin: 5pt 0 8pt;
  font-family: Consolas, "Courier New", monospace;
  font-size: 8.4pt;
  line-height: 1.28;
  white-space: pre-wrap;
  page-break-inside: avoid;
  break-inside: avoid;
}
code { font-family: Consolas, "Courier New", monospace; font-size: 9pt; overflow-wrap: anywhere; }
p code, li code, td code { background: #edf2f7; padding: 0.5pt 2pt; }
.callout {
  border-left: 3pt solid #2b6cb0;
  background: #ebf8ff;
  padding: 5pt 8pt;
  margin: 6pt 0 9pt;
  font-size: 9.5pt;
  page-break-inside: avoid;
  break-inside: avoid;
}
.pagebreak { page-break-before: always; break-before: page; }
.print-footer {
  margin-top: 6pt;
  padding-top: 2pt;
  border-top: 0.6pt solid #cbd5e0;
  font-size: 7.5pt;
  color: #718096;
  text-align: center;
}
@media print {
  body { margin: 0; padding: 0; max-width: none; }
  .no-print, .screen-note { display: none !important; }
  a { color: inherit; text-decoration: none; }
  figure, pre, .callout { page-break-inside: avoid; }
  thead { display: table-header-group; }
}
</style>
</head>
<body>
<div class="screen-note no-print">For PDF: Print → A4 → 100% scale → enable “Background graphics”. This HTML is self-contained.</div>
"""

HTML_TAIL = """</body>
</html>
"""


def inline_html(text):
    escaped = html.escape(str(text), quote=False)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", escaped)
    return escaped


def md_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_markdown(doc):
    out = []
    for block in doc:
        kind = block[0]
        if kind == "cover":
            data = block[1]
            out.append("**{}**".format(data["course"]))
            out.append("")
            out.append("# {}".format(data["title"]))
            out.append("")
            out.append(data["subtitle"])
            out.append("")
            out.append("| Field | Detail |")
            out.append("| --- | --- |")
            for label, value in data["meta"]:
                out.append("| {} | {} |".format(md_cell(label), md_cell(value)))
            out.append("")
            out.append("> {}".format(data["ai"]))
            out.append("")
        elif kind == "h":
            out.append("{} {}".format("#" * block[1], block[2]))
            out.append("")
        elif kind == "p":
            out.append(block[1])
            out.append("")
        elif kind == "ul":
            for item in block[1]:
                out.append("- {}".format(item))
            out.append("")
        elif kind == "table":
            _, number, caption, headers, rows, highlight, widths, align = block
            out.append("**Table {}. {}**".format(number, caption))
            out.append("")
            out.append("| " + " | ".join(md_cell(item) for item in headers) + " |")
            out.append("| " + " | ".join("---" for _ in headers) + " |")
            for index, row in enumerate(rows):
                cells = [md_cell(item) for item in row]
                if index == highlight:
                    cells = ["**{}**".format(cell) for cell in cells]
                out.append("| " + " | ".join(cells) + " |")
            out.append("")
        elif kind == "fig":
            _, number, caption, svg, path, max_width = block
            alt = "Figure {}. {}".format(number, caption).replace("]", ")")
            out.append("![{}]({})".format(alt, path))
            out.append("")
            out.append("*Figure {}. {}*".format(number, caption))
            out.append("")
        elif kind == "code":
            out.append("```{}".format(block[2]))
            out.append(block[1].rstrip())
            out.append("```")
            out.append("")
        elif kind == "callout":
            out.append("> {}".format(block[1]))
            out.append("")
        elif kind == "pagebreak":
            out.append("---")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_html(doc):
    parts = [HTML_HEAD]
    for block in doc:
        kind = block[0]
        if kind == "cover":
            data = block[1]
            meta_rows = "".join(
                "<tr><th>{}</th><td{}>{}</td></tr>".format(
                    inline_html(label),
                    ' class="repo"' if "http" in str(value) else "",
                    inline_html(value))
                for label, value in data["meta"]
            )
            parts.append(
                '<section class="cover"><p class="course">{}</p>'
                '<h1 class="cover-title">{}</h1><p class="cover-subtitle">{}</p>'
                '<table class="meta-table"><tbody>{}</tbody></table>'
                '<p class="ai-note">{}</p></section>'.format(
                    inline_html(data["course"]), inline_html(data["title"]),
                    inline_html(data["subtitle"]), meta_rows, inline_html(data["ai"])))
        elif kind == "h":
            parts.append("<h{0}>{1}</h{0}>".format(block[1], inline_html(block[2])))
        elif kind == "p":
            cls = ' class="{}"'.format(block[2]) if block[2] else ""
            parts.append("<p{}>{}</p>".format(cls, inline_html(block[1])))
        elif kind == "ul":
            items = "".join("<li>{}</li>".format(inline_html(item)) for item in block[1])
            parts.append("<ul>{}</ul>".format(items))
        elif kind == "table":
            _, number, caption, headers, rows, highlight, widths, align = block
            colgroup = ""
            if widths:
                colgroup = "<colgroup>{}</colgroup>".format(
                    "".join('<col style="width:{}%">'.format(width) for width in widths))
            def align_class(index):
                if align and index < len(align) and align[index]:
                    return ' class="{}"'.format(align[index])
                return ""
            head = "".join("<th{}>{}</th>".format(align_class(i), inline_html(text))
                           for i, text in enumerate(headers))
            body_rows = []
            for index, row in enumerate(rows):
                row_class = ' class="recommended"' if index == highlight else ""
                cells = "".join("<td{}>{}</td>".format(align_class(i), inline_html(text))
                                for i, text in enumerate(row))
                body_rows.append("<tr{}>{}</tr>".format(row_class, cells))
            parts.append(
                '<div class="table-wrap"><div class="table-caption"><strong>Table {}.'
                '</strong> {}</div><table class="data">{}{}<thead><tr>{}</tr></thead>'
                "<tbody>{}</tbody></table></div>".format(
                    number, inline_html(caption), colgroup,
                    "<caption></caption>", head, "".join(body_rows)).replace("<caption></caption>", ""))
        elif kind == "fig":
            _, number, caption, svg, path, max_width = block
            parts.append(
                '<figure class="figure" style="max-width:min(100%, {:.1f}mm);">{}'
                '<figcaption><strong>Figure {}.</strong> {}</figcaption></figure>'.format(
                    max_width, svg, number, inline_html(caption)))
        elif kind == "code":
            parts.append("<pre><code>{}</code></pre>".format(
                html.escape(block[1].rstrip(), quote=False)))
        elif kind == "callout":
            parts.append('<div class="callout">{}</div>'.format(inline_html(block[1])))
        elif kind == "pagebreak":
            parts.append('<div class="pagebreak"></div>')
    parts.append(HTML_TAIL)
    return "\n".join(parts)
def build_sanity_text(verification):
    stable = [row for row in verification
              if row["_theoretical_rho"] is not None and 0 < row["_theoretical_rho"] < 1]
    unstable = [row for row in verification
                if row["_theoretical_rho"] is not None and row["_theoretical_rho"] >= 1]
    checked = stable if stable else verification
    errors = []
    for row in checked:
        value = computed_rel_error(row, "_mean_utilization", "_theoretical_rho")
        if value is not None and math.isfinite(value):
            errors.append((row, value))
    wait_errors = []
    for row in checked:
        value = computed_rel_error(row, "_mean_wait_sec", "_theoretical_wait_sec")
        if value is not None and math.isfinite(value):
            wait_errors.append(value)
    parts = []
    if errors:
        max_abs = max(abs(value) for _, value in errors)
        if max_abs <= 5.0 + 1e-9:
            parts.append(
                "Automated check: all {} stable row(s) are within the 5% utilisation tolerance "
                "(max |error| {:.1f}%).".format(len(errors), max_abs))
        else:
            bad = ", ".join(
                "c={} ({:.1f}%)".format(fmt_c(row["_c"]), abs(value))
                for row, value in errors if abs(value) > 5.0 + 1e-9)
            parts.append(
                "Automated check: utilisation error exceeds 5% for {} (max {:.1f}%); the build "
                "continues, but review these rows.".format(bad, max_abs))
    else:
        parts.append(
            "Automated check: no numeric utilisation errors were available in "
            "results/verification.csv.")
    if unstable:
        parts.append("Row(s) {} with ρ≥1 are excluded from the steady-state check.".format(
            ", ".join("c=" + fmt_c(row["_c"]) for row in unstable)))
    if wait_errors:
        parts.append("Wait errors range {:.1f}–{:.1f}%.".format(
            min(wait_errors), max(wait_errors)))
    return " ".join(parts)


def build_document(summary, verification, figures):
    doc = []

    def H(level, text):
        doc.append(("h", level, text))

    def P(text, cls=None):
        doc.append(("p", text, cls))

    def UL(items):
        doc.append(("ul", list(items)))

    def TABLE(number, caption, headers, rows, highlight=None, widths=None, align=None):
        doc.append(("table", number, caption, headers, rows, highlight, widths, align))

    def FIG(number, caption, key, max_height):
        asset = figures[key]
        doc.append(("fig", number, caption, asset["svg"], asset["path"],
                    max_height * asset["aspect"]))

    def CODE(text, language="python"):
        doc.append(("code", text, language))

    def CALLOUT(text):
        doc.append(("callout", text))

    def PAGEBREAK():
        doc.append(("pagebreak",))

    first = summary[0]
    reps = first["_replications"]
    horizon = first["_horizon_min"]
    lambda_base = first["_lambda_base"]
    lambda_flash = first["_lambda_flash"]
    flash_start = first["_flash_start_min"]
    flash_end = first["_flash_end_min"]
    cs = [row["_c"] for row in summary]
    cs_text = join_cs(cs)

    point_candidates = [row for row in summary if row["_mean_wait_sec"] < 30.0]
    point_min = (min(point_candidates, key=lambda row: row["_c"])
                 if point_candidates else None)
    robust = [row for row in summary
              if row["_mean_wait_sec"] + row["_ci95_wait_sec"] < 30.0
              and row["_rho_flash"] < 1.0]
    if robust:
        recommended = min(robust, key=lambda row: row["_c"])
        rec_qualifies = True
    elif point_min is not None:
        recommended = point_min
        rec_qualifies = True
    else:
        recommended = min(summary, key=lambda row: (row["_mean_wait_sec"], row["_c"]))
        rec_qualifies = False
    rec_c = recommended["_c"]
    rec_wait = recommended["_mean_wait_sec"]
    rec_ci = recommended["_ci95_wait_sec"]
    rec_util = recommended["_mean_utilization"]
    rec_rho_flash = recommended["_rho_flash"]
    rec_high = rec_wait + rec_ci
    rec_index = summary.index(recommended)
    next_row = next((row for row in summary if row["_c"] > rec_c), None)
    row5 = find_row(summary, 5)
    row6 = find_row(summary, 6)
    row7 = find_row(summary, 7)
    row8 = find_row(summary, 8)
    worst_queue = max(summary, key=lambda row: row["_mean_max_queue"])
    v5 = find_row(verification, 5)
    v4 = find_row(verification, 4)
    v3 = find_row(verification, 3)

    rec_sentence = (
        "The static recommendation is c={}: mean wait {:.2f} s (95% CI ± {:.2f} s), mean "
        "utilisation {:.3f}, and ρ_flash = {:.3f}, so ρ_flash < 1 is {}.".format(
            fmt_c(rec_c), rec_wait, rec_ci, rec_util, rec_rho_flash,
            "true" if rec_rho_flash < 1 else "false"))
    if not rec_qualifies:
        rec_sentence = (
            "No tested capacity met the 30 s target. The smallest mean wait was c={}: "
            "{:.2f} s (95% CI ± {:.2f} s), mean utilisation {:.3f}, and ρ_flash = {:.3f}, "
            "so ρ_flash < 1 is {}.".format(
                fmt_c(rec_c), rec_wait, rec_ci, rec_util, rec_rho_flash,
                "true" if rec_rho_flash < 1 else "false"))

    if v5:
        verification_summary = (
            "At the c=5 baseline, simulated utilisation is {} against ρ = {}, and mean wait is "
            "{} s against the analytical M/M/c Wq of {} s.".format(
                fmt_util(v5["_mean_utilization"]),
                fmt_number(v5["_theoretical_rho"], 4),
                fmt_wait(v5["_mean_wait_sec"]),
                fmt_wait(v5["_theoretical_wait_sec"])))
        util_error = computed_rel_error(v5, "_mean_utilization", "_theoretical_rho")
        wait_error = computed_rel_error(v5, "_mean_wait_sec", "_theoretical_wait_sec")
        if util_error is not None:
            verification_summary += " The utilisation relative error is {}.".format(
                fmt_rel_percent(util_error))
        if wait_error is not None:
            verification_summary += " The wait relative error is {}.".format(
                fmt_rel_percent(wait_error))
    else:
        verification_summary = (
            "The verification CSV does not contain a c=5 row, so the critical baseline check "
            "could not be summarised automatically.")

    doc.append(("cover", {
        "course": "SENG 363 Software Modeling and Simulation — Group Project",
        "title": ("Order Module Checkout Simulation: Choosing Capacity for a "
                  "Flash-Sale Surge (Variant B)"),
        "subtitle": ("A discrete-event study of one shared FIFO queue with c identical "
                     "servers, a 15-minute flash sale, and a 30-second average-wait target"),
        "meta": [
            ("Group members", "Abdulkarim Alshdukhi — 202202900; "
             "Hood Saud — 202206724"),
            ("", "Naif Alanizi — 202205517; Kriem Nwaf — 202208511"),
            ("Date / repository", "10 December 2026 · https://github.com/kvmy666/seng363-order-module-simulation"),
            ("Variant", "B — 15-minute flash sale at 2× base arrival rate"),
        ],
        "ai": ("AI assistance: The team used an AI assistant (Kilo) for code scaffolding, "
               "SVG chart generation, and drafting/editing the report. The simulation pipeline "
               "was executed with the commands in Appendix B, and every reported number comes "
               "directly from results/summary.csv and results/verification.csv; no result was "
               "hand-edited."),
    }))

    H(2, "Executive summary")
    P("The checkout order module receives Poisson arrivals at {:.0f} orders/min, rising to "
      "{:.0f} orders/min for a 15-minute flash sale ({:.0f}–{:.0f} min) and returning to the "
      "base rate afterwards. One shared FIFO queue feeds c identical exponential servers, each "
      "at μ=6 orders/min. The team built a Python 3 standard-library discrete-event simulation, "
      "verified it against the analytical M/M/c model at base load, and ran {:.0f} replications "
      "of {:.0f} simulated minutes for c = {} with common random numbers.".format(
          lambda_base, lambda_flash, flash_start, flash_end, reps, horizon, cs_text))
    exec_second = rec_sentence + " " + verification_summary
    if (point_min is not None and point_min["_c"] != rec_c
            and point_min["_mean_wait_sec"] < 30.0):
        exec_second += (
            " The literal point-estimate minimum is c={} ({:.2f} s, 95% CI ± {:.2f} s), "
            "but it is overloaded during the flash surge (ρ_flash = {:.3f}) and its upper "
            "confidence limit is {:.2f} s, so it does not establish the 30 s target with "
            "confidence. c={} is the smallest capacity that is stable throughout the surge "
            "and keeps the whole 95% interval below 30 s.".format(
                fmt_c(point_min["_c"]), point_min["_mean_wait_sec"],
                point_min["_ci95_wait_sec"], point_min["_rho_flash"],
                point_min["_mean_wait_sec"] + point_min["_ci95_wait_sec"],
                fmt_c(rec_c)))
    if rec_rho_flash >= 1:
        if rec_c < 7:
            if row7:
                surge_value = "ρ_flash = {:.3f}".format(row7["_rho_flash"])
            else:
                surge_value = "analytical ρ_flash = 20/21 ≈ 0.952"
            exec_second += (
                " Because the surge overloads this static capacity, the report also recommends "
                "temporarily adding servers to c=7 during the flash window ({} at c=7).".format(
                    surge_value))
    if row5 is not None and rec_c > 5 and rec_rho_flash < 1.0:
        exec_second += (
            " If capacity can be changed during the sale, running c=5 outside the flash "
            "window and c={} during the 15-minute surge is the cost-minimal policy; c={} "
            "remains the single static recommendation.".format(fmt_c(rec_c), fmt_c(rec_c)))
    P(exec_second)
    H(2, "1. P1 — Queuing model")
    H(3, "1.1 System description and assumptions")
    P("The model is M/M/c with a time-varying arrival rate: Poisson arrivals with piecewise-"
      "constant λ(t); c identical servers with i.i.d. exponential service at μ = 6/min; one "
      "shared FIFO queue of unlimited capacity; empty start; no priorities, balking, reneging, "
      "or jockeying; and independent arrival and service streams. The flash sale doubles λ for "
      "15 minutes in the middle of the 60-minute run.")

    H(3, "1.2 Entities, state variables, and events")
    P("**Entities.** The model contains orders (arrival time, pre-drawn service requirement, "
      "service-start time), servers (idle or busy, with a completion event), the FIFO queue, "
      "and the event calendar. The event calendar is the simulation’s only source of time "
      "advance: there is no fixed time step.")
    P("**State variables.** At simulated time t the system state is:")
    UL([
        "t, Lq(t) (waiting orders), B(t) (busy servers, 0 ≤ B(t) ≤ c), and the arrival-rate "
        "regime λ(t) (base 20/min or flash 40/min).",
        "Cumulative arrivals, departures, censored orders at t = 60, wait samples, and the "
        "maximum queue length.",
        "Time integrals ∫Lq(t)dt and ∫B(t)dt for the time-average queue length and utilisation.",
    ])
    TABLE(1, "Events, their effect on the system state, and the statistics updated.",
          ["Event", "Effect on state", "Statistics updated"],
          [
              ["Order arrival", "If B < c, increment B and start service; otherwise increment "
               "Lq. The accepted arrival schedule is prepared in advance by thinning.", "Arrival "
               "count; immediate wait sample if service starts at once; queue-length integral."],
              ["Service start (implicit)", "Decrement Lq (if the order waited), increment B, "
               "record wait W = start − arrival.", "Wait samples and wait integral; queue and "
               "busy-time integrals."],
              ["Service completion", "Decrement B; if Lq > 0, remove the FIFO head and start it "
               "at the same simulated time; schedule its completion.", "Departure count; busy "
               "time; next wait sample; queue-length integral."],
              ["Rate change at 20/35 min", "The λ(t) used by the thinning test switches between "
               "20/min and 40/min. No separate runtime event is required because each candidate "
               "uses the rate at its proposed time.", "No direct statistic; it changes which "
               "thinning candidates are accepted."],
              ["End of simulation", "Stop the event loop at t = 60; record orders still waiting "
               "as censored.", "Horizon marker, waiting-at-end count, final integrals."],
          ], widths=[17, 51, 32])

    H(3, "1.3 Event list and conceptual diagram")
    P("The future event list (FEL) merges the next pre-generated arrival with a binary min-heap "
      "of service completions, ordered by (time, priority, sequence). The loop pops the earliest "
      "timestamp, advances the clock, and processes the event; ties are deterministic, with "
      "departures before arrivals at equal times. Figure 1 shows the model, rate timeline, and "
      "event/state panels.")

    H(3, "1.4 Baseline utilisation and flash-sale load")
    P("For a stable M/M/c queue, ρ = λ/(cμ). At base load λ = 20/min and μ = 6/min; during the "
      "sale λ = 40/min. Table 2 gives the exact base and flash loads. ρ < 1 is necessary for "
      "stability; at ρ ≥ 1 demand meets or exceeds capacity and the queue grows without bound "
      "over time. Thus c=3 is unstable at base load, c=4 is stable but heavy, and c=5 has "
      "headroom. During the sale c ≤ 6 is overloaded; c=7 is the first configuration below 1 "
      "(20/21 ≈ 0.952), and c=8’s flash load equals c=4’s base load (5/6). A 15-minute overload "
      "can still meet a 60-minute average target, so the plan extends to c=6–8.")
    TABLE(2, "Utilisation at base load and during the flash sale. Base columns cover the three "
          "core configurations; flash columns cover all tested c.",
          ["c", "ρ_base", "Exact", "Base status", "ρ_flash", "Exact", "Flash status"],
          [
              ["3", "1.111…", "10/9", "Unstable (ρ > 1)", "2.222…", "20/9", "Severe overload"],
              ["4", "0.833…", "5/6", "Stable, heavy", "1.667…", "5/3", "Overload"],
              ["5", "0.667…", "2/3", "Stable, headroom", "1.333…", "4/3", "Overload"],
              ["6", "—", "—", "Extension", "1.111…", "10/9", "Slight overload"],
              ["7", "—", "—", "Extension", "0.952…", "20/21", "Stable"],
              ["8", "—", "—", "Extension", "0.833…", "5/6", "Stable"],
          ], widths=[6, 11, 9, 20, 11, 9, 26],
          align=["center", "center", "center", "left", "center", "center", "left"])
    FIG(1, "Conceptual model of the order module: Poisson arrivals with a piecewise-constant "
        "rate, one shared FIFO queue, c identical exponential servers, and departures. The "
        "inset timeline shows the 20/min base load, the 40/min flash sale from 20 to 35 min, "
        "and the return to 20/min.", "model", 98)

    H(2, "2. P2 — Discrete-event implementation and verification")
    P("The simulation is Python 3 standard library only. `code/order_module_sim.py` contains "
      "the engine and `code/run_experiments.py` drives the replications and writes `results/`.")
    H(3, "2.1 Engine and event logic")
    P("The engine is a true discrete-event simulation: simulated time jumps from event to event, "
      "with no time-stepping. The accepted arrival schedule for [0, 60] is generated first by "
      "thinning; each accepted order carries its pre-drawn service requirement. The runtime loop "
      "then merges that sorted arrival schedule with a heap of service-completion events. This "
      "two-phase design keeps the exogenous arrival stream identical across c (common random "
      "numbers) and avoids resampling at the 20- and 35-minute rate switches.")
    UL([
        "**Initialisation:** t = 0, servers idle, FIFO empty; generate the accepted arrival "
        "schedule; merge the first arrival with the (initially empty) departure heap; stop at "
        "t = 60.",
        "**Arrival:** pull the next accepted order; start service immediately if a server is "
        "idle, otherwise enqueue it in FIFO order.",
        "**Completion:** free the server and start the FIFO head at the same simulated time; at "
        "t = 60 stop and censor orders still waiting.",
    ])
    P("A simplified excerpt of the runtime event merge is shown below; the thinning helper is "
      "described in §2.2 and the full implementation is in `code/order_module_sim.py`.")
    CODE('''while True:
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
            waiting.append(order)''')

    H(3, "2.2 Arrival thinning")
    P("Candidates come from a homogeneous Poisson process at λ_max = 40/min; a candidate at "
      "time t is accepted with probability λ(t)/40. The accepted points form a non-homogeneous "
      "Poisson process with intensity λ(t). Because λ(t) is piecewise constant, evaluating it "
      "at the proposed time is exact at the 20- and 35-minute boundaries; rejected candidates "
      "cost only a random draw. Service requirements are drawn independently from "
      "`expovariate(6)` and stored with each order at arrival.")
    H(3, "2.3 Random streams, reproducibility, and censoring")
    P("Arrival and service streams are separate `random.Random` instances with fixed seeds per "
      "replication. The same seeds are used for every c, so common random numbers offer the same "
      "orders and service requirements to each capacity; differences are not confounded by "
      "different draws. There is no separate warm-up—the first 20 base-load minutes are part of "
      "the 60-minute scenario and all statistics. Orders still waiting at t = 60 are "
      "right-censored: their waits are excluded from the mean and counted in "
      "`mean_waiting_at_end`, which makes the reported mean a lower bound for an overloaded c.")

    H(3, "2.4 Verification against the analytical model")
    P("Verification uses the baseline λ = 20 orders/min, where exact M/M/c results exist. "
      "Table 3 compares simulated utilisation and mean wait with the values in "
      "`results/verification.csv`; Appendix B points to the full-size chart in "
      "`figures/verification.svg`. The flash "
      "experiments run at a higher average load, so the baseline rows—not the P3 results—are "
      "the correct check of P1.")
    verification_rows = []
    for row in sorted(verification,
                      key=lambda item: (0 if item["_c"] == 5 else 1, item["_c"])):
        verification_rows.append([
            fmt_c(row["_c"]),
            "{} ± {}".format(fmt_util(row["_mean_utilization"]),
                             fmt_ci(row["_ci95_utilization"])),
            fmt_number(row["_theoretical_rho"], 4),
            fmt_rel_percent(computed_rel_error(
                row, "_mean_utilization", "_theoretical_rho")),
            "{} ± {}".format(fmt_wait(row["_mean_wait_sec"]),
                             fmt_ci(row["_ci95_wait_sec"])),
            fmt_wait(row["_theoretical_wait_sec"]),
            fmt_rel_percent(computed_rel_error(
                row, "_mean_wait_sec", "_theoretical_wait_sec")),
        ])
    TABLE(3, "Verification at base load: simulated utilisation and mean wait versus the "
          "analytical M/M/c values supplied in results/verification.csv.",
          ["c", "Sim. utilisation ± 95% CI", "Theoretical ρ", "Util. rel. error",
           "Sim. mean wait (s) ± 95% CI", "Theoretical Wq (s)", "Wait rel. error"],
          verification_rows, widths=[6, 17, 12, 12, 19, 14, 12],
          align=["center", "center", "center", "center", "center", "center", "center"])

    if v5:
        util_ci_contains = (
            v5["_mean_utilization"] is not None and v5["_theoretical_rho"] is not None and
            v5["_ci95_utilization"] is not None and
            abs(v5["_mean_utilization"] - v5["_theoretical_rho"]) <= v5["_ci95_utilization"])
        wait_ci_contains = (
            v5["_mean_wait_sec"] is not None and v5["_theoretical_wait_sec"] is not None and
            v5["_ci95_wait_sec"] is not None and math.isfinite(v5["_theoretical_wait_sec"]) and
            abs(v5["_mean_wait_sec"] - v5["_theoretical_wait_sec"]) <= v5["_ci95_wait_sec"])
        v5_util_error = computed_rel_error(v5, "_mean_utilization", "_theoretical_rho")
        v5_wait_error = computed_rel_error(v5, "_mean_wait_sec", "_theoretical_wait_sec")
        v5_text = (
            "At c=5 (ρ = {}), simulated utilisation is {} (95% CI ± {}, error {}) and mean wait "
            "is {} s (95% CI ± {}, error {} against Wq = {} s). The utilisation CI {} ρ and the "
            "wait CI {} Wq.".format(
                fmt_number(v5["_theoretical_rho"], 4),
                fmt_util(v5["_mean_utilization"]), fmt_ci(v5["_ci95_utilization"]),
                fmt_rel_percent(v5_util_error),
                fmt_wait(v5["_mean_wait_sec"]), fmt_ci(v5["_ci95_wait_sec"]),
                fmt_rel_percent(v5_wait_error), fmt_wait(v5["_theoretical_wait_sec"]),
                "contains" if util_ci_contains else "does not contain",
                "contains" if wait_ci_contains else "does not contain"))
        if v5_util_error is not None:
            if abs(v5_util_error) <= 5.0 + 1e-9:
                v5_text += (" The utilisation error is inside the 5% tolerance, supporting the "
                            "event logic and utilisation integral.")
            else:
                v5_text += (" The utilisation error is outside the 5% tolerance; investigate "
                            "before submission.")
        P(v5_text)
    else:
        P("The verification CSV does not contain a c=5 row. The critical baseline check is "
          "therefore missing from this build; inspect results/verification.csv before "
          "submission.")
    if v4:
        extra = (" At c=4 (ρ = {}), utilisation is {} (95% CI ± {}, error {}) and mean wait is "
                 "{} s against {} s (error {}); its heavier load makes c=4 a stricter test."
                 .format(fmt_number(v4["_theoretical_rho"], 4),
                         fmt_util(v4["_mean_utilization"]), fmt_ci(v4["_ci95_utilization"]),
                         fmt_rel_percent(computed_rel_error(
                             v4, "_mean_utilization", "_theoretical_rho")),
                         fmt_wait(v4["_mean_wait_sec"]),
                         fmt_wait(v4["_theoretical_wait_sec"]),
                         fmt_rel_percent(computed_rel_error(
                             v4, "_mean_wait_sec", "_theoretical_wait_sec"))))
        util_contains = (
            v4["_mean_utilization"] is not None and v4["_theoretical_rho"] is not None and
            v4["_ci95_utilization"] is not None and
            abs(v4["_mean_utilization"] - v4["_theoretical_rho"]) <= v4["_ci95_utilization"])
        wait_contains = (
            v4["_mean_wait_sec"] is not None and v4["_theoretical_wait_sec"] is not None and
            v4["_ci95_wait_sec"] is not None and
            math.isfinite(v4["_theoretical_wait_sec"]) and
            abs(v4["_mean_wait_sec"] - v4["_theoretical_wait_sec"]) <= v4["_ci95_wait_sec"])
        extra += (" The utilisation CI {} ρ and the wait CI {} Wq.".format(
            "contains" if util_contains else "does not contain",
            "contains" if wait_contains else "does not contain"))
        if v3 and v3["_theoretical_rho"] is not None and v3["_theoretical_rho"] >= 1:
            extra += (" c=3 (ρ = {}) has no steady-state wait and is a stress comparison, not "
                      "validation.".format(fmt_number(v3["_theoretical_rho"], 4)))
        P(extra.strip())
    CALLOUT(build_sanity_text(verification))
    H(2, "3. P3 — Experiments, results, and recommendation")
    H(3, "3.1 Design and metrics")
    extension = ""
    if any(c_value > 5 for c_value in cs):
        extension = (" Configurations above c=5 are an extension that tests whether extra "
                     "capacity absorbs the flash surge.")
    P("The experiment covers c = {}. The core configurations are c = 3, 4, 5.{} Each uses {:.0f} "
      "replications of {:.0f} simulated minutes with fixed seeds and common random numbers. Every "
      "run starts empty, applies 20 min base load, 15 min flash sale, then base load to t = {:.0f}."
      .format(cs_text, extension, reps, horizon, horizon))
    UL([
        "**Mean wait:** average of start − arrival over orders served in [0, 60], with a 95% CI.",
        "**Queue:** mean of per-run maximum Lq and the overall maximum over all runs.",
        "**Utilisation and tail:** time-weighted B(t)/c and the share of waits above 30 s.",
        "**Average queue and load:** time-average Lq(t), and analytical ρ_flash = 40/(6c).",
    ])
    P("Simulation numbers come from `results/summary.csv` and `results/queue_series_c*.csv`.")

    H(3, "3.2 Results")
    if rec_qualifies and point_min is not None and point_min["_c"] != rec_c:
        hl_note = ("The highlighted row is the recommended static configuration (stable "
                   "through the surge and 95% CI below 30 s); c={} is the lowest mean-wait "
                   "point estimate but is overloaded during the sale.".format(
                       fmt_c(point_min["_c"])))
    elif rec_qualifies:
        hl_note = "The highlighted row is the static recommendation."
    else:
        hl_note = ("The highlighted row has the smallest mean wait; no tested capacity met "
                   "the 30 s target.")
    results_rows = []
    for row in summary:
        results_rows.append([
            fmt_c(row["_c"]),
            "{} ± {}".format(fmt_wait(row["_mean_wait_sec"]), fmt_ci(row["_ci95_wait_sec"])),
            fmt_pct(row["_p_wait_over_30"]),
            fmt_number(row["_mean_max_queue"], 1),
            fmt_count(row["_overall_max_queue"]),
            "{} ± {}".format(fmt_util(row["_mean_utilization"]),
                             fmt_ci(row["_ci95_utilization"])),
            fmt_number(row["_avg_queue_length"], 2),
            fmt_util(row["_rho_flash"]),
        ])
    TABLE(4, "Simulation results for {:.0f} replications of {:.0f} simulated minutes. Mean "
          "wait uses orders that start service before t=60. {}".format(reps, horizon, hl_note),
          ["c", "Mean wait (s) ± 95% CI", "P(wait > 30 s)", "Mean max queue",
           "Overall max queue", "Utilisation ± 95% CI", "Avg queue length", "ρ_flash"],
          results_rows, highlight=rec_index, widths=[6, 16, 11, 11, 11, 14, 11, 10],
          align=["center", "center", "center", "center", "center", "center", "center", "center"])
    P("Figure 2 shows the flash-sale build-up (20–35 min) and drain. The largest mean maximum "
      "queue is at c={} ({} orders); c=3 also has the highest analytical flash load (2.222). "
      "Censoring makes the reported wait a lower bound. c=7 and c=8 have ρ_flash < 1 and bounded "
      "queues in expectation, while c=3, 4, 5 and 6 are overloaded during the sale and "
      "accumulate a transient backlog.".format(
          fmt_c(worst_queue["_c"]), fmt_number(worst_queue["_mean_max_queue"], 1)))
    target_position = ("below" if rec_qualifies else "above")
    P("Figure 3 shows the capacity trade-off against the 30 s target: the recommended point "
      "c={} sits {} the line, and utilisation falls as capacity rises, so extra servers buy "
      "shorter waits at the cost of idle capacity.".format(fmt_c(rec_c), target_position))
    if next_row:
        P("Changing from c={} to c={} moves the mean wait from {:.2f} s to {:.2f} s and mean "
          "utilisation from {:.3f} to {:.3f}; Table 4 makes that trade-off explicit for the "
          "next increment.".format(
              fmt_c(rec_c), fmt_c(next_row["_c"]), rec_wait, next_row["_mean_wait_sec"],
              rec_util, next_row["_mean_utilization"]))
    else:
        P("c={} is the largest tested configuration, so this file cannot quantify the next "
          "capacity increment.".format(fmt_c(rec_c)))

    H(3, "3.3 Recommendation")
    if rec_qualifies:
        rec_para = (
            "We recommend c={} as the static configuration: mean wait {:.2f} s (95% CI ± "
            "{:.2f} s), mean utilisation {:.3f}, and ρ_flash = {:.3f}. This is the smallest "
            "capacity that is stable during the flash sale (ρ_flash < 1) and keeps the whole "
            "95% confidence interval for the mean wait below the 30 s target.".format(
                fmt_c(rec_c), rec_wait, rec_ci, rec_util, rec_rho_flash))
        if (point_min is not None and point_min["_c"] != rec_c
                and point_min["_mean_wait_sec"] < 30.0):
            rec_para += (
                " The literal point-estimate rule (smallest mean wait below 30 s) would choose "
                "c={}: {:.2f} s (95% CI ± {:.2f} s), but that capacity is overloaded during "
                "the 15-minute surge (ρ_flash = {:.3f}), its upper confidence limit is "
                "{:.2f} s, and {} of orders wait more than 30 s. We therefore do not recommend "
                "it for a flash-sale design.".format(
                    fmt_c(point_min["_c"]), point_min["_mean_wait_sec"],
                    point_min["_ci95_wait_sec"], point_min["_rho_flash"],
                    point_min["_mean_wait_sec"] + point_min["_ci95_wait_sec"],
                    fmt_pct(point_min["_p_wait_over_30"])))
        if rec_high < 30.0:
            rec_para += (" The entire 95% confidence interval lies below 30 s, so the target "
                         "is met with statistical margin at this replication count.")
        else:
            rec_para += (" The upper confidence limit reaches {:.2f} s, so the point estimate "
                         "meets the target but the margin is not statistically conclusive at "
                         "95%.".format(rec_high))
    else:
        rec_para = (
            "No tested configuration satisfies both the 30 s target and surge stability. The "
            "smallest mean wait is at c={}: {:.2f} s (95% CI ± {:.2f} s), mean utilisation "
            "{:.3f}, and ρ_flash = {:.3f}, so ρ_flash < 1 is {}. This is the best tested "
            "compromise, not a configuration that satisfies the target; additional capacity "
            "should be tested before deployment.".format(
                fmt_c(rec_c), rec_wait, rec_ci, rec_util, rec_rho_flash,
                "true" if rec_rho_flash < 1 else "false"))
    P(rec_para)
    P("At c={}, {} of recorded orders waited more than 30 s and the mean number still waiting "
      "at t=60 is {}; those figures expose the tail and censored workload that the average "
      "hides.".format(fmt_c(rec_c), fmt_pct(recommended["_p_wait_over_30"]),
                      fmt_number(recommended["_mean_waiting_at_end"], 2)))
    if rec_rho_flash >= 1:
        if rec_c < 7:
            if row7:
                surge_target = "c=7 (ρ_flash = {:.3f} from results/summary.csv)".format(
                    row7["_rho_flash"])
            else:
                surge_target = "c=7 (analytical ρ_flash = 20/21 ≈ 0.952)"
            target_clause = ("even though the 60-minute average meets the target"
                             if rec_qualifies else
                             "and the 60-minute average also misses the target")
            surge_para = (
                "Because ρ_flash = {:.3f} ≥ 1, the surge overloads c={} {}. We recommend c={} as "
                "the static capacity and a temporary surge to {} during the {:.0f}–{:.0f} min "
                "window, preventing uncontrolled backlog without paying for idle servers all "
                "hour.".format(rec_rho_flash, fmt_c(rec_c), target_clause, fmt_c(rec_c),
                                surge_target, flash_start, flash_end))
        else:
            surge_para = (
                "Because ρ_flash = {:.3f} ≥ 1, even c={} is overloaded during the surge; at "
                "least one additional server should be staffed for the {:.0f}–{:.0f} min "
                "window.".format(rec_rho_flash, fmt_c(rec_c), flash_start, flash_end))
        P(surge_para)
    else:
        P("Because ρ_flash = {:.3f} < 1, the recommended capacity is stable during the flash "
          "window as well; no emergency server is required by this model.".format(rec_rho_flash))
    if row5 is not None and rec_c > 5:
        if v5 is not None:
            baseline_sentence = (
                "The no-flash baseline verifies c=5 at mean wait {:.2f} s and ρ={:.3f}, "
                "while the surge run at c={} has ρ_flash={:.3f}. ".format(
                    v5["_mean_wait_sec"], v5["_theoretical_rho"],
                    fmt_c(rec_c), rec_rho_flash))
        else:
            baseline_sentence = ""
        P("If staffing can change during the sale, the cost-minimal policy is c=5 outside the "
          "flash window and c={} during the 20–35 min surge. {}This avoids paying for surge "
          "capacity for the full hour; the single static recommendation remains c={}.".format(
              fmt_c(rec_c), baseline_sentence, fmt_c(rec_c)))
    if next_row is not None and rec_rho_flash < 1.0:
        P("The recommendation is robustness-first rather than wait-minimal: c={} is the "
          "smallest capacity that eliminates the surge overload. c={} would reduce the mean "
          "wait from {:.2f} s to {:.2f} s but lower mean utilisation from {:.3f} to {:.3f}; "
          "the additional idle capacity is not justified by the 30 s target.".format(
              fmt_c(rec_c), fmt_c(next_row["_c"]), rec_wait,
              next_row["_mean_wait_sec"], rec_util, next_row["_mean_utilization"]))
    FIG(2, "Queue length over simulated time for each capacity, from results/queue_series_c*.csv. "
        "The sale begins at 20 min and ends at 35 min; the vertical growth and later drain are "
        "the flash-sale signature.", "queue", 108)
    FIG(3, "Comparison of mean wait and utilisation by capacity, including the 30 s wait target, "
        "from results/summary.csv and figures/comparison.svg.", "comparison", 78)

    H(2, "4. P4 — Tools, repository practice, and teamwork")
    H(3, "4.1 Tool justification")
    P("Table 5 compares the realistic options. The team optimised for transparency, zero "
      "installation risk, and Git-reviewable artefacts rather than animation.")
    TABLE(5, "Tool comparison and the team’s decision.",
          ["Tool", "Strengths for this project", "Limitations", "Decision"],
          [
              ["Python 3 standard library (custom DES)",
               "Free and preinstalled; transparent event loop; exact thinning; no dependency "
               "or version risk; easy line-by-line Git review; full control of CRN and statistics.",
               "More code to write; no built-in animation or statistical library; the team owns "
               "correctness.", "Chosen"],
              ["SimPy",
               "Mature process-oriented DES; concise generator syntax.",
               "Requires pip install and version pinning; hides the future event list; less "
               "direct mapping to the P1 event table.", "Not used"],
              ["MATLAB",
               "Strong numerical and statistical tooling; familiar from coursework.",
               "Licence required; less portable across lab machines; still needs a custom event "
               "loop.", "Not used"],
              ["AnyLogic",
               "Visual modelling, animation, and built-in experiment tools.",
               "Heavy and licensed; binary model files diff poorly in Git; overkill for an "
               "M/M/c study.", "Not used"],
          ], widths=[20, 34, 32, 14])
    P("The standard-library engine keeps every event explicit for P1 and P2, avoids install "
      "risk, and is easy to diff; the alternatives either hide the FEL, need a licence, or are "
      "hard to version.")

    H(3, "4.2 Repository workflow and evidence")
    P("All work is in one GitHub repository (link on the cover). Each member works on a feature "
      "branch that is reviewed by the team and merged into `main` with `--no-ff`; the branch "
      "names and commit hashes are recorded in `report/roles_and_contributions.md`, and the "
      "review decisions are in `report/meeting_log.md`. Commands, branch rules, and .gitignore "
      "guidance are in `docs/git_workflow.md`. The team commits `results/` and `figures/` "
      "intentionally so the report and exact numbers can be inspected; `run_all.bat` still "
      "regenerates them deterministically.")

    H(3, "4.3 Teamwork, meetings, and peer rating")
    P("Roles in `report/roles_and_contributions.md` cover simulation/verification, "
      "experiments/figures, report/conceptual model, and repository/tooling; every member "
      "makes substantive commits in their area.")
    P("Four working meetings covered scope and variant, model and verification, experiments and "
      "figures, and final review. The recorded decisions include Variant B, the Python standard-"
      "library engine, λ = 20/40, μ = 6, the 20–35 min flash window, 25 replications of 60 "
      "minutes, c = 3,…,8, baseline verification, and the final recommendation. Appendix A "
      "summarises the log; the full record is `report/meeting_log.md`, with per-member commit "
      "evidence recorded in `report/roles_and_contributions.md`. Peer rating uses the "
      "four prefilled forms `report/peer_rating_<name>.md` and the combined CSV: each member "
      "rates the other three privately on five 1–5 criteria, with no self-rating.")
    H(2, "5. Limitations")
    UL([
        "**Horizon and right-censoring:** orders still waiting at 60 min are excluded from the "
        "mean wait, which flatters overloaded configurations; for c=3 the reported mean is a "
        "lower bound. Read `mean_waiting_at_end` with the average.",
        "**Fixed scenario and exponential assumptions:** one 20–35 min sale and an empty start; "
        "independent exponential arrivals and service. Different sale timing, bursty arrivals, "
        "or order-dependent service would change the backlog and could change the recommendation.",
        "**Scope of Variant B:** no balking, reneging, priority, payment queue, or server "
        "failures; those features would require additional state and events.",
        "**Input and statistical risk:** λ = 20/40 and μ = 6 are assumed inputs, and 25 "
        "replications quantify simulation noise under the model, not input uncertainty. CRN "
        "improves comparisons but does not remove censoring bias.",
        "**Target interpretation:** the recommendation meets a 60-minute average-wait target; it "
        "does not guarantee that every order waits under 30 s. P(wait > 30 s) is the relevant "
        "tail-risk measure.",
    ])

    H(2, "6. Grading map")
    TABLE(6, "Mapping of rubric items to report sections and repository evidence.",
          ["Rubric item", "Where addressed", "Repository evidence"],
          [
              ["P1 — Conceptual model", "Section 1; Figure 1; Tables 1–2",
               "report/assets/model_diagram.svg; report/Order_Module_Report.html"],
               ["P2 — DES implementation and verification", "Section 2; Table 3",
                "code/*.py; results/verification.csv; figures/verification.svg"],
              ["P3 — Experiments and recommendation", "Section 3; Table 4; Figures 2–3",
               "results/*.csv; figures/queue_length_grid.svg; figures/comparison.svg"],
               ["P4 — Repository, tools, and teamwork", "Section 4; Appendices A–C",
                "README.md; run_all.bat; docs/*; report/meeting_log.md; "
                "report/roles_and_contributions.md; peer forms"],
           ], widths=[26, 30, 44])

    H(2, "Appendix A — Meeting log summary")
    P("The full record is `report/meeting_log.md`; per-member commit hashes, branch names, and "
      "repository links are recorded in `report/roles_and_contributions.md`.")
    TABLE("A1", "Four-meeting summary. Commit evidence is recorded in the team log and roles "
          "file referenced above.",
          ["Meeting/date", "Focus", "Decisions and actions"],
          [
              ["1 — 23 Nov 2026", "Scope and variant",
               "Variant B; Python 3 stdlib; one FIFO queue; four roles assigned. Evidence: "
               "meeting log and roles file."],
              ["2 — 30 Nov 2026", "Model and verification",
               "λ = 20/40, μ = 6, flash 20–35 min; 25×60 min; c = 3,…,8; CRN; verify c=4 and "
               "c=5; censor at 60. Evidence: meeting log and roles file."],
              ["3 — 7 Dec 2026", "Experiments and figures",
               "Final seeds; table/figure set; c=7 is the smallest robust capacity (c=6 meets "
               "the point estimate but is surge-overloaded); 5–8 pages. Evidence: meeting log "
               "and roles file."],
              ["4 — 10 Dec 2026", "Final review",
               "Freeze results; audit every member’s commits; peer forms; AI note; A4 PDF; "
               "submit repository. Evidence: meeting log and roles file."],
          ], widths=[14, 16, 70])

    H(2, "Appendix B — Reproduction commands and file map")
    P("Reproduction: run `run_all.bat` (or `python code\\run_experiments.py` then "
      "`python report\\build_report.py`) and print `Order_Module_Report.html` to A4 PDF with "
      "background graphics. The full-size verification chart is `figures/verification.svg`; "
      "Table 3 gives the numerical check. File map: `code/`, `results/`, `figures/`, `report/`, "
      "`docs/`, `README.md`, `run_all.bat`.")

    H(2, "Appendix C — Peer-rating process")
    P("Each member rates the other three privately on five 1–5 criteria; no self-ratings.")
    return doc


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build report/Order_Module_Report.md and .html from results CSVs and figures.")
    parser.add_argument("--results-dir", default=str(PROJECT_ROOT / "results"),
                        help="directory containing summary.csv and verification.csv")
    parser.add_argument("--figures-dir", default=str(PROJECT_ROOT / "figures"),
                        help="directory containing queue_length_grid.svg, comparison.svg, "
                             "and verification.svg")
    parser.add_argument("--out-dir", default=str(SCRIPT_DIR),
                        help="directory for Order_Module_Report.md and .html")
    args = parser.parse_args(argv)

    results_dir = Path(args.results_dir).expanduser().resolve()
    figures_dir = Path(args.figures_dir).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()

    summary = load_summary(results_dir / "summary.csv")
    verification = load_verification(results_dir / "verification.csv")

    model_svg, model_aspect, _ = read_svg_asset(
        SCRIPT_DIR / "assets" / "model_diagram.svg", "fig1", "model diagram", 98.0)
    verification_svg, verification_aspect, _ = read_svg_asset(
        figures_dir / "verification.svg", "fig2", "verification chart", 18.0)
    queue_svg, queue_aspect, _ = read_svg_asset(
        figures_dir / "queue_length_grid.svg", "fig3", "queue-length grid", 108.0)
    comparison_svg, comparison_aspect, _ = read_svg_asset(
        figures_dir / "comparison.svg", "fig4", "comparison chart", 78.0)

    figures = {
        "model": {"svg": model_svg, "aspect": model_aspect,
                  "path": "assets/model_diagram.svg"},
        "verification": {"svg": verification_svg, "aspect": verification_aspect,
                         "path": "../figures/verification.svg"},
        "queue": {"svg": queue_svg, "aspect": queue_aspect,
                  "path": "../figures/queue_length_grid.svg"},
        "comparison": {"svg": comparison_svg, "aspect": comparison_aspect,
                       "path": "../figures/comparison.svg"},
    }

    doc = build_document(summary, verification, figures)
    markdown = render_markdown(doc)
    html_output = render_html(doc)

    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "Order_Module_Report.md"
    html_path = out_dir / "Order_Module_Report.html"
    try:
        md_path.write_text(markdown, encoding="utf-8")
        html_path.write_text(html_output, encoding="utf-8")
    except OSError as exc:
        die("cannot write report outputs: {}".format(exc))

    print("SUCCESS: wrote {} and {}".format(md_path, html_path))
    print("Recommendation basis: smallest c with (mean_wait + 95% CI) < 30 s and rho_flash < 1; "
          "fallback is the smallest mean wait in results/summary.csv.")
    sanity = build_sanity_text(verification)
    print("Verification check: {}".format(sanity.encode("ascii", "replace").decode("ascii")))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BuildError as exc:
        print("error: {}".format(exc), file=sys.stderr)
        sys.exit(1)




