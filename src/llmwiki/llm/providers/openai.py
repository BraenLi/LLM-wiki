"""OpenAI provider."""

from __future__ import annotations

import os
from pathlib import Path
from openai import OpenAI
from llmwiki.llm.provider import LLMProvider, SourceResult


class OpenAIProvider(LLMProvider):
    """LLM provider using OpenAI API."""

    def __init__(self):
        self.client = OpenAI()
        self.model = "gpt-4o"

    def _chat(self, system: str, user: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=4096,
        )
        return resp.choices[0].message.content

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
    "Page Title": "full content for this new or updated page"
  }},
  "page_summaries": {{
    "Page Title": "one-line summary"
  }}
}}
```"""

        import json
        result = self._chat(
            system="You are a precise wiki maintenance assistant. You always respond with valid JSON.",
            user=prompt,
        )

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
        return self._chat(
            system="You answer questions by synthesizing wiki content. Cite sources using [[Page Title]] format.",
            user=f"Question: {question}\n\nWiki Context:\n{context[:15000]}",
        )

    def generate_title(self, question: str) -> str:
        result = self._chat(
            system="Generate only a short kebab-case wiki page title. No explanation.",
            user=f"Generate a wiki page title for: {question}",
        )
        return result.strip().strip('"').strip("'")

    def check_wiki_health(self, page_contents: dict[Path, str]) -> list[dict]:
        import json
        context_parts = []
        for path, content in page_contents.items():
            truncated = content[:3000] if len(content) > 3000 else content
            context_parts.append(f"## {path.name}\n\n{truncated}")

        context = "\n\n".join(context_parts)[:50000]

        result = self._chat(
            system="You are a wiki health checker. Respond with a JSON array of issues.",
            user=f"""Review these wiki pages for contradictions, stale claims, and missing cross-references.

{context}

Respond with: ```json[{{"type": "...", "severity": "error|warning|info", "page": "...", "message": "..."}}]```""",
        )

        json_str = result
        if "```json" in result:
            json_str = result.split("```json")[1].split("```")[0].strip()
        elif "```" in result:
            json_str = result.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            return []
