"""Web search, exposed to the chat model as the `web_search` tool.

Logic is unchanged from the original -- just wrapped so a search engine
hiccup returns a message the model can react to instead of crashing the
whole reply.
"""
from ddgs import DDGS


def search_web(query: str, max_results: int = 5) -> str:
    if not query:
        return "No query provided."

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        return f"Search failed: {e}"

    if not results:
        return "No results found."

    formatted = [
        f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}"
        for r in results
    ]
    return "\n\n".join(formatted)
