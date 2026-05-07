"""Claude (Anthropic) provider."""

from __future__ import annotations

import os
from pathlib import Path
from anthropic import Anthropic
from llmwiki.llm.provider import LLMProvider, SourceResult


class ClaudeProvider(LLMProvider):
    """LLM provider using Claude via the Anthropic API."""

    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY")
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-sonnet-4-6-20250514"

    def _chat(self, system: str, user: str) -> str:
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return resp.content[0].text

    def process_source(self, title: str, content: str, existing_pages: list[Path]) -> SourceResult:
        existing_list = "\n".join(str(p.name) for p in existing_pages[:50])
        prompt = f"""You are maintaining a persistent wiki knowledge base. I am giving you a new source document.

Source title: {title}

Existing wiki pages:
{existing_list}

--- SOURCE CONTENT ---
{content[:10000]}
--- END SOURCE ---

Respond with ONLY a JSON object in this exact format:
```json
{{
  "one_line_summary": "One sentence summary of this source",
  "summary_page": "# Source: {title}\\n\\n## Summary\\n...full summary page content...\\n\\n## Key Points\\n...\\n\\n## Cross-References\\n...links to related pages using [[Page Title]] format...",
  "new_pages": {{
    "Page Title": "full content for this new or updated page",
    "Another Page": "..."
  }},
  "page_summaries": {{
    "Page Title": "one-line summary"
  }}
}}
```

Create 3-8 new or updated pages covering:
- Key entities (people, organizations, places) mentioned
- Key concepts and ideas
- Connections to existing wiki pages (use [[Page Title]] format)
- Note any contradictions with existing knowledge
- Extract the most important claims

Be thorough but focused. Cross-reference aggressively with existing pages."""

        result = self._chat(
            system="You are a precise wiki maintenance assistant. You extract, synthesize, and organize information from source documents into a structured wiki. You always respond with valid JSON.",
            user=prompt,
        )

        # Extract JSON from response
        import json
        json_str = result
        if "```json" in result:
            json_str = result.split("```json")[1].split("```")[0].strip()
        elif "```" in result:
            json_str = result.split("```")[1].split("```")[0].strip()

        data = json.loads(json_str)
        return SourceResult(
            one_line_summary=data["one_line_summary"],
            summary_page=data["summary_page"],
            new_pages=data.get("new_pages", {}),
            page_summaries=data.get("page_summaries", {}),
        )

    def answer_question(self, question: str, context: str) -> str:
        prompt = f"""Answer the following question based on the wiki content provided.

## Question
{question}

## Wiki Context
{context[:15000]}

---

Provide a well-organized answer with citations. Use [[Page Title]] format when referencing wiki pages.
If the wiki content doesn't contain enough information to answer, say so explicitly."""

        return self._chat(
            system="You are a knowledgeable wiki assistant. You answer questions by synthesizing information from the provided wiki content. You always cite your sources using [[Page Title]] format.",
            user=prompt,
        )

    def generate_title(self, question: str) -> str:
        prompt = f"Generate a concise wiki page title (kebab-case) for this question: {question}"
        result = self._chat(
            system="Generate only a short title, no explanation.",
            user=prompt,
        )
        return result.strip().strip('"').strip("'")

    def check_wiki_health(self, page_contents: dict[Path, str]) -> list[dict]:
        # Build a summary of all pages
        context_parts = []
        for path, content in page_contents.items():
            # Truncate long pages
            truncated = content[:3000] if len(content) > 3000 else content
            context_parts.append(f"## {path.name}\n\n{truncated}")

        context = "\n\n".join(context_parts)[:50000]

        prompt = f"""Review these wiki pages for issues. Look for:
- Contradictions between pages
- Stale claims that conflict with newer information
- Pages that need updates based on newer sources
- Missing cross-references

## Pages
{context}

Respond with a JSON array of issues:
```json
[
  {{"type": "contradiction", "severity": "error", "page": "page-a.md", "message": "Contradicts page-b.md on topic X"}},
  ...
]
```"""

        result = self._chat(
            system="You are a wiki health checker. Find contradictions, inconsistencies, and stale information across wiki pages.",
            user=prompt,
        )

        import json
        json_str = result
        if "```json" in result:
            json_str = result.split("```json")[1].split("```")[0].strip()
        elif "```" in result:
            json_str = result.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            return []
