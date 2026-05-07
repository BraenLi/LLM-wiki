"""LLM Wiki CLI - Build and maintain a persistent knowledge base wiki."""

import typer
from pathlib import Path

from llmwiki.operations.ingest import ingest_source
from llmwiki.operations.query import query_wiki
from llmwiki.operations.lint import lint_wiki
from llmwiki.wiki.manager import WikiManager

app = typer.Typer(
    name="llmwiki",
    help="LLM-maintained persistent knowledge base",
    add_completion=False,
)


def _get_manager(ctx: typer.Context) -> WikiManager:
    wiki_dir = ctx.obj.get("wiki_dir") if ctx.obj else None
    return WikiManager(Path(wiki_dir) if wiki_dir else None)


@app.callback()
def main(
    ctx: typer.Context,
    wiki_dir: str = typer.Option(
        ".",
        "--dir", "-d",
        help="Wiki root directory",
    ),
):
    """LLM Wiki - An LLM-maintained persistent knowledge base."""
    ctx.obj = {"wiki_dir": wiki_dir}


# ── Init ──────────────────────────────────────────────────────────────

@app.command()
def init(
    ctx: typer.Context,
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite existing structure"),
):
    """Initialize a new wiki directory structure."""
    manager = _get_manager(ctx)
    manager.init(force=force)
    typer.echo(f"Wiki initialized at {manager.root}")


# ── Ingest ────────────────────────────────────────────────────────────

@app.command()
def ingest(
    ctx: typer.Context,
    path: Path = typer.Argument(..., help="Path to source file or directory"),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Process directories recursively"),
    batch: bool = typer.Option(False, "--batch", help="Batch mode: process without interactive discussion"),
):
    """Ingest a source document into the wiki."""
    manager = _get_manager(ctx)
    ingest_source(manager, path, recursive=recursive, batch=batch)


# ── Query ─────────────────────────────────────────────────────────────

@app.command()
def query(
    ctx: typer.Context,
    question: str = typer.Argument(..., help="Your question"),
    save: bool = typer.Option(False, "--save", "-s", help="Save the answer as a new wiki page"),
    title: str = typer.Option(None, "--title", "-t", help="Title for saved answer page"),
):
    """Ask a question against the wiki."""
    manager = _get_manager(ctx)
    query_wiki(manager, question, save=save, title=title)


# ── Lint ──────────────────────────────────────────────────────────────

@app.command()
def lint(
    ctx: typer.Context,
    fix: bool = typer.Option(False, "--fix", help="Auto-fix issues (update links, add cross-refs)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show issues without fixing"),
):
    """Health-check the wiki for contradictions, stale claims, and orphans."""
    manager = _get_manager(ctx)
    lint_wiki(manager, fix=fix, dry_run=dry_run)


# ── Index ─────────────────────────────────────────────────────────────

@app.command()
def index(ctx: typer.Context):
    """Display the current wiki index."""
    manager = _get_manager(ctx)
    manager.display_index()


# ── Log ───────────────────────────────────────────────────────────────

@app.command()
def log(
    ctx: typer.Context,
    n: int = typer.Option(10, "-n", help="Number of recent entries"),
):
    """Show recent wiki activity log."""
    manager = _get_manager(ctx)
    manager.display_log(n)


# ── Schema ────────────────────────────────────────────────────────────

@app.command()
def schema(
    ctx: typer.Context,
    domain: str = typer.Option(
        "general",
        "--domain",
        help="Schema domain (general, research, business, personal)",
    ),
):
    """Generate or display the wiki schema."""
    manager = _get_manager(ctx)
    manager.generate_schema(domain)
