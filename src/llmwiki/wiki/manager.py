"""Wiki manager - orchestrates the wiki directory structure, index, and log."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime

from llmwiki.wiki.index import WikiIndex
from llmwiki.wiki.log import WikiLog


class WikiManager:
    """Manages the wiki directory structure and core operations."""

    def __init__(self, root: Path | None = None):
        self.root = (root or Path(".")).resolve()
        self.raw_dir = self.root / "raw"
        self.wiki_dir = self.root / "wiki"
        self.schema_path = self.root / "SCHEMA.md"
        self.index = WikiIndex(self.root / "index.md")
        self.log = WikiLog(self.root / "log.md")

    # ── Init ──────────────────────────────────────────────────────

    def init(self, force: bool = False) -> None:
        """Create the wiki directory structure."""
        if (self.root / "index.md").exists() and not force:
            from rich import print as rprint
            rprint(f"[yellow]Wiki already initialized at {self.root}. Use --force to overwrite.[/yellow]")
            return

        self.raw_dir.mkdir(parents=True, exist_ok=True)
        (self.raw_dir / "assets").mkdir(exist_ok=True)
        self.wiki_dir.mkdir(parents=True, exist_ok=True)

        # Create index.md if not present
        if not self.index.path.exists():
            self.index.init()

        # Create log.md if not present
        if not self.log.path.exists():
            self.log.init()

        # Create schema if not present
        if not self.schema_path.exists():
            self.schema_path.write_text(_DEFAULT_SCHEMA, encoding="utf-8")

        # Create .gitignore
        gitignore = self.root / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text(".env\n__pycache__/\n*.pyc\n")

    # ── Helpers ───────────────────────────────────────────────────

    def page_path(self, title: str) -> Path:
        """Get the file path for a wiki page from its title."""
        safe = title.lower().replace(" ", "-").replace("/", "-")
        return self.wiki_dir / f"{safe}.md"

    def list_pages(self) -> list[Path]:
        """List all wiki pages."""
        return sorted(self.wiki_dir.glob("*.md"))

    def read_page(self, path: Path) -> str:
        """Read a wiki page."""
        return path.read_text(encoding="utf-8")

    def write_page(self, path: Path, content: str) -> None:
        """Write a wiki page."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def append_page(self, path: Path, content: str) -> None:
        """Append content to a wiki page."""
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n" + content)

    def page_exists(self, title: str) -> bool:
        """Check if a wiki page exists."""
        return self.page_path(title).exists()

    # ── Display ───────────────────────────────────────────────────

    def display_index(self) -> None:
        """Print the current index."""
        from rich.console import Console
        from rich.table import Table

        console = Console()
        if not self.index.path.exists():
            console.print("[red]Index not found. Run 'llmwiki init' first.[/red]")
            return

        table = Table(title="Wiki Index")
        table.add_column("Category")
        table.add_column("Page")
        table.add_column("Summary")
        table.add_column("Updated")

        for category, entries in self.index.entries.items():
            for entry in entries:
                table.add_row(
                    category,
                    entry["title"],
                    entry.get("summary", ""),
                    entry.get("updated", ""),
                )

        console.print(table)

    def display_log(self, n: int = 10) -> None:
        """Print recent log entries."""
        from rich.console import Console

        console = Console()
        entries = self.log.recent(n)
        if not entries:
            console.print("[yellow]No log entries yet.[/yellow]")
            return

        for entry in entries:
            console.print(f"  {entry}")

    def generate_schema(self, domain: str = "general") -> None:
        """Generate a schema file for the wiki."""
        schema = _SCHEMAS.get(domain, _SCHEMAS["general"])
        self.schema_path.write_text(schema, encoding="utf-8")
        from rich import print as rprint
        rprint(f"[green]Schema generated at {self.schema_path} (domain: {domain})[/green]")


# ── Default Schema ────────────────────────────────────────────────────

