from duckduckgo_search import DDGS

def search_web(query, max_results=5):

    with DDGS() as ddgs:

        results = list(ddgs.text(
            query,
            max_results=max_results
        ))

    formatted = ""

    for i, result in enumerate(results, 1):

        formatted += f"""
Result {i}

Title:
{result['title']}

Snippet:
{result['body']}

Source:
{result['href']}

"""

    return formatted