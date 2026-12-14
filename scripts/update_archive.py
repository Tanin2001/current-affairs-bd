#!/usr/bin/env python3
"""Refresh the Current Affairs archive from public RSS sources.

This is a source-linked news monitor, not an AI fact checker. It appends recent
publisher headlines, deduplicates by canonical article URL, and never overwrites
historical facts or invents numeric/statistical changes.
"""
from __future__ import annotations
import datetime as dt
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "archive.json"
sys.path.insert(0, str(ROOT / "scripts"))
import live_collector as collector  # reuse the repository's bounded-retry RSS reader

UTC = dt.timezone.utc
NOW = dt.datetime.now(UTC)
CUTOFF = NOW - dt.timedelta(days=3)

def canonical(url: str) -> str:
    p = urlsplit(url.strip())
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.query, ""))

def category_for(text: str, lang: str) -> str:
    t = text.casefold()
    groups = [
        ("নির্বাচন ও রাজনীতি", ["election", "parliament", "prime minister", "president", "government", "minister", "রাজনীতি", "নির্বাচন", "সংসদ", "প্রধানমন্ত্রী", "সরকার"]),
        ("কূটনীতি ও আন্তর্জাতিক সম্পর্ক", ["diplomatic", "embassy", "foreign affairs", "bilateral", "summit", "জাতিসংঘ", "কূটনীতি", "দূতাবাস", "পররাষ্ট্র"]),
        ("অর্থনীতি ও পরিসংখ্যান", ["economy", "inflation", "gdp", "population", "budget", "central bank", "অর্থনীতি", "মুদ্রাস্ফীতি", "জনসংখ্যা", "বাজেট", "রিজার্ভ"]),
        ("প্রতিরক্ষা ও নিরাপত্তা", ["military", "defence", "defense", "army chief", "navy", "air force", "নিরাপত্তা", "প্রতিরক্ষা", "সেনাপ্রধান"]),
        ("আইন ও বিচার", ["court", "supreme court", "tribunal", "law", "আদালত", "আইন", "রায়", "ট্রাইব্যুনাল"]),
        ("শিক্ষা ও বিজ্ঞান", ["education", "university", "science", "technology", "ai ", "শিক্ষা", "বিশ্ববিদ্যালয়", "বিজ্ঞান", "প্রযুক্তি"]),
        ("জলবায়ু ও পরিবেশ", ["climate", "environment", "weather", "flood", "cyclone", "জলবায়ু", "পরিবেশ", "বন্যা", "ঘূর্ণিঝড়"]),
        ("খেলাধুলা", ["sport", "football", "cricket", "olympic", "খেলা", "ফুটবল", "ক্রিকেট"]),
    ]
    for name, words in groups:
        if any(w in t for w in words):
            return name
    return "বাংলাদেশ" if lang == "bn" else "আন্তর্জাতিক"

def main() -> int:
    if not ARCHIVE.exists():
        raise SystemExit("data/archive.json is missing")
    data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    categories = {c["id"]: c for c in data.get("categories", [])}
    if not {"bangladesh", "world"}.issubset(categories):
        raise SystemExit("Archive must contain bangladesh and world categories")

    known = set()
    for cat in categories.values():
        for event in cat.get("events", []):
            if event.get("url"):
                known.add(canonical(event["url"]))

    added = []
    feed_status = []
    for source, feed_url, lang in collector.FEEDS:
        try:
            raw = collector.fetch(feed_url, timeout=20, retries=2)
            entries = collector.parse_feed(raw, source, lang)
            accepted = 0
            entries = sorted(entries, key=lambda x: x.get("publishedAt", ""), reverse=True)[:15]
            for item in entries:
                if not item.get("publishedAt") or not item.get("url"):
                    continue
                try:
                    published = dt.datetime.fromisoformat(item["publishedAt"].replace("Z", "+00:00")).astimezone(UTC)
                except Exception:
                    continue
                if published < CUTOFF or published > NOW + dt.timedelta(hours=2):
                    continue
                url = canonical(item["url"])
                if url in known:
                    continue
                known.add(url)
                title = (item.get("title") or "").strip()
                if not title:
                    continue
                # Keep the publisher's actual headline. No fabricated translation or claim.
                text = title.replace("\n", " ").strip()
                if len(text) > 420:
                    text = text[:417].rsplit(" ", 1)[0] + "..."
                event_date = published.date().isoformat()
                local_markers = ["bangladesh", "dhaka", "chattogram", "chittagong", "sylhet", "khulna", "rajshahi", "rangpur", "cox's bazar", "বাংলাদেশ", "ঢাকা", "চট্টগ্রাম", "সিলেট", "খুলনা", "রাজশাহী"]
                combined = (title + " " + (item.get("description") or "")).casefold()
                local_source = source in {"The Daily Star", "bdnews24", "The Business Standard", "Dhaka Tribune"}
                cat_id = "bangladesh" if lang == "bn" or (local_source and any(marker in combined for marker in local_markers)) else "world"
                event = {
                    "date": event_date,
                    "category": category_for(title, lang),
                    "text": text,
                    "source": source,
                    "url": item["url"],
                    "verified": False,
                    "recordType": "publisher-headline",
                    "language": lang
                }
                categories[cat_id].setdefault("events", []).append(event)
                added.append({"category": cat_id, "source": source, "date": event_date, "title": title})
                accepted += 1
            feed_status.append({"source": source, "status": "ok", "newItems": accepted})
        except Exception as exc:
            feed_status.append({"source": source, "status": "error", "message": str(exc)[:180]})

    for cat in categories.values():
        cat["events"].sort(key=lambda e: e.get("date", ""), reverse=True)

    data["updatedAt"] = NOW.isoformat(timespec="seconds").replace("+00:00", "Z")
    data["lastAutomaticCheck"] = {
        "checkedAt": data["updatedAt"],
        "feedsOk": sum(x["status"] == "ok" for x in feed_status),
        "feedsTotal": len(feed_status),
        "newHeadlines": len(added),
        "feeds": feed_status
    }
    data["updatePolicy"] = {
        "mode": "scheduled-source-monitor",
        "targetIntervalHours": 6,
        "note": "Public RSS headlines are appended with source links. Historical numeric facts and officeholder records are not silently overwritten; changes require a reliable primary source and editorial verification."
    }
    ARCHIVE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"newHeadlines": len(added), "feeds": feed_status}, ensure_ascii=False, indent=2))
    # Fail only if every feed failed; partial source outages must not block healthy feeds.
    return 1 if not any(x["status"] == "ok" for x in feed_status) else 0

if __name__ == "__main__":
    raise SystemExit(main())
