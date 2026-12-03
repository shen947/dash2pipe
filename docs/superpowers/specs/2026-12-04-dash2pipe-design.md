# dash2pipe (working name): design

Status: approved by Shubham on 2026-12-04 (option A). Updated the same day with the web page and bring-your-own-key decisions.

## Intent and why
A portfolio project that gets Shubham noticed by recruiters and on GitHub, and gives him real work to post about on LinkedIn instead of filler. Inspired by the viral REA ("Reverse Engineer Anything", morluto/rea) format, applied to data. Not affiliated with REA; credit it as inspiration, do not reuse the name.

## What it does
Input: a screenshot of a dashboard or report.
Output (one folder):
1. Metrics: each visible metric with a plain definition, grain, and a confidence level.
2. Guessed data model: tables, keys, joins (ER diagram in Mermaid).
3. SQL: one query per metric.
4. Runnable mini pipeline: synthetic data generator + DuckDB build, one command to run.
5. Evidence report: what was read directly from the screenshot vs. what was guessed.

## The differentiator (what makes it not slop)
Round-trip check: the synthetic data is seeded so the numbers visible in the screenshot (totals, counts, averages) are reproduced by the generated SQL. The tool reports match / mismatch / unchecked per metric. Output is always labelled an inference, never "the real schema".

## Goals
- Works end to end on 3 real public dashboards, one command, no setup beyond an API key.
- Honest about uncertainty.
- README with demo GIF, one-line install, before/after examples.
- A free static web page (GitHub Pages) showing sample results, so people without an API key can still see what it does.

## Non-goals
- Recovering any company's real schema or internals.
- Private or logged-in dashboards.
- A hosted live service on the author's API key (cost and abuse), accounts, multi-user.
- A live in-browser run with the visitor's own key (possible later, not v1).
- Binary or software reverse engineering (that is REA's job).

## Anti-goals (failure even if it technically works)
- Confident claims the tool cannot back up.
- Generated pipelines that do not run.
- Posts that read as generic AI content.

## Constraints
- Built around a job and a notice period: weekends only, three phases.
- Users bring their own Anthropic API key; the tool never stores or logs it. Samples and the offline `demo` command need no key.
- Only screenshots of public dashboards (credited) or his own.

## Approaches considered
- A. Screenshot to data blueprint (chosen by Shubham).
- B. Teardown series without a tool: low risk, little for GitHub to star.
- C. Full "REA for data" agent: most ambitious, most likely to stall. Possible later extension, including an MCP/skill wrapper.

## Decisions (builder's calls, confirmed unless noted)
- Python CLI is the core; the web page is a static gallery of pre-generated samples (Shubham's idea: free hosting, samples instead of a shared key).
- DuckDB for the generated pipelines; Pydantic for structured model output.
- Outputs are Markdown, SQL, Mermaid and Python files.
- MIT licence.
- v1 seeding covers sum, count and avg metrics without filters; everything else is reported as unchecked.

## Phases
1. Weekend 1: MVP on one dashboard (screenshot to metrics, model, SQL).
2. Weekend 2: synthetic data + DuckDB pipeline + round-trip check; run on two more dashboards.
3. Weekend 3: gallery page, README, demo GIF, 60-90s demo video, three case-study posts. Prefer UAE-relevant public dashboards for the case studies.

## Left to the builder
- Final name and which 3 dashboards.
- Prompt design, repo layout, how mismatches are scored.
