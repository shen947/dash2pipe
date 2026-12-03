"""Static gallery website: pre-generated results, no key, no backend (hostable on GitHub Pages)."""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

from .models import Blueprint, MetricCheck
from .render import to_mermaid, unique_slugs

esc = html.escape
DISCLAIMER = "Inference, not the real schema."

CSS = """
:root{--bg:#f6f7fb;--card:#fff;--ink:#1b2233;--muted:#667089;--line:#e2e6f0;--accent:#0f9d8a;
--ok:#0f7b5f;--okbg:#dff5ec;--bad:#b3261e;--badbg:#fde6e4;--idle:#566079;--idlebg:#e9ecf4;--warn:#8a5a00;--warnbg:#fff0cf;--code:#f0f2f8}
@media (prefers-color-scheme:dark){:root{--bg:#0e121c;--card:#161b28;--ink:#e8ecf5;--muted:#9aa4bd;--line:#262d3f;
--accent:#3ed1bb;--ok:#6fe0b8;--okbg:#10382d;--bad:#ff9d96;--badbg:#401b19;--idle:#aab3c9;--idlebg:#222a3b;--warn:#ffd27a;--warnbg:#3b2d0c;--code:#1d2333}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1060px;margin:0 auto;padding:40px 20px 80px}a{color:var(--accent)}
h1{font-size:2.3rem;line-height:1.15;margin:0 0 8px;letter-spacing:-.02em}h2{margin:44px 0 12px;font-size:1.3rem}
.lede{font-size:1.15rem;color:var(--muted);max-width:44em;margin:0 0 20px}
.banner{border:1px solid var(--line);border-left:4px solid var(--accent);background:var(--card);padding:12px 16px;border-radius:10px;margin:18px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;text-decoration:none;color:inherit;display:block}
.card img{width:100%;display:block;border-bottom:1px solid var(--line);background:#fff}.card div{padding:14px 16px}
.card h3{margin:0 0 4px;font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:.9rem}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:16px 0}
.step{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}.step b{color:var(--accent)}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:.93rem}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600;background:var(--code)}
tr:last-child td{border-bottom:0}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.badge{display:inline-block;padding:1px 9px;border-radius:99px;font-size:.8rem;font-weight:600}
.match{color:var(--ok);background:var(--okbg)}.mismatch{color:var(--bad);background:var(--badbg)}
.unchecked{color:var(--idle);background:var(--idlebg)}.sql_invalid{color:var(--warn);background:var(--warnbg)}
pre{background:var(--code);border:1px solid var(--line);border-radius:10px;padding:12px 14px;overflow:auto;font-size:.88rem}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px;margin:8px 0}summary{cursor:pointer;font-weight:600}
details pre{margin:10px 0 4px}.shot{width:100%;border:1px solid var(--line);border-radius:12px;background:#fff}
.mermaid{background:var(--card);text-align:center}.downloads a{margin-right:16px}.tally span{margin-right:10px}
footer{margin-top:60px;color:var(--muted);font-size:.9rem}code{background:var(--code);padding:1px 5px;border-radius:5px}
"""

MERMAID = """<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({startOnLoad: true, theme: window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "neutral"});
</script>"""

LIMITS = (
    "v1 reproduces unfiltered <b>sum</b>, <b>count</b> and <b>avg</b> metrics. Ratios, filtered "
    "metrics and anything without a visible number are reported as <i>unchecked</i>, never as a pass. "
    "Because the fake data is built to reproduce the numbers on screen, a <i>match</i> shows the SQL is "
    "wired consistently to the model; it does not prove the model is how the real system works."
)


def _page(title: str, body: str, extra_head: str = "") -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{esc(title)}</title><style>{CSS}</style>{extra_head}</head>"
            f"<body><main>{body}</main></body></html>")


def _badge(status: str) -> str:
    return f'<span class="badge {esc(status)}">{esc(status)}</span>'


def _tally(checks: list[MetricCheck]) -> str:
    parts = []
    for status in ("match", "mismatch", "unchecked", "sql_invalid"):
        n = sum(1 for c in checks if c.status == status)
        if n:
            parts.append(f"<span>{_badge(status)} {n}</span>")
    return f'<div class="tally">{"".join(parts)}</div>'


def _num(value: float | None) -> str:
    return "" if value is None else f"{value:,.2f}".rstrip("0").rstrip(".")


def _screenshot(folder: Path) -> str | None:
    found = sorted(folder.glob("screenshot.*"))
    return found[0].name if found else None


def _source_line(folder: Path) -> str:
    path = folder / "source.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_text(encoding="utf-8"))
    credit = esc(str(data.get("credit", "")))
    url = str(data.get("url", ""))
    if url.startswith(("http://", "https://")):
        credit = f'<a href="{esc(url, quote=True)}" rel="noopener noreferrer">{credit or esc(url)}</a>'
    return f'<p class="muted small">Source: {credit}</p>' if credit else ""


def _load(folder: Path) -> tuple[Blueprint, list[MetricCheck]]:
    bp_path = folder / "blueprint.json"
    if not bp_path.is_file():
        raise FileNotFoundError(f"{folder} has no blueprint.json (was it made by `dash2pipe run` or `demo`?)")
    bp = Blueprint.model_validate_json(bp_path.read_text(encoding="utf-8"))
    checks_path = folder / "checks.json"
    checks = ([MetricCheck.model_validate(c) for c in json.loads(checks_path.read_text(encoding="utf-8"))]
              if checks_path.is_file() else [])
    return bp, checks


