# dash2pipe

[![tests](https://github.com/shen947/dash2pipe/actions/workflows/ci.yml/badge.svg)](https://github.com/shen947/dash2pipe/actions/workflows/ci.yml)

**Screenshot of a dashboard in. A guessed data model, SQL for every metric and a runnable pipeline out. Checked against the numbers on screen.**

![dash2pipe launch video](assets/demo.gif)

> **Inference, not the real schema.** dash2pipe reads one screenshot and guesses how the data behind it could be modelled. It cannot see anyone's real database and never claims to.

**[Live site](https://shen947.github.io/dash2pipe/)** | [Watch the launch video](assets/dash2pipe_launch.mp4) | [Sample: the check catching a wrong query](https://shen947.github.io/dash2pipe/saas/index.html)

## Why

Everyone has stared at a dashboard and wondered how it is built. "What are the tables? What is the grain? How would I write that KPI?" That is a data engineer's daily question, and it is also a good way to learn.

dash2pipe turns that question into a repeatable process, and adds the one thing most AI demos skip: **it checks itself.**

## Try it in 60 seconds (no API key)

Install straight from GitHub:

```bash
pip install git+https://github.com/shen947/dash2pipe
dash2pipe demo --sample saas --out out
```

Or clone it:

```bash
git clone https://github.com/shen947/dash2pipe && cd dash2pipe
pip install .
dash2pipe demo --out out                  # also: --sample saas, --sample logistics
```

```
Wrote out/  (bundled retail sample, 5 metrics, 2 tables)
round-trip check: 3 match, 0 mismatch, 2 unchecked, 0 sql_invalid
```

`out/` now holds:

| File | What it is |
|---|---|
| `blueprint.md` / `blueprint.json` | the inferred metrics and tables |
| `model.mmd` | the guessed data model as a Mermaid ER diagram |
| `metrics/*.sql` | one SQL query per metric |
| `pipeline/build.py` | a standalone script that rebuilds the synthetic database (`pip install duckdb`, then `python build.py`) |
| `pipeline/schema.sql`, `pipeline/data.duckdb` | the schema and the synthetic data |
| `evidence.md`, `checks.json` | what was read vs guessed, and the round-trip results |

## Run it on your own screenshot

```bash
export ANTHROPIC_API_KEY=...              # your own key
dash2pipe run my_dashboard.png --out out
```

- **Bring your own key.** The key is read from the environment, sent only to the Anthropic API, and never stored, logged or written to any output file (a test checks this).
- Model: `claude-sonnet-5-5` by default; override with `--model` or `DASH2PIPE_MODEL`.
- One screenshot is one API call (plus one retry if the model returns invalid JSON). It reads PNG, JPEG, WebP or GIF up to 5 MB.
- Use screenshots of **public dashboards** (credit the source) or your own. Nothing in this repo reverse engineers anyone's systems.

### Fix the model by hand, then rebuild

Vision models misread things. Edit `out/blueprint.json` (the JSON Schema is `dash2pipe schema`), then rebuild everything, with no key and no network:

```bash
dash2pipe build out/blueprint.json --out out2 --screenshot my_dashboard.png
```

## The round-trip check

A model reading pixels will sometimes be wrong. So:

1. The synthetic database is **seeded** so the numbers visible in the screenshot should be reproducible (totals, counts, averages).
2. Each metric's SQL is **run on that data** and compared with the number on screen (1% tolerance).
3. Every metric gets an honest status:

| Status | Meaning |
|---|---|
| `match` | the SQL reproduces the on-screen number |
| `mismatch` | it runs, but gives a different number: the SQL or the model is probably wrong |
| `unchecked` | nothing fair to compare (no visible number, a ratio, a filtered metric) |
| `sql_invalid` | the SQL does not bind to the guessed model, or fails when run |

The bundled `saas` sample contains a deliberately wrong query (it counts distinct plans instead of customers). The check reports `mismatch: 20 vs 320`.

### What a `match` does and does not mean

Because the data is built to reproduce the screenshot, a `match` shows the SQL is **wired consistently** to the guessed model: right table, right column, right aggregation. It does **not** prove the model is how the real system works. dash2pipe will never say it does.

## Limits of v1

- Seeding reproduces unfiltered **sum**, **count** and **avg** metrics (including a sum, an average and a count that agree with each other). Ratios, filtered metrics and metrics with no visible number are reported as `unchecked`, never as a pass.
- A metric on a key or foreign-key column is not seeded.
- Charts are only read for the numbers shown on them; v1 does not reconstruct a chart's underlying series.
- Row counts are capped at 100,000 for seeding.
- Vision models misread things. Always look at `evidence.md`, which separates what was `seen` from what was `guessed`.

## Safety

The SQL comes from a language model, so it is treated as untrusted:

- only a **single `SELECT`/`WITH`** statement is accepted;
- it is validated with `EXPLAIN` on an **empty in-memory database with file access disabled**;
- the round-trip check runs on a **read-only** connection with file access disabled;
- all table and column names are quoted, and output filenames are sanitised (no path escapes);
- the gallery site HTML-escapes everything it prints.

## The sample gallery

`dash2pipe site samples_out/retail samples_out/saas samples_out/logistics --dest docs` builds a static website (`docs/`): the screenshot, the metrics with their check status, the rendered data model, the SQL, and download links. No backend, no key. To host it free: push the repo, then GitHub → Settings → Pages → deploy from branch, folder `/docs`.

The three bundled dashboards are **invented** (no real company or data), drawn by `scripts/make_sample_dashboard.py`. Their blueprints were written by hand so the demo needs no API key. They are not examples of live model output.

## Development

```bash
pip install -e ".[dev]"
pytest                                    # 95 tests, offline: the model call is injected
```

The language model sits behind a one-method `LLMClient` protocol, so everything except the single live API call is tested offline with a fake client.

```
src/dash2pipe/
  models.py     Blueprint, Metric, MetricCheck (pydantic)
  numbers.py    "AED 1.2M", "12%", Arabic-Indic digits -> float
  extract.py    screenshot -> Blueprint (one retry on bad JSON)
  pipeline.py   schema, SQL validation, seeding plan, standalone build.py
  gen_core.py   the seeded generator (embedded verbatim in build.py)
  check.py      the round-trip check
  render.py     markdown / SQL / Mermaid / evidence
  site.py       static gallery
  cli.py        run, build, demo, schema, site
```

## Credits

Inspired by the *format* of [REA (Reverse Engineer Anything)](https://github.com/morluto/rea), a very different tool for reverse engineering binaries and apps with AI agents. dash2pipe is **not affiliated with REA** and shares no code with it.

MIT licensed. See [LICENSE](LICENSE).
