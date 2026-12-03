"""Blueprint -> every output file, in one call. Shared by the CLI and the tests."""

from __future__ import annotations

import shutil
from pathlib import Path

from .check import check_roundtrip
from .models import Blueprint, MetricCheck
from .pipeline import write_pipeline
from .render import render_outputs


def build_all(bp: Blueprint, out_dir: Path, seed: int = 42,
              screenshot: Path | None = None) -> list[MetricCheck]:
    """Write the pipeline, run the round-trip check and render every output. Returns the checks."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_pipeline(bp, out_dir, seed=seed)
    checks = check_roundtrip(bp, out_dir / "pipeline" / "data.duckdb")
    render_outputs(bp, out_dir, checks)
    if screenshot is not None:
        shutil.copyfile(screenshot, out_dir / f"screenshot{Path(screenshot).suffix.lower()}")
    return checks


def summarize(checks: list[MetricCheck]) -> str:
    counts = {s: sum(1 for c in checks if c.status == s)
              for s in ("match", "mismatch", "unchecked", "sql_invalid")}
    return (f"round-trip check: {counts['match']} match, {counts['mismatch']} mismatch, "
            f"{counts['unchecked']} unchecked, {counts['sql_invalid']} sql_invalid")
