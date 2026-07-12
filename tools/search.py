from ddgs import DDGS

def search_web(query: str, max_results=5):
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results))

    if not results:
        return "No results found."

    formatted = []

    for r in results:
        formatted.append(
            f"""
Title: {r['title']}
URL: {r['href']}
Snippet: {r['body']}
"""
        )

    return "\n".join(formatted)