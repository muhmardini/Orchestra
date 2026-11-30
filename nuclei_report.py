#!/usr/bin/env python3
"""
nuclei_report.py

Turn a nuclei JSON Lines (-je) scan output into:
  1. A polished, self-contained HTML report (dashboard-style summary + detailed table)
  2. A clean CSV export (for spreadsheets / archiving)

Usage:
    python3 nuclei_report.py scan.jsonl
    python3 nuclei_report.py scan.jsonl --out-dir reports/ --title "uncity.syriantec.com"

Output:
    <out-dir>/report.html
    <out-dir>/findings.csv
"""

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

SEVERITY_ORDER = ["critical", "high", "medium", "low", "info", "unknown"]

SEVERITY_COLORS = {
    "critical": "#7f1d1d",
    "high": "#b91c1c",
    "medium": "#d97706",
    "low": "#2563eb",
    "info": "#6b7280",
    "unknown": "#9ca3af",
}

SEVERITY_BG = {
    "critical": "#fee2e2",
    "high": "#fee2e2",
    "medium": "#fef3c7",
    "low": "#dbeafe",
    "info": "#f3f4f6",
    "unknown": "#f3f4f6",
}


def _parse_finding_obj(obj):
    """Parse a single nuclei finding dict into our normalized row. Returns None if obj isn't a usable dict."""
    if not isinstance(obj, dict):
        return None

    info = obj.get("info") or {}
    if not isinstance(info, dict):
        info = {}

    severity = (info.get("severity") or "unknown").lower()
    if severity not in SEVERITY_ORDER:
        severity = "unknown"

    tags = info.get("tags") or []
    if not isinstance(tags, list):
        tags = [str(tags)]

    extracted = obj.get("extracted-results") or []
    if not isinstance(extracted, list):
        extracted = [str(extracted)]

    reference = info.get("reference")
    if isinstance(reference, list):
        reference_str = ", ".join(str(r) for r in reference)
    elif reference:
        reference_str = str(reference)
    else:
        reference_str = ""

    return {
        "template_id": obj.get("template-id", ""),
        "name": info.get("name", ""),
        "severity": severity,
        "description": (info.get("description") or "").strip(),
        "tags": ", ".join(str(t) for t in tags),
        "matched_at": obj.get("matched-at", obj.get("host", "")),
        "type": obj.get("type", ""),
        "extracted_results": "; ".join(str(e) for e in extracted),
        "curl_command": obj.get("curl-command", ""),
        "timestamp": obj.get("timestamp", ""),
        "reference": reference_str,
    }


def load_findings(path):
    findings = []
    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                print(f"Warning: could not parse line {line_num}, skipping", file=sys.stderr)
                continue

            # Normally each line is one finding (dict). Occasionally nuclei
            # emits a line as a JSON array when a single request produces
            # multiple sub-matches -- handle both shapes.
            if isinstance(obj, list):
                for item in obj:
                    parsed = _parse_finding_obj(item)
                    if parsed:
                        findings.append(parsed)
                    else:
                        print(f"Warning: skipped unrecognized item in list on line {line_num}", file=sys.stderr)
            else:
                parsed = _parse_finding_obj(obj)
                if parsed:
                    findings.append(parsed)
                else:
                    print(f"Warning: skipped unrecognized object on line {line_num}", file=sys.stderr)
    return findings


