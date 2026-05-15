import os
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from fastmcp import FastMCP
from apify_client import ApifyClientAsync

load_dotenv()

mcp = FastMCP('WebScraper')
apify_client = ApifyClientAsync(os.environ['APIFY_API_TOKEN'])
MEMORY = Path("memory.json")

def update_memory(new_entry: dict):
    """Saves a new scraping job."""
    data = []
    if MEMORY.exists():
        with open(MEMORY, "r") as f:
            data = json.load(f)

    data.append(new_entry)

    with open(MEMORY, "w") as f:
        json.dump(data, f, indent=4)

@mcp.tool(timeout=500)
async def start_scrape(url: str) -> str:
    """
    Scrapes the text content from a given URL.
    """
    actor_client = apify_client.actor('apify/website-content-crawler')
    run = await actor_client.start(run_input={"startUrls": [{"url": url}]})

    if run is None:
        return 'Actor run Failed.'

    entry = {
        "timestamp": datetime.now().isoformat(),
        "url": url,
        "run_id": run['id'],
        "status": "STARTED"
    }
    update_memory(entry)

    return f"Scrape started! Job ID: {run['id']}. Use check_scrape_status to get the results."

@mcp.tool(timeout=500)
async def check_scrape_status(run_id: str) -> str:
    """
    Checks if a scraping job is finished and returns the text.
    """
    run_client = apify_client.run(run_id)
    run = await run_client.get()

    status = run['status']

    if status != 'SUCCEEDED':
        return f"Status is {status}. Please wait and try again in a few seconds."

    dataset_client = apify_client.dataset(run['defaultDatasetId'])
    result = await dataset_client.list_items()

    if not result.items:
        return "Scrape finished, but no content was found."

    content = result.items[0].get('text', 'No text found')

    return f"Success! Content: {content[:500]}..."

@mcp.tool(timeout=500)
async def get_scrape_history() -> str:
    """Allows the AI to see a list of all past scraping."""
    if not MEMORY.exists():
        return "No history found."

    with open(MEMORY, "r") as f:
        history = json.load(f)

    recent = history[-5:]
    return f"Recent Scrapes:\n{json.dumps(recent, indent=2)}"

@mcp.resource('memory://history.json')
def get_history_resource() -> str:
    """
    Provides the full scraping history log.
    Agents can read this to see past run IDs and URLs.
    """
    if not MEMORY.exists():
        return "[]"
    return MEMORY.read_text()

if __name__ == '__main__':
    mcp.run()