# LLM Wiki

LLM-maintained persistent knowledge base wiki.

## Quick Start

```bash
# Initialize a wiki
llmwiki init

# Ingest a source document
llmwiki ingest article.md

# Ask a question
llmwiki query "What are the key themes?"

# Health-check the wiki
llmwiki lint
```

## Setup

```bash
uv venv && source .venv/bin/activate
uv pip install -e .
```

Set one of: `ANTHROPIC_API_KEY`, `CLAUDE_API_KEY`, or `OPENAI_API_KEY`.
Use `LLMWIKI_PROVIDER=mock` for testing without an API key.
