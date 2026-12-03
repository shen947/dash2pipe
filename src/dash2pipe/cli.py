"""Command line: ``dash2pipe run shot.png --out out/`` and ``dash2pipe demo --out out/``."""

from __future__ import annotations

import os
from importlib import resources
from pathlib import Path

import typer

from .extract import AnthropicClient, ExtractionError, LLMClient, extract_blueprint
from .models import Blueprint
from .workflow import build_all, summarize

app = typer.Typer(add_completion=False, no_args_is_help=True,
                  help="Turn a dashboard screenshot into an inferred data model, SQL and a runnable "
                       "DuckDB pipeline, checked against the numbers on screen. Output is an inference.")

DEFAULT_MODEL = "claude-sonnet-5-5"


def make_client(api_key: str) -> LLMClient:
    """Build the vision client. Tests replace this; the key is never stored or printed."""
    return AnthropicClient(api_key, os.environ.get("DASH2PIPE_MODEL", DEFAULT_MODEL))


def _fail(message: str, code: int) -> None:
    typer.echo(f"dash2pipe: {message}", err=True)
    raise typer.Exit(code)


@app.command()
def run(
    image: Path = typer.Argument(..., help="Screenshot of a public dashboard or your own (PNG, JPEG, WebP, GIF)."),
    out: Path = typer.Option(..., "--out", help="Folder to write the results to."),
    seed: int = typer.Option(42, "--seed", help="Seed for the synthetic data."),
) -> None:
    """Read a screenshot with Claude (your own ANTHROPIC_API_KEY) and build everything."""
    if not image.is_file():
        _fail(f"screenshot not found: {image}", 2)
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        _fail("set the ANTHROPIC_API_KEY environment variable (or try `dash2pipe demo`, which needs no key).", 2)
    try:
        bp = extract_blueprint(image, make_client(api_key))
    except ExtractionError as exc:
        _fail(str(exc), 1)
    if not bp.is_dashboard:
        _fail(f"this does not look like a dashboard: {bp.reason}", 1)
    checks = build_all(bp, out, seed=seed, screenshot=image)
    typer.echo(f"Wrote {out}/  ({len(bp.metrics)} metrics, {len(bp.tables)} tables)")
    typer.echo(summarize(checks))
    typer.echo("Remember: this is an inference from one screenshot, not the real schema.")


SAMPLES = {
    "retail": ("sample_blueprint.json", "sample_dashboard.png"),
    "saas": ("sample_saas.json", "sample_saas.png"),
    "logistics": ("sample_logistics.json", "sample_logistics.png"),
}


@app.command()
def demo(
    out: Path = typer.Option(..., "--out", help="Folder to write the results to."),
    sample: str = typer.Option("retail", "--sample", help="Bundled sample: " + ", ".join(SAMPLES) + "."),
) -> None:
    """Run on a bundled sample dashboard. No API key, no network."""
    if sample not in SAMPLES:
        _fail(f"unknown sample {sample!r}; choose one of: {', '.join(SAMPLES)}", 2)
    blueprint_file, image_file = SAMPLES[sample]
    samples = resources.files("dash2pipe") / "samples"
    bp = Blueprint.model_validate_json((samples / blueprint_file).read_text(encoding="utf-8"))
    with resources.as_file(samples / image_file) as shot:
        checks = build_all(bp, out, screenshot=Path(shot))
    typer.echo(f"Wrote {out}/  (bundled {sample} sample, {len(bp.metrics)} metrics, {len(bp.tables)} tables)")
    typer.echo(summarize(checks))


@app.command()
def site(
    samples: list[Path] = typer.Argument(..., help="Result folders made by `run` or `demo`."),
    dest: Path = typer.Option(Path("docs"), "--dest", help="Folder for the static gallery."),
) -> None:
    """Build the static gallery website from result folders."""
    from .site import build_site

    build_site(samples, dest)
    typer.echo(f"Gallery written to {dest}/index.html")


if __name__ == "__main__":
    app()
