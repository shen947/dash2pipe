"""Write a Blueprint (and optional round-trip checks) to a folder of readable files."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

from .models import Blueprint, MetricCheck

DISCLAIMER = "Inference, not the real schema."
EXPLAINER = (
    "dash2pipe read one screenshot and guessed how the data behind it could be modelled. "
    "Nothing here is known about any real system."
)


def slugify(name: str) -> str:
    """Safe, stable, lowercase-ASCII identifier/filename for any text (Arabic included)."""
    ascii_text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")
    return slug or "metric_" + hashlib.sha1(name.encode("utf-8")).hexdigest()[:6]


def unique_slugs(names: list[str]) -> list[str]:
    """slugify every name, adding _2, _3 ... so no two results collide."""
    seen: dict[str, int] = {}
    result = []
    for name in names:
        slug = slugify(name)
        seen[slug] = seen.get(slug, 0) + 1
        result.append(slug if seen[slug] == 1 else f"{slug}_{seen[slug]}")
    return result


def _split_ref(ref: str) -> tuple[str, str] | None:
    if "." not in ref:
        return None
    table, column = ref.rsplit(".", 1)
    return table, column


def to_mermaid(bp: Blueprint) -> str:
    kinds = {t.name: t.kind for t in bp.tables}
    fk_cols = set()
    for join in bp.joins:
        for ref in (join.left, join.right):
            parts = _split_ref(ref)
            if parts and kinds.get(parts[0]) == "fact":
                fk_cols.add(parts)
    lines = ["erDiagram"]
    for table in bp.tables:
        lines.append(f"    {slugify(table.name)} {{")
        for col in table.columns:
            key = ""
            if col.role == "key":
                key = " FK" if (table.name, col.name) in fk_cols else " PK"
            lines.append(f"        {col.type} {slugify(col.name)}{key}")
        lines.append("    }")
    for join in bp.joins:
        left, right = _split_ref(join.left), _split_ref(join.right)
        if not left or not right:
            continue
        label = slugify(left[1])
        lk, rk = kinds.get(left[0]), kinds.get(right[0])
        if lk == "fact" and rk == "dim":
            lines.append(f'    {slugify(left[0])} }}o--|| {slugify(right[0])} : "{label}"')
        elif lk == "dim" and rk == "fact":
            lines.append(f'    {slugify(right[0])} }}o--|| {slugify(left[0])} : "{label}"')
        else:
            lines.append(f'    {slugify(left[0])} }}o--o{{ {slugify(right[0])} : "{label}"')
    return "\n".join(lines) + "\n"


def _cell(text: object) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _checks_table(checks: list[MetricCheck]) -> str:
    rows = ["| Metric | Status | On screen | Reproduced | Detail |", "|---|---|---|---|---|"]
    for c in checks:
        exp = "" if c.expected is None else f"{c.expected:,.2f}"
        act = "" if c.actual is None else f"{c.actual:,.2f}"
        rows.append(f"| {_cell(c.name)} | {c.status} | {exp} | {act} | {_cell(c.detail)} |")
    return "\n".join(rows)


def _evidence(bp: Blueprint, checks: list[MetricCheck] | None) -> str:
    def line(m) -> str:
        shown = f"shown as `{_one_line(m.observed.raw)}`" if m.observed else "no number visible"
        return f"- **{_one_line(m.name)}**: {_one_line(m.definition)} ({shown}; confidence {m.confidence})"

    seen = [line(m) for m in bp.metrics if m.source == "seen"] or ["- (none)"]
    guessed = [line(m) for m in bp.metrics if m.source == "guessed"] or ["- (none)"]
    parts = [DISCLAIMER, "", EXPLAINER, "", "## Read from the screenshot", *seen, "",
             "## Guessed", *guessed, ""]
    if checks is not None:
        counts = {s: sum(1 for c in checks if c.status == s)
                  for s in ("match", "mismatch", "unchecked", "sql_invalid")}
        parts += [
            "## Round-trip check",
            "",
            "The synthetic data was built so the numbers on screen should be reproducible. "
            "Each metric's SQL was run on it and compared (1% tolerance).",
            "",
            f"match {counts['match']} · mismatch {counts['mismatch']} · "
            f"unchecked {counts['unchecked']} · sql_invalid {counts['sql_invalid']}",
            "",
            _checks_table(checks),
            "",
        ]
    if bp.notes:
        parts += ["## Notes", *[f"- {_one_line(n)}" for n in bp.notes], ""]
    return "\n".join(parts)


def _blueprint_md(bp: Blueprint) -> str:
    parts = [f"# {_one_line(bp.title) or 'Untitled dashboard'}", "", f"> {DISCLAIMER} {EXPLAINER}", "",
             "## Metrics", "",
             "| Metric | Definition | Aggregation | On screen | Source | Confidence |",
             "|---|---|---|---|---|---|"]
    for m in bp.metrics:
        shown = m.observed.raw if m.observed else ""
        parts.append(f"| {_cell(m.name)} | {_cell(m.definition)} | {m.aggregation} | {_cell(shown)} "
                     f"| {m.source} | {m.confidence} |")
    parts += ["", "## Data model", "", "```mermaid", to_mermaid(bp).rstrip(), "```", "", "## Tables", ""]
    for t in bp.tables:
        cols = ", ".join(f"`{_one_line(c.name)}` ({c.type}, {c.role})" for c in t.columns)
        parts.append(f"- **{_one_line(t.name)}** ({t.kind}): {cols}")
    parts.append("")
    return "\n".join(parts)


def render_outputs(bp: Blueprint, out_dir: Path, checks: list[MetricCheck] | None = None) -> None:
    """Write blueprint.md, blueprint.json, model.mmd, evidence.md, metrics/*.sql (+ checks.json)."""
    out_dir = Path(out_dir)
    (out_dir / "metrics").mkdir(parents=True, exist_ok=True)

    def write(rel: str, text: str) -> None:
        (out_dir / rel).write_text(text, encoding="utf-8")

    write("blueprint.json", bp.model_dump_json(indent=2))
    write("blueprint.md", _blueprint_md(bp))
    write("model.mmd", to_mermaid(bp))
    write("evidence.md", _evidence(bp, checks))
    for metric, slug in zip(bp.metrics, unique_slugs([m.name for m in bp.metrics])):
        header = [f"-- {_one_line(metric.name)}", f"-- {_one_line(metric.definition)}",
                  f"-- source: {metric.source} | confidence: {metric.confidence}"]
        write(f"metrics/{slug}.sql", "\n".join(header) + "\n" + metric.sql.strip() + "\n")
    if checks is not None:
        write("checks.json", json.dumps([c.model_dump() for c in checks], indent=2))
