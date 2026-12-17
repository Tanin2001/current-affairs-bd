#!/usr/bin/env python3
"""Discover exam-relevant, source-linked Current Affairs candidates.

This is a discovery queue, not an auto-publisher: headlines and RSS summaries are
never promoted to the curated reading section or Quiz Center without editorial
verification and a checked Bangla explanation/MCQ.
"""
from __future__ import annotations

import datetime as dt
import email.utils
import hashlib
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "data" / "current_affairs.json"
CANDIDATES = ROOT / "data" / "current_affairs_candidates.json"
HEADERS = {"User-Agent": "CurrentAffairsBD/1.0 (+https://tanin2001.github.io/current-affairs-bd/)"}
NOW = dt.datetime.now(dt.timezone.utc)
FEEDS = [
    ("The Daily Star", "https://www.thedailystar.net/frontpage/rss.xml", "en"),
    ("bdnews24", "https://prod-qt-images.s3.amazonaws.com/production/bdnews24-english/feed.xml", "en"),
    ("The Business Standard", "https://www.tbsnews.net/top-news/rss.xml", "en"),
    ("Prothom Alo", "https://www.prothomalo.com/feed/", "bn"),
    ("Jago News 24", "https://www.jagonews24.com/rss/rss.xml", "bn"),
    ("Dhaka Tribune", "https://www.dhakatribune.com/feed/", "en"),
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "en"),
    ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml", "en"),
]
BD_SIGNALS = [
    "bangladesh", "dhaka", "bangladesh bank", "parliament", "national parliament",
    "election commission", "election", "cabinet", "ministry", "minister",
    "government", "supreme court", "high court", "appellate division",
    "budget", "gdp", "inflation", "foreign exchange reserve", "remittance",
    "export", "import", "trade deal", "bilateral", "treaty", "agreement",
    "memorandum of understanding", "metro rail", "padma bridge", "rooppur",
    "matarbari", "deep sea port", "biman bangladesh", "ugc", "bpsc", "bcs",
    "ntrca", "primary education", "education policy", "national university",
    "national census", "population census", "bangladesh bureau of statistics",
    "nobel", "national award", "national sports", "cricket", "football",
    "জ্বালানি", "বাংলাদেশ", "ঢাকা", "জাতীয় সংসদ", "নির্বাচন কমিশন", "নির্বাচন",
    "মন্ত্রিসভা", "মন্ত্রণালয়", "সরকার", "সুপ্রিম কোর্ট", "হাইকোর্ট",
    "বাজেট", "জিডিপি", "মূল্যস্ফীতি", "রিজার্ভ", "রেমিট্যান্স", "রপ্তানি",
    "আমদানি", "চুক্তি", "সমঝোতা স্মারক", "পদ্মা সেতু", "মেট্রোরেল",
    "রূপপুর", "বিমান বাংলাদেশ", "ইউজিসি", "পিএসসি", "বিসিএস", "এনটিআরসিএ",
    "প্রাথমিক শিক্ষা", "জাতীয় বিশ্ববিদ্যালয়", "জনশুমারি", "জনসংখ্যা",
]
INTL_SIGNALS = [
    "united nations", "un secretary", "world bank", "international monetary fund",
    "imf", "world trade organization", "wto", "who", "unesco", "unicef",
    "g20", "g7", "brics", "asean", "saarc", "opec", "european union",
    "nato", "cop30", "cop31", "climate summit", "paris agreement",
    "nobel prize", "olympic", "fifa", "world cup", "icc", "international court",
    "international treaty", "global agreement", "space mission", "nasa", "isro",
    "president of", "prime minister of", "election in", "central bank",
    "global gdp", "global inflation", "world population",
    "জাতিসংঘ", "বিশ্বব্যাংক", "আন্তর্জাতিক মুদ্রা তহবিল", "আইএমএফ",
    "বিশ্ব বাণিজ্য সংস্থা", "ডব্লিউএইচও", "ইউনেস্কো", "ইউনিসেফ",
    "জি২০", "জি৭", "ব্রিকস", "আসিয়ান", "সার্ক", "ওপেক", "ইউরোপীয় ইউনিয়ন",
    "ন্যাটো", "জলবায়ু সম্মেলন", "নোবেল পুরস্কার", "অলিম্পিক",
    "ফিফা", "বিশ্বকাপ", "নাসা", "ইসরো", "আন্তর্জাতিক আদালত",
]
LOW_VALUE = [
    "road accident", "motorcycle crash", "fire breaks out", "shop gutted",
    "murder", "robbery", "rape", "stolen", "arrested in", "clash leaves",
    "body recovered", "accident kills", "injured in", "missing child",
    "সড়ক দুর্ঘটনা", "অগ্নিকাণ্ড", "দোকান পুড়ে", "খুন", "ছিনতাই", "ধর্ষণ",
    "গ্রেপ্তার", "সংঘর্ষে নিহত", "লাশ উদ্ধার", "নিখোঁজ",
]

def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()

