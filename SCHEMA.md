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
