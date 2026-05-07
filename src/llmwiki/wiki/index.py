"""Wiki index — content-oriented catalog of all wiki pages."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime
from typing import TypedDict


class IndexEntry(TypedDict, total=False):
    title: str
    summary: str
    category: str
    updated: str
    sources: list[str]


class WikiIndex:
    """Manages the wiki index.md file."""

    def __init__(self, path: Path):
        self.path = path
        self.entries: dict[str, list[IndexEntry]] = {}

    def init(self) -> None:
        """Create a new index file."""
        content = "# Wiki Index\n\n"
        for category in ("sources", "entities", "concepts", "analysis", "queries"):
            content += f"## {category.capitalize()}\n\n"
            content += "_No pages yet._\n\n"
        self.path.write_text(content, encoding="utf-8")

    def load(self) -> None:
        """Parse the index file into structured entries."""
        if not self.path.exists():
            return

        content = self.path.read_text(encoding="utf-8")
        self.entries = {}
        current_category = ""

        for line in content.splitlines():
            if line.startswith("## "):
                current_category = line[3:].strip()
                self.entries[current_category] = []
            elif line.startswith("- [") and current_category:
                # Parse: - [Title](path) — summary
                parts = line.split(" — ", 1)
                link_part = parts[0]
                summary = parts[1].strip() if len(parts) > 1 else ""

                # Extract title from [Title](path)
                title_start = link_part.index("[") + 1
                title_end = link_part.index("]")
                title = link_part[title_start:title_end]

                self.entries.setdefault(current_category, []).append(
                    IndexEntry(title=title, summary=summary, category=current_category)
                )

    def add_entry(
        self,
        category: str,
        title: str,
        summary: str = "",
        sources: list[str] | None = None,
    ) -> None:
        """Add or update an entry in the index."""
        self.load()

        entry = IndexEntry(
            title=title,
            summary=summary,
            category=category,
            updated=datetime.now().strftime("%Y-%m-%d"),
            sources=sources or [],
        )

        entries = self.entries.get(category, [])
        # Update existing or append
        for i, e in enumerate(entries):
            if e.get("title") == title:
                entries[i] = entry
                break
        else:
            entries.append(entry)

        self.entries[category] = entries
        self._save()

    def remove_entry(self, category: str, title: str) -> None:
        """Remove an entry from the index."""
        self.load()
        entries = self.entries.get(category, [])
        self.entries[category] = [e for e in entries if e.get("title") != title]
        self._save()

    def find_by_title(self, title: str) -> IndexEntry | None:
        """Find an entry by title across all categories."""
        self.load()
        for entries in self.entries.values():
            for entry in entries:
                if entry.get("title") == title:
                    return entry
        return None

    def search(self, query: str) -> list[IndexEntry]:
        """Search entries by title or summary text."""
        self.load()
        query_lower = query.lower()
        results = []
        for entries in self.entries.values():
            for entry in entries:
                if (
                    query_lower in entry.get("title", "").lower()
                    or query_lower in entry.get("summary", "").lower()
                ):
                    results.append(entry)
        return results

    def _save(self) -> None:
        """Write the index back to disk."""
        content = "# Wiki Index\n\n"
        for category, entries in self.entries.items():
            content += f"## {category.capitalize()}\n\n"
            if entries:
                for entry in entries:
                    title = entry.get("title", "Untitled")
                    summary = entry.get("summary", "")
                    line = f"- [{title}](wiki/{title.lower().replace(' ', '-')}.md)"
                    if summary:
                        line += f" — {summary}"
                    content += line + "\n"
            else:
                content += "_No pages yet._\n"
            content += "\n"

        self.path.write_text(content, encoding="utf-8")
