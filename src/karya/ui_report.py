"""Generate a clean static HTML validation & task explorer report."""

from __future__ import annotations

import html
from pathlib import Path

from karya.analyzer import RepoSnapshot
from karya.validator import TaskValidationResult


def write_html_report(
    snapshot: RepoSnapshot,
    results: list[TaskValidationResult],
    out_path: Path,
) -> Path:
    """Write a self-contained static HTML report summarizing AST analysis and validation."""
    rows_html = []
    for r in results:
        status_badge = (
            '<span class="badge pass">VERIFIED</span>'
            if r.valid
            else '<span class="badge fail">FAILED</span>'
        )
        rows_html.append(
            f"""
            <tr>
              <td><code>{html.escape(r.task_id)}</code></td>
              <td>{html.escape(r.title)}</td>
              <td>{html.escape(r.subsystem)}</td>
              <td class="num">{r.nop.reward:.2f}</td>
              <td class="num">{r.oracle.reward:.2f}</td>
              <td class="num">{r.mutant.reward:.2f}</td>
              <td>{status_badge}</td>
            </tr>
            """
        )

    passed_count = sum(1 for r in results if r.valid)
    total_loc = sum(m.loc for m in snapshot.modules)
    total_classes = sum(len(m.classes) for m in snapshot.modules)

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>karya — Harbor v0.25.x Task Factory Report</title>
  <style>
    :root {{
      --bg: #f6f4ef;
      --surface: #ffffff;
      --ink: #1c1917;
      --muted: #57534e;
      --border: #e2ddd3;
      --accent: #0f766e;
      --pass: #15803d;
      --fail: #b91c1c;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 2rem;
      background: var(--bg);
      color: var(--ink);
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      line-height: 1.5;
    }}
    .wrap {{ max-width: 1100px; margin: 0 auto; }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      border-bottom: 2px solid var(--ink);
      padding-bottom: 1rem;
      margin-bottom: 1.5rem;
    }}
    h1 {{ margin: 0; font-size: 1.75rem; letter-spacing: -0.02em; }}
    .meta {{ color: var(--muted); font-size: 0.9rem; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 1rem;
      margin-bottom: 1.5rem;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 1rem 1.25rem;
    }}
    .card .label {{ font-size: 0.78rem; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }}
    .card .value {{ font-size: 1.4rem; font-weight: 700; margin-top: 0.25rem; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
    }}
    th, td {{
      text-align: left;
      padding: 0.75rem 1rem;
      border-bottom: 1px solid var(--border);
      font-size: 0.92rem;
    }}
    th {{ background: #efece4; font-weight: 600; }}
    td.num {{ font-family: ui-monospace, Consolas, monospace; font-weight: 600; }}
    .badge {{
      display: inline-block;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
    }}
    .badge.pass {{ background: #dcfce7; color: var(--pass); }}
    .badge.fail {{ background: #fee2e2; color: var(--fail); }}
    code {{ font-family: ui-monospace, Consolas, monospace; font-size: 0.85rem; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>karya — Harbor v0.25.x Coding Task Factory</h1>
        <div class="meta">Target: <code>{html.escape(snapshot.repo_slug)}</code> @ <code>{html.escape(snapshot.base_commit[:12])}</code></div>
      </div>
      <div class="meta">Team Vimarsha · Innodata AI Hackathon 2026</div>
    </header>

    <section class="grid">
      <div class="card">
        <div class="label">Verified Tasks</div>
        <div class="value">{passed_count} / {len(results)}</div>
      </div>
      <div class="card">
        <div class="label">AST Modules Analyzed</div>
        <div class="value">{len(snapshot.modules)} ({total_loc:,} LOC)</div>
      </div>
      <div class="card">
        <div class="label">Extracted Classes</div>
        <div class="value">{total_classes}</div>
      </div>
      <div class="card">
        <div class="label">Harbor Contract</div>
        <div class="value">v0.25.x</div>
      </div>
    </section>

    <table>
      <thead>
        <tr>
          <th>Task ID</th>
          <th>Feature Title</th>
          <th>Subsystem</th>
          <th>nop</th>
          <th>oracle</th>
          <th>mutant</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path
