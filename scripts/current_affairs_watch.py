#!/usr/bin/env python3
"""Discover exam-relevant, source-linked current-affairs leads from public RSS feeds.

This deliberately creates a review/watch list, not fabricated curated entries.
It does not write data/current_affairs.json or generate explanations/MCQs.
"""
from __future__ import annotations
import datetime as dt
import email.utils
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "current_affairs_watch.json"
TZ = dt.timezone.utc
NOW = dt.datetime.now(TZ)
CUTOFF = NOW - dt.timedelta(days=14)
HEADERS = {"User-Agent": "CurrentAffairsBD/1.0 (+https://tanin2001.github.io/current-affairs-bd/)"}
FEEDS = [
    ("The Daily Star", "https://www.thedailystar.net/frontpage/rss.xml", "bd"),
    ("bdnews24", "https://prod-qt-images.s3.amazonaws.com/production/bdnews24-english/feed.xml", "bd"),
    ("The Business Standard", "https://www.tbsnews.net/top-news/rss.xml", "bd"),
    ("Prothom Alo", "https://www.prothomalo.com/feed/", "bd"),
    ("Jago News 24", "https://www.jagonews24.com/rss/rss.xml", "bd"),
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "intl"),
    ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml", "intl"),
]
# High-value themes commonly tested in Bangladesh recruitment examinations.
KEYWORDS = [
    "budget", "gdp", "inflation", "remittance", "foreign reserve", "foreign exchange",
    "export", "import", "trade deficit", "balance of payments", "bangladesh bank",
    "interest rate", "monetary policy", "national election", "parliament", "constitution",
    "chief election commissioner", "supreme court", "high court", "ordinance",
    "treaty", "agreement", "memorandum of understanding", "fta", "free trade",
    "united nations", "un secretary-general", "unesco", "who ", "world health organization",
    "world bank", "imf", "wto", "ilo", "unicef", "unfccc", "cop30", "cop31",
    "climate change", "biodiversity", "nobel", "pulitzer", "oscar", "world cup",
    "olympic", "asian games", "metro rail", "padma bridge", "deep sea port",
    "rooppur", "nuclear power", "blue economy", "lDC", "graduation",
    "জাতীয় বাজেট", "বাজেট", "জিডিপি", "মূল্যস্ফীতি", "রেমিট্যান্স", "রিজার্ভ",
    "রপ্তানি", "আমদানি", "বাণিজ্য ঘাটতি", "বাংলাদেশ ব্যাংক", "মুদ্রানীতি",
    "জাতীয় নির্বাচন", "সংসদ", "সংবিধান", "নির্বাচন কমিশন", "সুপ্রিম কোর্ট",
    "চুক্তি", "সমঝোতা স্মারক", "জাতিসংঘ", "ইউনেস্কো", "বিশ্ব স্বাস্থ্য সংস্থা",
    "বিশ্বব্যাংক", "আইএমএফ", "বিশ্ব বাণিজ্য সংস্থা", "জলবায়ু পরিবর্তন",
    "নোবেল", "অস্কার", "বিশ্বকাপ", "অলিম্পিক", "মেট্রোরেল", "পদ্মা সেতু",
    "রূপপুর", "পারমাণবিক বিদ্যুৎ", "এলডিসি উত্তরণ",
]
INTERNATIONAL_HINTS = (
    "united nations", "un secretary", "unesco", "world health", "world bank", "imf",
    "wto", "ilo", "unicef", "unfccc", "cop30", "cop31", "nobel", "olympic",
    "world cup", "asian games", "g20", "nato", "eu ", "european union",
    "আন্তর্জাতিক", "জাতিসংঘ", "ইউনেস্কো", "বিশ্ব স্বাস্থ্য সংস্থা", "বিশ্বব্যাংক",
    "আইএমএফ", "বিশ্ব বাণিজ্য সংস্থা", "জলবায়ু", "নোবেল", "অলিম্পিক", "বিশ্বকাপ",
)

