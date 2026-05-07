"""LLM provider abstraction."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SourceResult:
    """Result from processing a source document."""

    one_line_summary: str
    summary_page: str
    new_pages: dict[str, str]  # title -> content
    page_summaries: dict[str, str]  # title -> one-line summary


class LLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    def process_source(
        self,
        title: str,
        content: str,
        existing_pages: list[Path],
    ) -> SourceResult:
        """Process a new source document and return wiki updates."""
        ...

    @abstractmethod
    def answer_question(self, question: str, context: str) -> str:
        """Synthesize an answer from wiki context."""
        ...

    @abstractmethod
    def generate_title(self, question: str) -> str:
        """Generate a wiki page title from a question."""
        ...

    @abstractmethod
    def check_wiki_health(self, page_contents: dict[Path, str]) -> list[dict]:
        """Check for contradictions and stale claims across pages."""
        ...


def get_llm_provider() -> LLMProvider:
    """Get the configured LLM provider.

    Priority: CLAUDE_API_KEY > OPENAI_API_KEY
    Override with LLMWIKI_PROVIDER=claude|openai
    """
    provider = os.environ.get("LLMWIKI_PROVIDER", "").lower()

    if not provider:
        if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY"):
            provider = "claude"
        elif os.environ.get("OPENAI_API_KEY"):
            provider = "openai"
        else:
            raise RuntimeError(
                "No LLM API key found. Set ANTHROPIC_API_KEY, CLAUDE_API_KEY, or OPENAI_API_KEY, "
                "or set LLMWIKI_PROVIDER=mock for testing."
            )

    if provider == "claude":
        from llmwiki.llm.providers.claude import ClaudeProvider
        return ClaudeProvider()
    elif provider == "openai":
        from llmwiki.llm.providers.openai import OpenAIProvider
        return OpenAIProvider()
    elif provider == "mock":
        from llmwiki.llm.providers.mock import MockProvider
        return MockProvider()
    else:
        raise ValueError(f"Unknown provider: {provider}")
