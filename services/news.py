import aiohttp
import xml.etree.ElementTree as ET
from datetime import datetime

async def fetch_fear_and_greed() -> dict:
    """Запрашивает индекс страха и жадности"""
    url = "https://api.alternative.me/fng/"
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(url, timeout=5) as r:
                data = await r.json()
                if data.get("data"):
                    item = data["data"][0]
                    return {
                        "value": int(item["value"]),
                        "classification": item["value_classification"]
                    }
    except Exception:
        pass
    return {"value": 50, "classification": "Neutral"}

RSS_FEEDS = [
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("Cointelegraph", "https://cointelegraph.com/rss"),
]

async def fetch_news(limit: int = 5) -> list:
    items = []
    async with aiohttp.ClientSession() as s:
        for source, url in RSS_FEEDS:
            try:
                async with s.get(url, timeout=10) as r:
                    text = await r.text()
                root = ET.fromstring(text)
                for item in root.iter("item"):
                    title = item.findtext("title", "").strip()
                    link = item.findtext("link", "").strip()
                    pub = item.findtext("pubDate", "")
                    if title and link:
                        items.append({
                            "title": title,
                            "link": link,
                            "source": source,
                            "time": pub[:22] if pub else "",
                        })
            except Exception:
                continue

    return items[:limit]