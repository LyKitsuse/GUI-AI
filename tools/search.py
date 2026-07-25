from ddgs import DDGS

def search_web(query: str, max_results=5):
    query = (query or "").strip()
    if not query:
        return "No search query provided."

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        print("Web search failed:", e)
        return "Search is currently unavailable."

    if not results:
        return "No results found."

    formatted = []
    for r in results:
        formatted.append(
            f"Title: {r.get('title', '')}\nURL: {r.get('href', '')}\nSnippet: {r.get('body', '')}"
        )

    return "\n\n".join(formatted)