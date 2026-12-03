"""Static gallery website: pre-generated results, no key, no backend (hostable on GitHub Pages)."""

from __future__ import annotations

import html
import json
import shutil
from importlib import resources
from pathlib import Path

from .models import Blueprint, MetricCheck
from .render import to_mermaid, unique_slugs

esc = html.escape
DISCLAIMER = "Inference, not the real schema."

FONT_FILES = ("bricolage-grotesque-latin-wght-normal.woff2", "instrument-sans-latin-wght-normal.woff2",
              "jetbrains-mono-latin-400-normal.woff2")

CSS = """
@font-face{font-family:"Bricolage Grotesque";src:url("{R}fonts/bricolage-grotesque-latin-wght-normal.woff2") format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:"Instrument Sans";src:url("{R}fonts/instrument-sans-latin-wght-normal.woff2") format("woff2");font-weight:400 700;font-display:swap}
@font-face{font-family:"JetBrains Mono";src:url("{R}fonts/jetbrains-mono-latin-400-normal.woff2") format("woff2");font-weight:400;font-display:swap}
:root{--bg:#eceff5;--panel:#fff;--ink:#0f1320;--muted:#566077;--line:#d3d9e6;--accent:#2733ff;--accent-ink:#fff;
--mark:#ffe14d;--ok:#0a6b49;--okbg:#d6f2e5;--bad:#b5231a;--badbg:#fde0dd;--idle:#4a5570;--idlebg:#e4e8f1;
--warn:#7a4f00;--warnbg:#ffeec4;--code:#f3f5fa;--display:"Bricolage Grotesque","Avenir Next",system-ui,sans-serif;
--body:"Instrument Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0b0e18;--panel:#131827;--ink:#eaedf7;--muted:#9aa4c0;--line:#242b40;
--accent:#8f98ff;--accent-ink:#0b0e18;--mark:#ffe14d;--ok:#6fe3b4;--okbg:#0f3b2c;--bad:#ff9f98;--badbg:#431c1a;
--idle:#b3bbd2;--idlebg:#1f2639;--warn:#ffd27a;--warnbg:#3b2d0c;--code:#0e1322}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--body);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:3px}a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px;border-radius:6px}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
.top{display:flex;align-items:center;justify-content:space-between;padding:22px 0}
.brand{font:700 1.25rem var(--display);letter-spacing:-.02em;color:var(--ink);text-decoration:none}
.brand i{font-style:normal;color:var(--accent)}
.top nav a{margin-left:22px;color:var(--ink);text-decoration:none;font-weight:600;font-size:.95rem}
.top nav a:hover{color:var(--accent)}
h1,h2,h3{font-family:var(--display);letter-spacing:-.025em;line-height:1.08;margin:0}
h1{font-size:clamp(2.4rem,5.2vw,4rem);font-weight:750;max-width:12em}
h2{font-size:clamp(1.6rem,3vw,2.2rem);font-weight:700;margin-bottom:14px}h3{font-size:1.15rem}
.hero{display:grid;grid-template-columns:1.15fr 1fr;gap:44px;align-items:center;padding:40px 0 70px}
.hero p.sub{font-size:1.18rem;color:var(--muted);max-width:32em;margin:22px 0 28px}
.btns{display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-block;padding:11px 17px;border-radius:10px;font-weight:650;text-decoration:none;border:2px solid var(--ink);color:var(--ink)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.btn:hover{transform:translateY(-1px)}
.receipt{background:var(--panel);border:2px solid var(--ink);border-radius:16px;padding:20px 22px;box-shadow:8px 8px 0 var(--ink)}
.receipt h2{font:600 .95rem var(--mono);margin:0 0 12px;letter-spacing:0;color:var(--muted)}
.rrow{display:grid;grid-template-columns:1.3fr .9fr .9fr auto;gap:10px;align-items:center;padding:11px 0;border-top:1px solid var(--line);font-size:.95rem}
.rrow.head{border-top:0;color:var(--muted);font-size:.82rem;padding:0 0 6px}
.rrow .v{font:400 .92rem var(--mono);text-align:right;font-variant-numeric:tabular-nums}
.receipt .foot{margin:12px 0 0;font-size:.85rem;color:var(--muted)}
.badge{display:inline-block;padding:2px 10px;border-radius:99px;font:600 .8rem var(--body);min-width:5.4em;text-align:center}
.match{color:var(--ok);background:var(--okbg)}.mismatch{color:var(--bad);background:var(--badbg)}
.unchecked{color:var(--idle);background:var(--idlebg)}.sql_invalid{color:var(--warn);background:var(--warnbg)}
.checking{color:var(--muted);background:transparent;border:1px dashed var(--line)}
.js .rrow .badge[data-final]{visibility:hidden}.js .rrow .badge.pending{visibility:visible}
.band{border-top:2px solid var(--ink);padding:56px 0}
.honest{background:var(--mark);color:#17140a;padding:14px 18px;border-radius:12px;font-weight:600;margin:0 0 28px;max-width:46em}
.honest span{font-weight:450}
.samples{display:grid;gap:18px}
.sample{display:grid;grid-template-columns:260px 1fr;gap:24px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px;text-decoration:none;color:inherit}
.sample:hover{border-color:var(--ink)}
.sample img{width:100%;border-radius:10px;border:1px solid var(--line);background:#fff;display:block}
.sample h3{margin:6px 0 8px}.sample p{margin:0 0 10px;color:var(--muted);max-width:40em}
.two{display:grid;grid-template-columns:1fr 1fr;gap:40px}
dl.states{margin:0}dl.states dt{margin-top:14px}dl.states dd{margin:4px 0 0;color:var(--muted)}
pre{background:var(--code);border:1px solid var(--line);border-radius:12px;padding:14px 16px;overflow:auto;font:400 .88rem/1.55 var(--mono);margin:0}
.codebox{position:relative}.copy{position:absolute;top:8px;right:8px;font:600 .78rem var(--body);padding:4px 10px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
code{font-family:var(--mono);font-size:.9em}p code{background:var(--code);padding:1px 6px;border-radius:6px}
ul.limits{padding-left:1.1em;margin:0;max-width:46em}ul.limits li{margin:8px 0}
.muted{color:var(--muted)}.small{font-size:.9rem}
.tally{display:flex;gap:8px;flex-wrap:wrap}.tally .badge{min-width:0}
footer{border-top:2px solid var(--ink);padding:26px 0 60px;color:var(--muted);font-size:.92rem}
.crumb{display:inline-block;margin:6px 0 18px;font-weight:600;text-decoration:none}
.pagehead h1{font-size:clamp(2rem,4.5vw,3.2rem);max-width:none}
.split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:32px;align-items:start;margin:26px 0 8px}
.split>div:first-child{position:sticky;top:16px}.shot{width:100%;border:1px solid var(--line);border-radius:12px;background:#fff;display:block}
.ledger{display:grid;gap:12px}
.entry{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.entry .l1{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.entry .nums{display:flex;gap:22px;margin:10px 0 2px;font:400 .9rem var(--mono)}
.entry .nums span small{display:block;font:600 .72rem var(--body);color:var(--muted)}
.entry details{margin-top:8px}.entry summary{cursor:pointer;font-weight:600;font-size:.9rem}
.entry details pre{margin-top:8px}
.codebox pre{padding-right:76px}.mermaid{text-align:left;font:400 .85rem/1.5 var(--mono);background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}.mermaid[data-processed]{text-align:center}
.downloads a{margin-right:18px;font-weight:600}
@media (max-width:860px){.hero,.two,.split{grid-template-columns:1fr}.split>div:first-child{position:static}.sample{grid-template-columns:1fr}.hero{padding-top:12px}
.receipt{box-shadow:5px 5px 0 var(--ink)}.rrow{grid-template-columns:1.2fr .8fr .8fr auto;font-size:.88rem}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}.btn:hover{transform:none}}
"""

