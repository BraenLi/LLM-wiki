"""Lint operation — health-check the wiki for issues."""

from __future__ import annotations

import re
from llmwiki.wiki.manager import WikiManager
from llmwiki.llm.provider import get_llm_provider


def lint_wiki(
    manager: WikiManager,
    *,
    fix: bool = False,
    dry_run: bool = False,
) -> None:
    """Health-check the wiki.

    Checks for:
    - Orphan pages (no inbound links)
    - Broken links (references to non-existent pages)
    - Pages missing frontmatter
    - Stale pages (not updated in a long time)
    - Missing index entries
    """
    issues: list[dict] = []
    pages = manager.list_pages()
    page_titles = {p.stem.replace("-", " ").title() for p in pages}
    page_contents = {p: manager.read_page(p) for p in pages}

    # Check for orphan pages
    all_link_targets = set()
    link_pattern = re.compile(r"\[\[(.+?)\]\]")
    for path, content in page_contents.items():
        targets = link_pattern.findall(content)
        all_link_targets.update(t.lower() for t in targets)

    for path in pages:
        title = path.stem.replace("-", " ")
        if title.lower() not in all_link_targets:
            issues.append({
                "type": "orphan",
                "severity": "warning",
                "page": path.name,
                "message": f"No other page links to '{title}'",
            })

    # Check for broken links
    for path, content in page_contents.items():
        targets = link_pattern.findall(content)
        for target in targets:
            target_path = manager.page_path(target)
            if not target_path.exists():
                issues.append({
                    "type": "broken_link",
                    "severity": "error",
                    "page": path.name,
                    "message": f"Link to '{target}' but page does not exist",
                })

    # Check for missing frontmatter
    for path, content in page_contents.items():
        if not content.startswith("---"):
            issues.append({
                "type": "missing_frontmatter",
                "severity": "info",
                "page": path.name,
                "message": "Page has no YAML frontmatter",
            })

    # Check for pages missing from index
    manager.index.load()
    indexed_titles = set()
    for entries in manager.index.entries.values():
        for entry in entries:
            indexed_titles.add(entry.get("title", "").lower())

    for path in pages:
        title = path.stem.replace("-", " ").lower()
        if title not in indexed_titles:
            issues.append({
                "type": "unindexed",
                "severity": "info",
                "page": path.name,
                "message": f"Page not in index: '{title}'",
            })

    # Use LLM for semantic checks (contradictions, stale claims)
    if pages:
        llm = get_llm_provider()
        semantic_issues = llm.check_wiki_health(page_contents)
        issues.extend(semantic_issues)

    # Report
    _report_issues(issues, fix=fix, dry_run=dry_run)

    # Log the lint run
    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")
    manager.log.append(
        log_type="lint",
        title="Health check",
        details=f"Found {error_count} error(s), {warning_count} warning(s)",
    )


def _report_issues(issues: list[dict], *, fix: bool, dry_run: bool) -> None:
    """Print lint results."""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    if not issues:
        console.print("[green]No issues found. Wiki is healthy![/green]")
        return

    table = Table(title=f"Wiki Lint Results ({len(issues)} issues)")
    table.add_column("Severity")
    table.add_column("Type")
    table.add_column("Page")
    table.add_column("Message")

    for issue in issues:
        severity = issue["severity"]
        color = {"error": "red", "warning": "yellow", "info": "blue"}.get(severity, "white")
        table.add_row(
            f"[{color}]{severity.upper()}[/{color}]",
            issue["type"],
            issue["page"],
            issue["message"],
        )

    console.print(table)

    if fix and not dry_run:
        console.print("[dim]Auto-fix is not yet implemented for all issue types.[/dim]")