def _sample_page(bp: Blueprint, checks: list[MetricCheck], folder: Path, repo_url: str | None) -> str:
    by_name = {c.name: c for c in checks}
    rows = []
    for m in bp.metrics:
        c = by_name.get(m.name)
        status = _badge(c.status) if c else ""
        detail = esc(c.detail) if c else ""
        rows.append(
            f"<tr><td><b>{esc(m.name)}</b><br><span class='muted small'>{esc(m.definition)}</span></td>"
            f"<td class='num'>{esc(m.observed.raw) if m.observed else ''}</td>"
            f"<td>{esc(m.source)} · {esc(m.confidence)}</td>"
            f"<td>{status}<br><span class='muted small'>{detail}</span></td>"
            f"<td class='num'>{_num(c.actual) if c else ''}</td></tr>")
    sqls = "".join(f"<details><summary>{esc(m.name)}</summary><pre><code>{esc(m.sql)}</code></pre></details>"
                   for m in bp.metrics)
    shot = _screenshot(folder)
    shot_html = (f'<img class="shot" src="{esc(shot, quote=True)}" alt="Screenshot of the dashboard that was analysed">'
                 if shot else "")
    notes = "".join(f"<li>{esc(n)}</li>" for n in bp.notes)
    downloads = " ".join(f'<a href="{href}">{label}</a>' for href, label in [
        ("pipeline/build.py", "build.py"), ("pipeline/schema.sql", "schema.sql"),
        ("evidence.md", "evidence.md"), ("blueprint.json", "blueprint.json"), ("model.mmd", "model.mmd")])
    back = '<p><a href="../index.html">&larr; All samples</a></p>'
    body = f"""{back}<h1>{esc(bp.title)}</h1>
<div class="banner"><b>{DISCLAIMER}</b> dash2pipe read this one screenshot and guessed how the data behind it could be modelled.</div>
{_source_line(folder)}{shot_html}
<h2>What it inferred, and what the round-trip check said</h2>{_tally(checks)}
<table><thead><tr><th>Metric</th><th class="num">On screen</th><th>Source</th><th>Check</th><th class="num">Reproduced</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<p class="muted small">{LIMITS}</p>
<h2>Guessed data model</h2><pre class="mermaid">{esc(to_mermaid(bp))}</pre>
<h2>SQL per metric</h2>{sqls}
<h2>Run it yourself</h2><p class="downloads">{downloads}</p>
<pre><code>pip install duckdb
python build.py        # rebuilds the synthetic database, then query it with DuckDB</code></pre>
{'<h2>Notes</h2><ul>' + notes + '</ul>' if notes else ''}
<footer>Generated by dash2pipe. {f'<a href="{esc(repo_url, quote=True)}" rel="noopener noreferrer">Source code</a>' if repo_url else ''}</footer>"""
    return _page(f"{bp.title} · dash2pipe", body, MERMAID)


def build_site(samples: list[Path], dest: Path, repo_url: str | None = None) -> None:
    """Write dest/index.html plus one page per sample folder (copied alongside its files)."""
    dest = Path(dest)
    samples = [Path(s) for s in samples]
    loaded = [_load(s) for s in samples]  # fail early, before writing anything
    dest.mkdir(parents=True, exist_ok=True)
    slugs = unique_slugs([s.name for s in samples])
    cards = []
    for folder, slug, (bp, checks) in zip(samples, slugs, loaded):
        target = dest / slug
        shutil.copytree(folder, target, dirs_exist_ok=True)
        (target / "index.html").write_text(_sample_page(bp, checks, folder, repo_url), encoding="utf-8")
        shot = _screenshot(folder)
        img = f'<img src="{esc(slug, quote=True)}/{esc(shot, quote=True)}" alt="" loading="lazy">' if shot else ""
        cards.append(f'<a class="card" href="{esc(slug, quote=True)}/index.html">{img}<div>'
                     f"<h3>{esc(bp.title)}</h3>{_tally(checks)}"
                     f'<span class="muted small">{len(bp.metrics)} metrics · {len(bp.tables)} tables</span></div></a>')
    link = f' <a href="{esc(repo_url, quote=True)}" rel="noopener noreferrer">Source code</a>.' if repo_url else ""
    body = f"""<h1>dash2pipe</h1>
<p class="lede">Screenshot of a dashboard in. A guessed data model, SQL for every metric and a pipeline you can run out,
checked against the numbers on screen.</p>
<div class="banner"><b>{DISCLAIMER}</b> Everything here is a best guess from pixels. Nothing is claimed about any
real company's systems.{link}</div>
<div class="steps"><div class="step"><b>1 &middot; Read</b><br>A vision model lists the visible metrics and a plausible fact/dimension model.</div>
<div class="step"><b>2 &middot; Build</b><br>Seeded fake data in DuckDB, scaled so the visible numbers can be reproduced.</div>
<div class="step"><b>3 &middot; Check</b><br>Each metric's SQL runs on that data and is compared with the screen: match, mismatch or unchecked.</div></div>
<h2>Samples</h2><div class="grid">{''.join(cards)}</div>
<h2>Try it</h2>
<pre><code>git clone &lt;this repo&gt; &amp;&amp; cd dash2pipe &amp;&amp; pip install .
dash2pipe demo --out out                 # no API key needed
export ANTHROPIC_API_KEY=...             # your own key, never stored
dash2pipe run my_dashboard.png --out out</code></pre>
<h2>What it does not do</h2><p class="muted">{LIMITS}</p>
<footer>Inspired by the format of REA (Reverse Engineer Anything). Not affiliated with it.</footer>"""
    (dest / "index.html").write_text(_page("dash2pipe · dashboard screenshot to data pipeline", body), encoding="utf-8")