MERMAID = """<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({startOnLoad: true, theme: window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "neutral",
  themeVariables: {fontFamily: "Instrument Sans, system-ui, sans-serif"}});
</script>"""

COPY_JS = """<script>
document.querySelectorAll(".copy").forEach(function(b){b.addEventListener("click",function(){
var t=b.parentNode.querySelector("pre").innerText;
(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){b.textContent="Copied";
setTimeout(function(){b.textContent="Copy"},1600)},function(){b.textContent="Select and copy"})})});
</script>"""

RECEIPT_JS = """<script>
(function(){var root=document.documentElement;root.classList.add("js");
var rows=[].slice.call(document.querySelectorAll(".rrow[data-row] .badge"));
var still=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
rows.forEach(function(b){b.setAttribute("data-final",b.textContent)});
if(still){root.classList.remove("js");return}
rows.forEach(function(b,i){b.classList.add("pending","checking");b.textContent="checking"});
rows.forEach(function(b,i){setTimeout(function(){b.className="badge "+b.getAttribute("data-cls");b.textContent=b.getAttribute("data-final");
b.classList.add("pending")},700+i*650)})})();
</script>"""

LIMITS = (
    "v1 reproduces unfiltered <b>sum</b>, <b>count</b> and <b>avg</b> metrics. Ratios, filtered "
    "metrics and anything without a visible number are reported as <i>unchecked</i>, never as a pass. "
    "Because the fake data is built to reproduce the numbers on screen, a <i>match</i> shows the SQL is "
    "wired consistently to the model; it does not prove the model is how the real system works."
)