def clean(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", value or "")).strip()

def parse_date(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=TZ) if parsed.tzinfo is None else parsed.astimezone(TZ)
    except Exception:
        try:
            parsed = email.utils.parsedate_to_datetime(value)
            return parsed.replace(tzinfo=TZ) if parsed.tzinfo is None else parsed.astimezone(TZ)
        except Exception:
            return None

def tag(root: ET.Element, name: str) -> str:
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1].lower() == name.lower() and el.text:
            return clean(el.text)
    return ""

def link_for(node: ET.Element) -> str:
    for el in node.iter():
        if el.tag.rsplit("}", 1)[-1].lower() == "link":
            href = el.attrib.get("href")
            if href:
                return href
            if el.text:
                return el.text.strip()
    return ""

def parse_feed(source: str, url: str, default_region: str) -> tuple[list[dict], dict]:
    started = time.monotonic()
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=18) as response:
        raw = response.read(3_000_000)
    root = ET.fromstring(raw)
    nodes = [el for el in root.iter() if el.tag.rsplit("}", 1)[-1].lower() in ("item", "entry")]
    found = []
    for node in nodes[:80]:
        title = tag(node, "title")
        href = link_for(node)
        if not title or not href:
            continue
        href = urljoin(url, href)
        pub = tag(node, "pubDate") or tag(node, "published") or tag(node, "updated") or tag(node, "date")
        published = parse_date(pub)
        if published and published < CUTOFF:
            continue
        description = tag(node, "description") or tag(node, "summary") or tag(node, "content")
        text = (title + " " + description).lower()
        hits = [word for word in KEYWORDS if word.lower() in text]
        score = min(10, len(hits) * 2 + (2 if any(x in text for x in ("bangladesh", "বাংলাদেশ")) else 0))
        if score < 2:
            continue
        region = "intl" if any(x in text for x in INTERNATIONAL_HINTS) else default_region
        found.append({
            "id": "watch-" + __import__("hashlib").sha1(href.encode()).hexdigest()[:16],
            "date": (published or NOW).date().isoformat(),
            "publishedAt": (published or NOW).isoformat(),
            "category": region,
            "title": title[:300],
            "summary": description[:700],
            "source": source,
            "url": href,
            "relevanceScore": score,
            "status": "source-lead",
        })
    return found, {"source": source, "status": "ok", "items": len(found), "seconds": round(time.monotonic()-started, 2)}

def main() -> None:
    old = {}
    if OUT.exists():
        try:
            previous = json.loads(OUT.read_text(encoding="utf-8"))
            old = {x.get("url"): x for x in previous.get("items", []) if x.get("url")}
        except Exception:
            old = {}
    feeds, errors = [], []
    items = dict(old)
    for source, url, region in FEEDS:
        try:
            batch, health = parse_feed(source, url, region)
            feeds.append(health)
            for item in batch:
                items[item["url"]] = item
        except Exception as exc:
            feeds.append({"source": source, "status": "error", "items": 0, "message": str(exc)[:180]})
            errors.append(source)
    recent = [x for x in items.values() if (parse_date(x.get("publishedAt", "")) or NOW) >= CUTOFF]
    recent.sort(key=lambda x: (x.get("publishedAt", ""), x.get("relevanceScore", 0)), reverse=True)
    status = "ok" if any(x["status"] == "ok" for x in feeds) else "error"
    payload = {
        "schemaVersion": 1,
        "checkedAt": NOW.isoformat(),
        "status": status,
        "note": "Source-linked RSS leads for editorial review only; not verified curated affairs and no MCQs are generated.",
        "feedSuccess": sum(x["status"] == "ok" for x in feeds),
        "feedTotal": len(FEEDS),
        "feeds": feeds,
        "items": recent[:100],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Current Affairs source watch: {len(recent[:100])} leads; {payload['feedSuccess']}/{len(FEEDS)} feeds healthy.")
    if status == "error":
        raise SystemExit("All current-affairs source feeds failed; previous leads were retained only if still in the 14-day window.")

if __name__ == "__main__":
    main()
