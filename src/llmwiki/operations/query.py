"""Query operation — search the wiki and synthesize answers."""

from __future__ import annotations

from llmwiki.wiki.manager import WikiManager
from llmwiki.llm.provider import get_llm_provider


def query_wiki(
    manager: WikiManager,
    question: str,
    *,
    save: bool = False,
    title: str | None = None,
) -> None:
    """Query the wiki and synthesize an answer.

    Workflow:
    1. Search the index for relevant pages
    2. Read relevant wiki pages
    3. Synthesize an answer with citations
    4. Optionally save as a new wiki page
    """
    # Step 1: Find relevant pages via index search
    results = manager.index.search(question)
    relevant_titles = [r.get("title", "") for r in results[:10]]

    # Step 2: Read relevant page contents
    context_parts = []
    for page_title in relevant_titles:
        page_path = manager.page_path(page_title)
        if page_path.exists():
            content = manager.read_page(page_path)
            context_parts.append(f"## {page_title}\n\n{content}")

    # Step 3: Also scan all pages for keyword matches
    for page_path in manager.list_pages():
        page_title = page_path.stem.replace("-", " ").title()
        if page_title not in relevant_titles:
            content = manager.read_page(page_path)
            # Simple keyword matching
            question_words = set(question.lower().split())
            content_lower = content.lower()
            if any(w in content_lower for w in question_words if len(w) > 3):
                context_parts.append(f"## {page_title}\n\n{content[:2000]}")

    context = "\n\n".join(context_parts)

    # Step 4: Use LLM to synthesize an answer
    llm = get_llm_provider()
    answer = llm.answer_question(question, context)

    # Display the answer
    print("\n" + "=" * 60)
    print("ANSWER")
    print("=" * 60)
    print(answer)
    print("=" * 60 + "\n")

    # Step 5: Optionally save as a wiki page
    if save:
        if not title:
            title = llm.generate_title(question)
        page_path = manager.page_path(title)
        page_content = f"# {title}\n\n{answer}\n"
        manager.write_page(page_path, page_content)

        manager.index.add_entry(
            category="queries",
            title=title,
            summary=question[:100],
        )

        manager.log.append(
            log_type="query",
            title=title,
            details=f"Q: {question}\nSaved as wiki page.",
        )
        print(f"Answer saved to: {page_path}")
    else:
        manager.log.append(
            log_type="query",
            title=question[:80],
            details=question,
        )