FAVICON = ('<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E'
           '%3Crect width=%2732%27 height=%2732%27 rx=%277%27 fill=%27%232733ff%27/%3E%3Cpath d=%27M8 17l5 5 11-12%27 '
           'stroke=%27white%27 stroke-width=%273.5%27 fill=%27none%27 stroke-linecap=%27round%27 stroke-linejoin=%27round%27/%3E%3C/svg%3E">')


def _page(title: str, body: str, extra_head: str = "", root: str = "", description: str = "",
          scripts: str = "", repo_url: str | None = None) -> str:
    nav = (f'<nav><a href="{esc(root, quote=True)}index.html#samples">Samples</a>'
           f'<a href="{esc(root, quote=True)}index.html#run">Run it</a>'
           + (f'<a href="{esc(repo_url, quote=True)}" rel="noopener noreferrer">Source</a>' if repo_url else "")
           + "</nav>")
    desc = f'<meta name="description" content="{esc(description, quote=True)}">' if description else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title>{desc}<meta property="og:title" content="{esc(title, quote=True)}">'
            f'{FAVICON}<style>{CSS.replace("{R}", root)}</style>{extra_head}</head>'
            f'<body><div class="wrap"><header class="top"><a class="brand" href="{esc(root, quote=True)}index.html">'
            f'dash2<i>pipe</i></a>{nav}</header>{body}</div>{scripts}</body></html>')


def _badge(status: str) -> str:
    return f'<span class="badge {esc(status)}">{esc(status)}</span>'