def node_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return re.sub(r"\\s+", " ", " ".join(node.itertext())).strip()

def published_at(value: str) -> str:
    if not value:
        return ""
    try:
        parsed = email.utils.parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    except Exception:
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        except Exception:
            return ""

def parse_feed(xml: bytes, source: str, lang: str) -> list[dict]:
    root = ET.fromstring(xml)
    found = []
    for item in root.iter():
        if local_name(item.tag) not in ("item", "entry"):
            continue
        fields = {local_name(child.tag): child for child in list(item)}
        title = node_text(fields.get("title"))
        description = node_text(fields.get("description") or fields.get("summary") or fields.get("encoded"))
        link_node = fields.get("link")
        url = ""
        if link_node is not None:
            url = (link_node.attrib.get("href") or node_text(link_node)).strip()
        if not url:
            guid = node_text(fields.get("guid") or fields.get("id"))
            if guid.startswith(("https://", "http://")):
                url = guid
        if not title or not url.startswith(("https://", "http://")):
            continue
        date_value = node_text(fields.get("pubdate") or fields.get("published") or fields.get("updated"))
        found.append({
            "title": title[:400], "description": description[:1200],
            "url": url, "source": source, "language": lang,
            "publishedAt": published_at(date_value),
        })
    return found

def relevance(item: dict) -> tuple[str, list[str]] | None:
    text = (item["title"] + " " + item["description"]).lower()
    bd = [k for k in BD_SIGNALS if k.lower() in text]
    intl = [k for k in INTL_SIGNALS if k.lower() in text]
    if not bd and not intl:
        return None
    # Bangladesh-focused reporting takes the Bangladesh category; otherwise international.
    category = "বাংলাদেশ বিষয়াবলি" if bd else "আন্তর্জাতিক বিষয়াবলি"
    signals = (bd + intl)[:5]
    if any(k in text for k in LOW_VALUE) and len(signals) < 2:
        return None
    return category, signals

def main() -> None:
    curated = json.loads(CURATED.read_text(encoding="utf-8"))
    curated_urls = {x.get("source_url") for x in curated if x.get("source_url")}
    existing = {"candidates": []}
    if CANDIDATES.exists():
        try:
            existing = json.loads(CANDIDATES.read_text(encoding="utf-8"))
        except Exception:
            existing = {"candidates": []}
    by_url = {
        x.get("source_url"): x for x in existing.get("candidates", [])
        if x.get("source_url") and x.get("source_url") not in curated_urls
    }
    feed_health = []
    for source, url, lang in FEEDS:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=18) as response:
                batch = parse_feed(response.read(2_500_000), source, lang)
            accepted = 0
            for item in batch:
                if item["url"] in curated_urls:
                    continue
                match = relevance(item)
                if not match:
                    continue
                category, signals = match
                ident = "candidate-" + hashlib.sha256(item["url"].encode()).hexdigest()[:18]
                by_url[item["url"]] = {
                    "id": ident,
                    "category_bn": category,
                    "title": item["title"],
                    "description": item["description"],
                    "language": lang,
                    "source_name": source,
                    "source_url": item["url"],
                    "publishedAt": item["publishedAt"],
                    "discoveredAt": NOW.isoformat(timespec="seconds").replace("+00:00", "Z"),
                    "relevanceSignals": signals,
                    "reviewStatus": "pending",
                    "editorialNote": "শুধু প্রাথমিক candidate; বিস্তারিত, ঘটনার তারিখ ও MCQ যাচাই ছাড়া Current Affairs বিভাগে প্রকাশ করা যাবে না।",
                }
                accepted += 1
            feed_health.append({"source": source, "status": "ok", "items": len(batch), "candidates": accepted})
        except Exception as exc:
            feed_health.append({"source": source, "status": "error", "items": 0, "candidates": 0, "message": str(exc)[:180]})
        time.sleep(0.15)

    cutoff = NOW - dt.timedelta(days=120)
    candidates = list(by_url.values())
    candidates = [
        x for x in candidates
        if not x.get("publishedAt") or
        dt.datetime.fromisoformat(x["publishedAt"].replace("Z", "+00:00")) >= cutoff
    ]
    candidates.sort(key=lambda x: x.get("publishedAt") or x.get("discoveredAt", ""), reverse=True)
    candidates = candidates[:500]
    result = {
        "schemaVersion": 1,
        "updatedAt": NOW.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "note": "Unreviewed source-linked discovery queue. These items are not published as curated affairs until verified and rewritten with an exam-focused explanation and linked MCQ.",
        "curatedCount": len(curated),
        "candidateCount": len(candidates),
        "feedHealth": feed_health,
        "candidates": candidates,
    }
    CANDIDATES.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    good = sum(1 for x in feed_health if x["status"] == "ok")
    print(f"Current Affairs discovery: {len(curated)} curated records checked; {len(candidates)} pending candidates; {good}/{len(FEEDS)} feeds reachable.")

if __name__ == "__main__":
    main()
