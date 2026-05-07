"""Ingest operation — read sources and integrate into the wiki."""

from __future__ import annotations

from pathlib import Path

from llmwiki.wiki.manager import WikiManager
from llmwiki.llm.provider import get_llm_provider


def ingest_source(
    manager: WikiManager,
    path: Path,
    *,
    recursive: bool = False,
    batch: bool = False,
) -> None:
    """Ingest a source document into the wiki.

    Workflow:
    1. Read the source file(s)
    2. Extract key information
    3. Create or update wiki pages
    4. Update cross-references
    5. Update index
    6. Append to log
    """
    sources = _collect_sources(path, recursive)

    for source_path in sources:
        content = source_path.read_text(encoding="utf-8")
        title = source_path.stem.replace("-", " ").replace("_", " ").title()

        print(f"Processing: {source_path.name}")

        # Copy source to raw/
        dest = manager.raw_dir / source_path.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")

        # Use LLM to process the source
        llm = get_llm_provider()
        result = llm.process_source(
            title=title,
            content=content,
            existing_pages=manager.list_pages(),
        )

        # Create the source summary page
        summary_path = manager.page_path(f"source: {title}")
        manager.write_page(summary_path, result.summary_page)

        # Update/create entity and concept pages
        for page_title, page_content in result.new_pages.items():
            page_path = manager.page_path(page_title)
            if page_path.exists():
                # Merge with existing content
                existing = manager.read_page(page_path)
                manager.write_page(page_path, existing + "\n\n" + page_content)
            else:
                manager.write_page(page_path, page_content)

        # Update index entries
        manager.index.add_entry(
            category="sources",
            title=f"Source: {title}",
            summary=result.one_line_summary,
            sources=[source_path.name],
        )

        for page_title in result.new_pages:
            manager.index.add_entry(
                category="concepts",
                title=page_title,
                summary=result.page_summaries.get(page_title, ""),
            )

        # Append to log
        manager.log.append(
            log_type="ingest",
            title=title,
            details=f"Source: {source_path.name}\nPages touched: {len(result.new_pages) + 1}",
        )

        if not batch:
            print(f"\n  Summary: {result.one_line_summary}")
            print(f"  Pages created/updated: {len(result.new_pages) + 1}")
            print(f"  New pages: {', '.join(result.new_pages.keys())}")

    print(f"\nDone. Processed {len(sources)} source(s).")


def _collect_sources(path: Path, recursive: bool) -> list[Path]:
    """Collect source files from a path."""
    if path.is_file():
        return [path]

    if path.is_dir():
        pattern = "**/*" if recursive else "*"
        text_extensions = {".md", ".txt", ".html", ".pdf", ".csv", ".json", ".rst"}
        files = []
        for f in path.glob(pattern):
            if f.is_file() and f.suffix.lower() in text_extensions:
                files.append(f)
        return sorted(files)

    raise FileNotFoundError(f"Path not found: {path}")