def _tally(checks: list[MetricCheck]) -> str:
    parts = []
    for status in ("match", "mismatch", "unchecked", "sql_invalid"):
        n = sum(1 for c in checks if c.status == status)
        if n:
            parts.append(f'<span class="badge {status}">{n} {status}</span>')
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
    entries = []
    for m in bp.metrics:
        c = by_name.get(m.name)
        screen = esc(m.observed.raw) if m.observed else "none visible"
        returned = _num(c.actual) if c and c.actual is not None else "not reproduced"
        entries.append(
            f'<div class="entry"><div class="l1"><div><b>{esc(m.name)}</b><br>'
            f'<span class="muted small">{esc(m.definition)}</span></div>{_badge(c.status) if c else ""}</div>'
            f'<div class="nums"><span><small>On screen</small>{screen}</span>'
            f'<span><small>SQL returned</small>{returned}</span></div>'
            f'<p class="muted small" style="margin:6px 0 0">{esc(c.detail) if c else ""}</p>'
            f'<p class="muted small" style="margin:2px 0 0">Source: {esc(m.source)}, confidence {esc(m.confidence)}</p>'
            f"<details><summary>SQL</summary><pre><code>{esc(m.sql)}</code></pre></details></div>")
    shot = _screenshot(folder)
    shot_html = (f'<img class="shot" src="{esc(shot, quote=True)}" alt="Screenshot of the dashboard that was analysed">'
                 if shot else "")
    notes = "".join(f"<li>{esc(n)}</li>" for n in bp.notes)
    downloads = " ".join(f'<a href="{href}">{label}</a>' for href, label in [
        ("pipeline/build.py", "build.py"), ("pipeline/schema.sql", "schema.sql"),
        ("evidence.md", "evidence.md"), ("blueprint.json", "blueprint.json"), ("model.mmd", "model.mmd")])
    body = f"""<a class="crumb" href="../index.html#samples">All samples</a>
<div class="pagehead"><h1>{esc(bp.title)}</h1>{_source_line(folder)}</div>
<p class="honest" style="margin-top:18px">{DISCLAIMER} <span>dash2pipe read this one screenshot and guessed how the data behind it could be modelled.</span></p>
{_tally(checks)}
<div class="split"><div>{shot_html}</div><div class="ledger">{''.join(entries)}</div></div>
<p class="muted small">{LIMITS}</p>
<div class="band"><h2>Guessed data model</h2><pre class="mermaid">{esc(to_mermaid(bp))}</pre></div>
<div class="band"><h2>Rebuild it yourself</h2><p class="downloads">{downloads}</p>
<div class="codebox"><button class="copy" type="button">Copy</button><pre><code>pip install duckdb
python build.py        # rebuilds the synthetic database; query it with DuckDB</code></pre></div>
{'<h2 style="margin-top:34px">Notes from the model</h2><ul class="limits">' + notes + '</ul>' if notes else ''}</div>
<footer>Generated by dash2pipe.</footer>"""
    return _page(f"{bp.title} | dash2pipe", body, MERMAID, root="../", scripts=COPY_JS, repo_url=repo_url,
                 description=f"{bp.title}: a guessed data model, SQL per metric and a round-trip check. {DISCLAIMER}")


def _hero_receipt(loaded: list[tuple[Blueprint, list[MetricCheck]]]) -> str:
    """The first sample with a mismatch (else the first sample): four rows of screen vs SQL result."""
    pick = next(((bp, ch) for bp, ch in loaded if any(c.status == "mismatch" for c in ch)), loaded[0])
    bp, checks = pick
    by_name = {c.name: c for c in checks}
    rows = []
    for m in bp.metrics[:4]:
        c = by_name.get(m.name)
        if c is None:
            continue
        rows.append(
            f'<div class="rrow" data-row><span>{esc(m.name)}</span>'
            f'<span class="v">{esc(m.observed.raw) if m.observed else ""}</span>'
            f'<span class="v">{_num(c.actual) if c.actual is not None else "n/a"}</span>'
            f'<span class="badge {esc(c.status)}" data-cls="{esc(c.status)}">{esc(c.status)}</span></div>')
    return (f'<div class="receipt" aria-label="Example round-trip check"><h2>round-trip check</h2><p class="small muted" style="margin:-6px 0 8px">{esc(bp.title)}</p>'
            f'<div class="rrow head"><span>Metric</span><span class="v">On screen</span><span class="v">SQL returned</span><span></span></div>'
            f'{"".join(rows)}<p class="foot">Invented sample. One query in it is deliberately wrong, and the check says so.</p></div>'
            ) if rows else ""