_DEFAULT_SCHEMA = """\
# Wiki Schema

This document defines how this wiki is structured and maintained.

## Directory Structure

```
wiki-root/
├── raw/            # Immutable source documents (never modified)
│   └── assets/     # Downloaded images and attachments
├── wiki/           # LLM-generated wiki pages
├── index.md        # Content catalog of all wiki pages
├── log.md          # Chronological activity log
└── SCHEMA.md       # This file
```

## Page Conventions

- All wiki pages are markdown files in `wiki/`
- File names are kebab-case: `my-topic.md`
- Each page starts with a YAML frontmatter block:
  ```yaml
  ---
  title: My Topic
  category: concept  # concept | entity | source | analysis | query
  created: 2026-05-07
  updated: 2026-05-07
  sources: []        # list of source file references
  tags: []           # optional tags
  ---
  ```

## Cross-References

- Use `[[Page Title]]` for internal wiki links
- Update cross-references when modifying pages
- Avoid orphan pages — every page should have at least one inbound link

## Index Maintenance

- Update `index.md` on every ingest
- Each entry: title, one-line summary, category, date
- Keep the index organized by category

## Log Format

- Append-only, chronological
- Entry format: `## [YYYY-MM-DD] type | Title`
- Types: `ingest`, `query`, `lint`, `update`

## Workflows

### Ingest
1. Read the source document from `raw/`
2. Extract key information and takeaways
3. Create or update relevant wiki pages
4. Update cross-references across the wiki
5. Update `index.md`
6. Append an entry to `log.md`

### Query
1. Read `index.md` to find relevant pages
2. Read the relevant wiki pages
3. Synthesize an answer with citations
4. Optionally save the answer as a new wiki page
5. Append an entry to `log.md`

### Lint
1. Scan all wiki pages for issues
2. Check for: contradictions, stale claims, orphan pages, missing cross-refs
3. Report findings and suggest fixes
4. Apply fixes if `--fix` is enabled
"""

_SCHEMAS = {
    "general": _DEFAULT_SCHEMA,
    "research": """\
# Wiki Schema — Research

## Directory Structure

```
wiki-root/
├── raw/            # Papers, articles, reports (immutable)
│   └── assets/
├── wiki/
│   ├── concepts/   # Key concepts and theories
│   ├── entities/   # Researchers, institutions, organizations
│   ├── sources/    # Paper/article summary pages
│   └── synthesis/  # Evolving thesis and analysis
├── index.md
├── log.md
└── SCHEMA.md
```

## Page Format

Each page has YAML frontmatter with: title, category, created, updated, sources, tags.

For source pages, include:
- `authors`: list of authors
- `publication`: journal/conference
- `year`: publication year
- `key_findings`: list of key findings

## Workflows

### Ingest a Paper
1. Read from `raw/`, extract abstract, methodology, findings
2. Create `wiki/sources/<paper-title>.md`
3. Update concept pages for new theories/methods
4. Update entity pages for authors/institutions
5. Note contradictions with existing sources
6. Update index and log

### Query
1. Search index for relevant papers/concepts
2. Synthesize across sources
3. Cite specific sources with [[page]] links
4. Save analyses to `wiki/synthesis/`

### Lint
- Check for superseded findings
- Flag contradictory claims across sources
- Identify gaps in coverage
""",
    "business": """\
# Wiki Schema — Business/Team

## Directory Structure

```
wiki-root/
├── raw/            # Meeting notes, docs, Slack exports (immutable)
│   └── assets/
├── wiki/
│   ├── projects/   # Project status and documentation
│   ├── people/     # Team members, stakeholders, contacts
│   ├── decisions/  # Key decisions and rationale
│   ├── processes/  # Workflows and procedures
│   └── insights/   # Customer insights, learnings
├── index.md
├── log.md
└── SCHEMA.md
```

## Page Format

Standard YAML frontmatter. For project pages, include:
- `status`: active | paused | complete | cancelled
- `owner`: responsible person
- `deadline`: if applicable

## Workflows

### Ingest (Meeting Note / Document)
1. Read from `raw/`
2. Extract action items, decisions, key info
3. Update relevant project pages
4. Update people pages with new context
5. Create decision records for important decisions
6. Update index and log

### Query
- Answer with citations to source documents
- Save analyses and comparisons as insight pages

### Lint
- Check for outdated project statuses
- Flag unresolved action items
- Identify orphan pages
""",
    "personal": """\
# Wiki Schema — Personal Knowledge

## Directory Structure

```
wiki-root/
├── raw/            # Journal entries, articles, notes (immutable)
│   └── assets/
├── wiki/
│   ├── topics/     # Topic pages (health, goals, interests)
│   ├── entries/    # Source summary pages
│   ├── insights/   # Personal insights and patterns
│   └── goals/      # Goals and tracking
├── index.md
├── log.md
└── SCHEMA.md
```

## Workflows

### Ingest
1. Read source, extract key info
2. Update relevant topic pages
3. Note patterns and connections
4. Update index and log

### Query
- Synthesize across journal entries and sources
- Track patterns over time

### Lint
- Look for outdated goals
- Check for emerging patterns worth documenting
""",
}
