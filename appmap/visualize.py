from __future__ import annotations

import html
import json
from pathlib import Path

from appmap.model import AppModel


def render_terminal(model: AppModel) -> str:
    status_counts = {status: 0 for status in ("RESOLVED", "FAILED", "UNRESOLVED", "UNKNOWN")}
    for item in model.functions.values():
        status_counts[item.status] = status_counts.get(item.status, 0) + 1
    for item in model.executions.values():
        status_counts[item.status] = status_counts.get(item.status, 0) + 1
    lines = [
        "APP MAP",
        "=" * 72,
        f"Application : {model.name}",
        f"Target      : {model.target}",
        f"Type        : {model.target_type}",
        "",
        f"Components  : {len(model.components)}",
        f"Functions   : {len(model.functions)}",
        f"Interfaces  : {len(model.interfaces)}",
        f"States      : {len(model.states)}",
        f"Relations   : {len(model.relationships)}",
        f"Executions  : {len(model.executions)}",
        f"Investigations: {len(model.investigations)}",
        "",
        "STATUS",
        "  " + "  ".join(f"{k}={v}" for k, v in status_counts.items()),
        "",
        "FUNCTIONS",
    ]
    if model.functions:
        for f in model.functions.values():
            location = f"{f.file}:{f.line}" if f.file else "-"
            lines.append(f"  {f.id:<16} {f.status:<11} {f.name}  {location}")
    else:
        lines.append("  (none)")
    lines += ["", "EXECUTIONS"]
    if model.executions:
        for e in model.executions.values():
            lines.append(f"  {e.id:<16} {e.status:<11} exit={str(e.exit_code):<4} {' '.join(e.command)}")
    else:
        lines.append("  (none)")
    lines += ["", "INVESTIGATIONS"]
    if model.investigations:
        for i in model.investigations.values():
            lines.append(f"  {i.id:<16} {i.status:<11} {i.title}")
    else:
        lines.append("  (none)")
    return "\n".join(lines)


def render_html(model: AppModel, output: str | Path) -> Path:
    nodes = []
    for f in model.functions.values():
        nodes.append(
            f"<tr><td>{html.escape(f.id)}</td><td>{html.escape(f.name)}</td><td>{html.escape(f.status)}</td>"
            f"<td>{html.escape(f.file)}:{f.line or ''}</td><td>{f.confidence:.0%}</td></tr>"
        )
    rels = []
    for r in model.relationships:
        rels.append(f"<li><code>{html.escape(r.source)}</code> --{html.escape(r.kind)}→ <code>{html.escape(r.target)}</code></li>")
    investigations = []
    for i in model.investigations.values():
        evidence = "".join(f"<li>{html.escape(e.kind)}: {html.escape(e.detail)}</li>" for e in i.evidence)
        investigations.append(
            f"<article class='card'><h3>{html.escape(i.id)} · {html.escape(i.status)}</h3>"
            f"<p><b>{html.escape(i.title)}</b></p><pre>{html.escape(i.detail)}</pre>"
            f"<ul>{evidence}</ul></article>"
        )
    executions = []
    for e in model.executions.values():
        executions.append(
            f"<article class='card'><h3>{html.escape(e.id)} · {html.escape(e.status)}</h3>"
            f"<code>{html.escape(' '.join(e.command))}</code><pre>{html.escape(e.error or e.stderr or e.stdout)}</pre></article>"
        )
    payload = json.dumps(model.to_dict())
    body = f'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AppMap — {html.escape(model.name)}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#0f1115;color:#e7eaf0}}main{{max-width:1200px;margin:auto;padding:32px}}section{{margin:28px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}.metric,.card{{background:#181c24;border:1px solid #2b3240;border-radius:10px;padding:14px}}table{{width:100%;border-collapse:collapse}}th,td{{padding:8px;border-bottom:1px solid #2b3240;text-align:left}}pre{{white-space:pre-wrap;background:#101319;padding:10px;border-radius:6px;overflow:auto}}code{{color:#d9e2ff}}small{{color:#9aa4b2}}
</style></head><body><main><h1>AppMap</h1><p>{html.escape(model.name)} · <code>{html.escape(model.target)}</code></p>
<section><div class="grid">{''.join(f'<div class="metric"><b>{label}</b><br>{value}</div>' for label,value in [('Functions',len(model.functions)),('Components',len(model.components)),('Interfaces',len(model.interfaces)),('States',len(model.states)),('Executions',len(model.executions)),('Investigations',len(model.investigations))])}</div></section>
<section><h2>Functions</h2><table><thead><tr><th>ID</th><th>Name</th><th>Status</th><th>Location</th><th>Confidence</th></tr></thead><tbody>{''.join(nodes) or '<tr><td colspan="5">None</td></tr>'}</tbody></table></section>
<section><h2>Relationships</h2><ul>{''.join(rels) or '<li>None</li>'}</ul></section>
<section><h2>Executions</h2>{''.join(executions) or '<p>None</p>'}</section>
<section><h2>Investigations</h2>{''.join(investigations) or '<p>None</p>'}</section>
<section><h2>Raw model</h2><details><summary>JSON</summary><pre>{html.escape(payload)}</pre></details></section>
</main></body></html>'''
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path