def build_site(samples: list[Path], dest: Path, repo_url: str | None = None) -> None:
    """Write dest/index.html plus one page per sample folder (copied alongside its files)."""
    dest = Path(dest)
    samples = [Path(s) for s in samples]
    loaded = [_load(s) for s in samples]  # fail early, before writing anything
    dest.mkdir(parents=True, exist_ok=True)
    fonts = dest / "fonts"
    fonts.mkdir(exist_ok=True)
    assets = resources.files("dash2pipe") / "site_assets" / "fonts"
    for name in (*FONT_FILES, "LICENSES.txt"):
        (fonts / name).write_bytes((assets / name).read_bytes())
    slugs = unique_slugs([s.name for s in samples])
    cards = []
    for folder, slug, (bp, checks) in zip(samples, slugs, loaded):
        target = dest / slug
        shutil.copytree(folder, target, dirs_exist_ok=True)
        (target / "index.html").write_text(_sample_page(bp, checks, folder, repo_url), encoding="utf-8")
        shot = _screenshot(folder)
        img = f'<img src="{esc(slug, quote=True)}/{esc(shot, quote=True)}" alt="" loading="lazy">' if shot else ""
        cards.append(f'<a class="sample" href="{esc(slug, quote=True)}/index.html">{img}<div>'
                     f"<h3>{esc(bp.title)}</h3><p>{len(bp.metrics)} metrics read from the screenshot, "
                     f"modelled as {len(bp.tables)} tables.</p>{_tally(checks)}</div></a>")
    clone = esc(repo_url, quote=True) if repo_url else "https://github.com/YOUR-NAME/dash2pipe"
    source_btn = (f'<a class="btn" href="{esc(repo_url, quote=True)}" rel="noopener noreferrer">View the source</a>'
                  if repo_url else "")
    body = f"""<section class="hero"><div>
<h1>Read a dashboard. Rebuild the data behind it.</h1>
<p class="sub">Give dash2pipe a screenshot. It guesses the data model, writes the SQL for every metric, builds a
DuckDB pipeline on seeded fake data, then runs the SQL and compares it with the numbers on screen.</p>
<div class="btns"><a class="btn primary" href="#samples">See the samples</a><a class="btn" href="#run">Run it yourself</a>{source_btn}</div>
</div>{_hero_receipt(loaded)}</section>
<div class="band" id="samples"><p class="honest">{DISCLAIMER} <span>Everything here is a best guess from pixels.
These three dashboards are invented, and nothing is claimed about any real company's systems.</span></p>
<h2>Samples</h2><div class="samples">{''.join(cards)}</div></div>
<div class="band two"><div><h2>It checks its own work</h2>
<p class="muted">The fake data is seeded so the totals, counts and averages on screen can be reproduced. Each metric's SQL
then runs on it and gets one of four results.</p></div>
<dl class="states"><dt><span class="badge match">match</span></dt><dd>The SQL reproduces the number on screen.</dd>
<dt><span class="badge mismatch">mismatch</span></dt><dd>It runs, but gives a different number. The SQL or the model is probably wrong.</dd>
<dt><span class="badge unchecked">unchecked</span></dt><dd>Nothing fair to compare: a ratio, a filtered metric, or no visible number.</dd>
<dt><span class="badge sql_invalid">sql_invalid</span></dt><dd>The SQL does not fit the guessed model, or fails when run.</dd></dl></div>
<div class="band" id="run"><h2>Run it yourself</h2>
<p class="muted" style="max-width:44em">Nothing is uploaded to this site. You run dash2pipe on your own machine, with your own
Anthropic API key, which is read from the environment and never stored. The demo needs no key.</p>
<div class="codebox"><button class="copy" type="button">Copy</button><pre><code>git clone {clone}
cd dash2pipe &amp;&amp; pip install .

dash2pipe demo --sample saas --out out        # no API key needed
export ANTHROPIC_API_KEY=...                  # your own key
dash2pipe run my_dashboard.png --out out
dash2pipe build out/blueprint.json --out out2 # fixed the model by hand? rebuild, no key</code></pre></div></div>
<div class="band"><h2>What it does not do</h2><ul class="limits">
<li>A match only shows the SQL is wired consistently to the guessed model. It does not prove how the real system works.</li>
<li>Version 1 reproduces unfiltered sum, count and average metrics. Everything else is reported as unchecked.</li>
<li>Vision models misread screenshots. Read <code>evidence.md</code>, which separates what was seen from what was guessed.</li></ul></div>
<footer>Inspired by the format of REA (Reverse Engineer Anything). Not affiliated with it. MIT licensed.</footer>"""
    (dest / "index.html").write_text(
        _page("dash2pipe: dashboard screenshot to data pipeline", body, scripts=RECEIPT_JS + COPY_JS, repo_url=repo_url,
              description="Turn a dashboard screenshot into an inferred data model, SQL per metric and a runnable "
                          "DuckDB pipeline, checked against the numbers on screen. " + DISCLAIMER), encoding="utf-8")
