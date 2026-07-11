from ddgs import DDGS

def search_web(query: str, max_results: int = 5):
    """
    Searches DuckDuckGo and returns formatted search results.
    """

    results_text = []

    with DDGS() as ddgs:
        results = ddgs.text(query, max_results=max_results)

        for result in results:
            title = result.get("title", "")
            body = result.get("body", "")
            href = result.get("href", "")

            results_text.append(
                f"Title: {title}\n"
                f"Snippet: {body}\n"
                f"URL: {href}"
            )

    return "\n\n".join(results_text)