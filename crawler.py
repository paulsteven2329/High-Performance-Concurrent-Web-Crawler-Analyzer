import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urldefrag
import time

visited = set()
queue = asyncio.Queue()

MAX_WORKERS = 10
MAX_URLS = 50

async def fetch(session, url):
    try:
        start = time.time()
        async with session.get(url, timeout=10) as response:
            html = await response.text()
            duration = round(time.time() - start, 2)
            return html, response.status, duration
    except Exception:
        return None, None, None

def extract_links(base_url, html):
    soup = BeautifulSoup(html, "html.parser")
    links = set()

    for tag in soup.find_all("a", href=True):
        link = urljoin(base_url, tag["href"])
        link, _ = urldefrag(link)
        if link.startswith("http"):
            links.add(link)

    return links

async def worker(session):
    while len(visited) < MAX_URLS:
        url = await queue.get()

        if url in visited:
            queue.task_done()
            continue

        visited.add(url)

        html, status, duration = await fetch(session, url)

        if html:
            print(f"[{status}] {url} ({duration}s)")

            links = extract_links(url, html)

            for link in links:
                if link not in visited:
                    await queue.put(link)

        queue.task_done()

async def main(start_url):
    async with aiohttp.ClientSession() as session:
        await queue.put(start_url)

        workers = [
            asyncio.create_task(worker(session))
            for _ in range(MAX_WORKERS)
        ]

        await queue.join()

        for w in workers:
            w.cancel()

if __name__ == "__main__":
    asyncio.run(main("https://example.com"))