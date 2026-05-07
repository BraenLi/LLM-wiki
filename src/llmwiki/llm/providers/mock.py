"""Mock provider for testing (no API key needed)."""

from __future__ import annotations

from pathlib import Path
from llmwiki.llm.provider import LLMProvider, SourceResult


class MockProvider(LLMProvider):
    """Dummy provider for testing without API keys."""

    def process_source(self, title: str, content: str, existing_pages: list[Path]) -> SourceResult:
        return SourceResult(
            one_line_summary=f"Mock summary of '{title}'",
            summary_page=f"# Source: {title}\n\n## Summary\n\nThis is a mock summary page.\n\n## Key Points\n\n- Point 1\n- Point 2\n\n## Cross-References\n\nNone yet.",
            new_pages={
                f"Mock Concept from {title}": f"# Mock Concept from {title}\n\nThis is a mock concept page extracted from '{title}'.\n",
            },
            page_summaries={
                f"Mock Concept from {title}": f"Concept extracted from {title}",
            },
        )

    def answer_question(self, question: str, context: str) -> str:
        return f"[Mock Answer] This is a simulated answer to: '{question}'\n\nThe wiki context contains {len(context)} characters.\n\n> This is a mock response. Set up an API key for real answers."

    def generate_title(self, question: str) -> str:
        return question.lower().replace(" ", "-").replace("?", "")

    def check_wiki_health(self, page_contents: dict[Path, str]) -> list[dict]:
        return []
