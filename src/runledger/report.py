"""Render one or more JSON comparisons as a self-contained HTML report."""

import json
from html import escape

from .diff import STATUSES


def render(reports):
    sections = []
    for name, report in reports:
        counts = " · ".join(f"{report['counts'][status]} {status}" for status in STATUSES)
        rows = []
        for row in report["steps"]:
            details = escape(json.dumps({"original": row["original"], "replayed": row["replayed"]},
                                        indent=2, ensure_ascii=False))
            rows.append(f"<tr><td>{escape(row['step'])}</td>"
                        f"<td class='{escape(row['status'])}'>{escape(row['status'])}</td>"
                        f"<td>{escape(row['cause'])}</td>"
                        f"<td><details><summary>Compare</summary><pre>{details}</pre></details></td></tr>")
        context = ", ".join(report["context_changes"]) or "none"
        error = f"<p>{escape(report['error'])}</p>" if report.get("error") else ""
        sections.append(f"<section><h2>{escape(name)} · {escape(report['mode'])}</h2>"
                        f"<p>{counts}</p><p>Absolute tolerance {report['absolute_tolerance']:g}"
                        f" · Context changes {escape(context)}</p>{error}"
                        "<table><thead><tr><th>Step</th><th>Status</th><th>Cause</th>"
                        "<th>Details</th></tr></thead><tbody>"
                        + "".join(rows) + "</tbody></table></section>")
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Run Ledger replay report</title>
<style>
body{font:16px system-ui;color:#18242d;background:#f3f5f7;margin:0}
main{max-width:980px;margin:auto;padding:2rem 1rem}
section{background:white;border:1px solid #ccd4dc;border-radius:8px;padding:1rem;margin-bottom:1rem;overflow:auto}
h2{margin-top:0} table{width:100%;border-collapse:collapse;text-align:left}
th,td{border-bottom:1px solid #dce2e7;padding:.6rem;vertical-align:top}
.identical{color:#126145}.different,.missing{color:#9c301e}.numerically-close{color:#725407}
summary{cursor:pointer}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-width:34rem}
</style><main><h1>Run Ledger replay report</h1>""" + "".join(sections) + "</main></html>\n"