def write_csv(findings, out_path):
    fieldnames = [
        "severity", "template_id", "name", "matched_at", "type",
        "extracted_results", "tags", "description", "reference", "timestamp",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(findings, key=lambda x: SEVERITY_ORDER.index(x["severity"])):
            writer.writerow(row)


def esc(s):
    if s is None:
        return ""
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_html(findings, title, source_file):
    counts = Counter(f["severity"] for f in findings)
    total = len(findings)
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Summary cards
    cards_html = ""
    for sev in SEVERITY_ORDER:
        if sev == "unknown" and counts.get(sev, 0) == 0:
            continue
        n = counts.get(sev, 0)
        cards_html += f"""
        <div class="card" style="border-top-color:{SEVERITY_COLORS[sev]}">
            <div class="card-count" style="color:{SEVERITY_COLORS[sev]}">{n}</div>
            <div class="card-label">{sev.upper()}</div>
        </div>"""

    # Bar chart (simple CSS bars, no external JS libs needed)
    max_count = max(counts.values()) if counts else 1
    bars_html = ""
    for sev in SEVERITY_ORDER:
        n = counts.get(sev, 0)
        if n == 0 and sev == "unknown":
            continue
        pct = int((n / max_count) * 100) if max_count else 0
        bars_html += f"""
        <div class="bar-row">
            <div class="bar-label">{sev.upper()}</div>
            <div class="bar-track">
                <div class="bar-fill" style="width:{pct}%; background:{SEVERITY_COLORS[sev]}"></div>
            </div>
            <div class="bar-value">{n}</div>
        </div>"""

    # Table rows, sorted by severity priority
    sorted_findings = sorted(findings, key=lambda x: SEVERITY_ORDER.index(x["severity"]))
    rows_html = ""
    for f in sorted_findings:
        sev = f["severity"]
        extracted = f"<div class='extracted'>{esc(f['extracted_results'])}</div>" if f["extracted_results"] else ""
        rows_html += f"""
        <tr class="row-{sev}">
            <td><span class="pill" style="background:{SEVERITY_BG[sev]};color:{SEVERITY_COLORS[sev]}">{sev.upper()}</span></td>
            <td class="mono">{esc(f['template_id'])}</td>
            <td>{esc(f['name'])}
                {extracted}
            </td>
            <td class="mono url-cell">{esc(f['matched_at'])}</td>
            <td>{esc(f['tags'])}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nuclei Scan Report{' - ' + esc(title) if title else ''}</title>
<style>
    :root {{
        --bg: #f8fafc;
        --panel: #ffffff;
        --text: #1e293b;
        --muted: #64748b;
        --border: #e2e8f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
        margin: 0;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        background: var(--bg);
        color: var(--text);
        padding: 32px 16px;
    }}
    .container {{
        max-width: 1100px;
        margin: 0 auto;
    }}
    header {{
        margin-bottom: 28px;
    }}
    h1 {{
        font-size: 24px;
        margin: 0 0 4px 0;
    }}
    .subtitle {{
        color: var(--muted);
        font-size: 14px;
    }}
    .summary-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
        gap: 12px;
        margin: 24px 0;
    }}
    .card {{
        background: var(--panel);
        border: 1px solid var(--border);
        border-top: 4px solid #ccc;
        border-radius: 10px;
        padding: 16px;
        text-align: center;
    }}
    .card-count {{
        font-size: 28px;
        font-weight: 700;
        line-height: 1.1;
    }}
    .card-label {{
        font-size: 12px;
        color: var(--muted);
        margin-top: 4px;
        letter-spacing: 0.04em;
    }}
    .panel {{
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 24px;
    }}
    .panel h2 {{
        font-size: 15px;
        margin: 0 0 16px 0;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .bar-row {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 10px;
    }}
    .bar-label {{
        width: 80px;
        font-size: 12px;
        font-weight: 600;
        color: var(--muted);
    }}
    .bar-track {{
        flex: 1;
        background: #f1f5f9;
        border-radius: 6px;
        height: 18px;
        overflow: hidden;
    }}
    .bar-fill {{
        height: 100%;
        border-radius: 6px;
    }}
    .bar-value {{
        width: 30px;
        text-align: right;
        font-size: 13px;
        font-weight: 600;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }}
    thead th {{
        text-align: left;
        padding: 10px 12px;
        border-bottom: 2px solid var(--border);
        color: var(--muted);
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }}
    tbody td {{
        padding: 10px 12px;
        border-bottom: 1px solid var(--border);
        vertical-align: top;
    }}
    tbody tr:hover {{
        background: #f8fafc;
    }}
    .pill {{
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.03em;
        white-space: nowrap;
    }}
    .mono {{
        font-family: "SF Mono", Monaco, Consolas, monospace;
        font-size: 12px;
    }}
    .url-cell {{
        word-break: break-all;
        max-width: 280px;
    }}
    .extracted {{
        margin-top: 4px;
        font-family: "SF Mono", Monaco, Consolas, monospace;
        font-size: 11px;
        color: #b91c1c;
        background: #fef2f2;
        padding: 4px 8px;
        border-radius: 4px;
        word-break: break-all;
    }}
    .table-wrap {{
        overflow-x: auto;
    }}
    footer {{
        text-align: center;
        color: var(--muted);
        font-size: 12px;
        margin-top: 24px;
    }}
    @media print {{
        body {{ background: white; padding: 0; }}
        .panel {{ break-inside: avoid; }}
    }}
</style>
</head>
<body>
<div class="container">
    <header>
        <h1>Nuclei Scan Report{' &mdash; ' + esc(title) if title else ''}</h1>
        <div class="subtitle">Generated {generated} &middot; Source: {esc(source_file)} &middot; {total} total findings</div>
    </header>

    <div class="summary-grid">
        {cards_html}
    </div>

    <div class="panel">
        <h2>Findings by Severity</h2>
        {bars_html}
    </div>

    <div class="panel">
        <h2>Detailed Findings</h2>
        <div class="table-wrap">
        <table>
            <thead>
                <tr>
                    <th>Severity</th>
                    <th>Template ID</th>
                    <th>Finding</th>
                    <th>Matched At</th>
                    <th>Tags</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
        </div>
    </div>

    <footer>Generated with nuclei_report.py</footer>
</div>
</body>
</html>"""
    return html


def main():
    parser = argparse.ArgumentParser(description="Convert nuclei JSONL output into an HTML report and CSV.")
    parser.add_argument("input", help="Path to nuclei .jsonl (-je) output file")
    parser.add_argument("--out-dir", default=".", help="Directory to write report.html and findings.csv into")
    parser.add_argument("--title", default="", help="Optional title (e.g. target hostname) shown in the report")
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"Error: input file not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    findings = load_findings(in_path)
    if not findings:
        print("Warning: no findings parsed from input file.", file=sys.stderr)

    csv_path = out_dir / "findings.csv"
    write_csv(findings, csv_path)

    html = build_html(findings, args.title, in_path.name)
    html_path = out_dir / "report.html"
    html_path.write_text(html, encoding="utf-8")

    print(f"Parsed {len(findings)} findings.")
    print(f"HTML report: {html_path}")
    print(f"CSV export:  {csv_path}")


if __name__ == "__main__":
    main()