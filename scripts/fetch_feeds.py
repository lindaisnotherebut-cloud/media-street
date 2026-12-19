import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import feedparser
import requests
from bs4 import BeautifulSoup

# ==========================================
# 四层媒介栈订阅源配置（以后增删 RSS 只改这里）
# ==========================================
FEEDS = [
    # L1: 日常底座 (Broadsheets)
    {
        "id": "nyt",
        "layer": "L1",
        "name": "The New York Times",
        "type": "article",
        "url": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
    },
    {
        "id": "ft",
        "layer": "L1",
        "name": "Financial Times",
        "type": "article",
        "url": "https://www.ft.com/rss/home",
    },
    # L2: 深度周刊/月刊 (Magazines)
    {
        "id": "newyorker",
        "layer": "L2",
        "name": "The New Yorker",
        "type": "article",
        "url": "https://www.newyorker.com/feed/everything",
    },
    {
        "id": "atlantic",
        "layer": "L2",
        "name": "The Atlantic",
        "type": "article",
        "url": "https://www.theatlantic.com/feed/all/",
    },
    # L3: 书评与思想刊物 (Reviews & Essays)
    {
        "id": "lrb",
        "layer": "L3",
        "name": "London Review of Books",
        "type": "article",
        "url": "https://www.lrb.co.uk/feeds/rss",
    },
    {
        "id": "larb",
        "layer": "L3",
        "name": "Los Angeles Review of Books",
        "type": "article",
        "url": "https://lareviewofbooks.org/feed/",
    },
    {
        "id": "publicbooks",
        "layer": "L3",
        "name": "Public Books",
        "type": "article",
        "url": "https://www.publicbooks.org/feed/",
    },
    {
        "id": "aeon",
        "layer": "L3",
        "name": "Aeon",
        "type": "article",
        "url": "https://aeon.co/feed.rss",
    },
    # L4: 高信噪比播客 (Audio)
    {
        "id": "ezraklein",
        "layer": "L4",
        "name": "The Ezra Klein Show",
        "type": "podcast",
        "url": "https://feeds.simplecast.com/82FI35Px",
    },
    {
        "id": "planetmoney",
        "layer": "L4",
        "name": "Planet Money",
        "type": "podcast",
        "url": "https://feeds.npr.org/510289/podcast.xml",
    },
]

OUTPUT_PATH = Path("data/feeds.json")
MAX_ITEMS_PER_FEED = 8
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}


def make_stable_id(source_id: str, link: str) -> str:
    digest = hashlib.md5(link.encode("utf-8")).hexdigest()[:10]
    return f"{source_id}_{digest}"


def load_previous_data() -> dict:
    if OUTPUT_PATH.exists():
        try:
            return json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def clean_html(raw_html: str, max_len: int = 280) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()
    return text[:max_len] + ("…" if len(text) > max_len else "")


def extract_image(entry) -> str:
    for key in ("media_content", "media_thumbnail"):
        media = entry.get(key)
        if media and isinstance(media, list):
            for m in media:
                url = m.get("url", "")
                if url.startswith("http"):
                    return url
    for enc in entry.get("enclosures", []):
        if enc.get("type", "").startswith("image/") and enc.get("href", "").startswith("http"):
            return enc["href"]
    html_blob = ""
    if entry.get("content"):
        html_blob = entry["content"][0].get("value", "")
    elif entry.get("summary"):
        html_blob = entry["summary"]
    if html_blob:
        soup = BeautifulSoup(html_blob, "html.parser")
        img = soup.find("img", src=True)
        if img and img["src"].startswith("http"):
            return img["src"]
    return ""


def extract_audio(entry) -> str:
    for enc in entry.get("enclosures", []):
        if enc.get("type", "").startswith("audio/") and enc.get("href", "").startswith("http"):
            return enc["href"]
    for link in entry.get("links", []):
        if link.get("type", "").startswith("audio/") and link.get("href", "").startswith("http"):
            return link["href"]
    return ""


def extract_full_body(entry) -> str:
    raw = ""
    if entry.get("content"):
        raw = entry["content"][0].get("value", "")
    elif entry.get("summary"):
        raw = entry["summary"]
    if not raw:
        return ""
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "iframe", "form"]):
        tag.decompose()
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    paragraphs = [p for p in paragraphs if len(p) > 20]
    if paragraphs:
        return "\n\n".join(paragraphs[:18])
    return clean_html(raw, max_len=1600)


def fetch_single_feed(cfg: dict) -> list:
    resp = requests.get(cfg["url"], headers=HEADERS, timeout=20)
    resp.raise_for_status()
    parsed = feedparser.parse(resp.content)

    items = []
    for entry in parsed.entries[:MAX_ITEMS_PER_FEED]:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        if not title or not link:
            continue

        published = entry.get("published") or entry.get("updated") or ""
        author = entry.get("author", "") or cfg["name"]

        items.append(
            {
                "id": make_stable_id(cfg["id"], link),
                "source_id": cfg["id"],
                "source_name": cfg["name"],
                "layer": cfg["layer"],
                "type": cfg["type"],
                "title": title,
                "link": link,
                "author": author,
                "published": published,
                "excerpt": clean_html(entry.get("summary", "")),
                "body": extract_full_body(entry),
                "image": extract_image(entry),
                "audio": extract_audio(entry) if cfg["type"] == "podcast" else "",
            }
        )
    return items


def main():
    prev_sources = load_previous_data().get("sources", {})
    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "sources": {},
    }

    for cfg in FEEDS:
        sid = cfg["id"]
        try:
            items = fetch_single_feed(cfg)
            if items:
                result["sources"][sid] = items
                print(f"[OK] {cfg['name']}: {len(items)} items")
            else:
                raise ValueError("Empty feed result")
        except Exception as exc:
            print(f"[WARN] {cfg['name']} failed ({exc}), keeping previous cache")
            result["sources"][sid] = prev_sources.get(sid, [])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved static feed bundle to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
