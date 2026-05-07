"""Wiki log — chronological, append-only activity record."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime


class WikiLog:
    """Manages the wiki log.md file."""

    def __init__(self, path: Path):
        self.path = path

    def init(self) -> None:
        """Create a new log file."""
        content = "# Wiki Log\n\n"
        self.path.write_text(content, encoding="utf-8")

    def append(self, log_type: str, title: str, details: str = "") -> None:
        """Append a new entry to the log.

        Format: ## [YYYY-MM-DD] type | Title
        """
        date = datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"## [{date}] {log_type} | {title}\n\n"
        if details:
            entry += f"{details}\n\n"

        with open(self.path, "a", encoding="utf-8") as f:
            f.write(entry)

    def recent(self, n: int = 10) -> list[str]:
        """Get the N most recent log entries."""
        if not self.path.exists():
            return []

        content = self.path.read_text(encoding="utf-8")
        entries = []
        current = ""

        for line in content.splitlines():
            if line.startswith("## ["):
                if current:
                    entries.append(current)
                current = line
            elif current:
                current += "\n" + line

        if current:
            entries.append(current)

        return entries[-n:]

    def search(self, log_type: str) -> list[str]:
        """Search log entries by type (ingest, query, lint, update)."""
        if not self.path.exists():
            return []

        content = self.path.read_text(encoding="utf-8")
        results = []
        current = ""

        for line in content.splitlines():
            if line.startswith("## ["):
                if current:
                    if f"] {log_type}" in current:
                        results.append(current)
                current = line
            elif current:
                current += "\n" + line

        if current and f"] {log_type}" in current:
            results.append(current)

        return results
