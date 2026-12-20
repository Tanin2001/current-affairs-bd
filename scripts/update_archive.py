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

# Exam-focused filter: retain only topics with clear BCS/GK relevance.
EXAM_TERMS = [
    "election", "parliament", "constitution", "prime minister", "president",
    "foreign minister", "diplomatic", "bilateral", "treaty", "agreement",
    "embassy", "recognition", "summit", "united nations", "security council",
    "unesco", "who ", "imf", "world bank", "wto", "brics", "g20", "g7",
    "nato", "asean", "saarc", "bimstec", "oic", "eu ", "african union",
    "membership", "member state", "headquarters", "ceasefire", "peace deal",
    "sanction", "nuclear", "missile", "border agreement", "peacekeeping",
    "climate change", "cop30", "cop31", "paris agreement", "global warming",
    "gdp", "inflation", "budget", "foreign reserve", "remittance", "export",
    "economic growth", "per capita", "population census", "poverty rate",
    "currency", "central bank", "interest rate", "trade deal", "fta",
    "metro rail", "padma bridge", "rooppur", "deep sea port", "blue economy",
    "national award", "nobel", "unesco world heritage", "independence",
    "national day", "first woman", "first ever", "appointed as chief",
    "chief justice", "chief election commissioner", "army chief", "navy chief",
    "air chief", "igp", "capital of", "capital city", "currency of",
    "official language", "parliament", "head of state", "head of government",
    "independence day", "national day", "anniversary", "established in",
    "founded in", "বাংলাদেশ ব্যাংক", "নির্বাচন", "জাতীয় সংসদ",
    "সংবিধান", "প্রধানমন্ত্রী", "রাষ্ট্রপতি", "পররাষ্ট্র", "কূটনৈতিক",
    "চুক্তি", "সমঝোতা", "দ্বিপাক্ষিক", "সফর", "শীর্ষ সম্মেলন",
    "জাতিসংঘ", "নিরাপত্তা পরিষদ", "সদস্যপদ", "সদস্য রাষ্ট্র",
    "সার্ক", "বিমসটেক", "ওআইসি", "ব্রিকস", "জি২০", "ন্যাটো",
    "বিশ্বব্যাংক", "আইএমএফ", "বিশ্ব বাণিজ্য সংস্থা", "ইউনেস্কো",
    "জিডিপি", "মূল্যস্ফীতি", "বাজেট", "রিজার্ভ", "রেমিট্যান্স",
    "রপ্তানি", "জনশুমারি", "জনসংখ্যা", "মুদ্রা", "অর্থনৈতিক প্রবৃদ্ধি",
    "পারমাণবিক", "যুদ্ধবিরতি", "শান্তিচুক্তি", "জলবায়ু", "কপ২৯",
    "কপ৩০", "কপ৩১", "নোবেল", "জাতীয় পুরস্কার", "প্রথম নারী",
    "সেনাপ্রধান", "নৌবাহিনী প্রধান", "বিমানবাহিনী প্রধান",
    "রাজধানী", "মুদ্রা", "রাষ্ট্রীয় ভাষা", "সরকারি ভাষা", "সংসদ",
    "সদর দপ্তর", "স্বাধীনতা দিবস", "জাতীয় দিবস", "প্রতিষ্ঠা", "প্রতিষ্ঠিত",
    "বার্ষিকী", "সীমানা", "সীমান্ত চুক্তি", "বিশ্ব ঐতিহ্য", "জনশুমারি",
    "জাতীয় অর্জন", "জাতীয় স্মৃতিসৌধ", "মুক্তিযুদ্ধ", "অর্থনৈতিক সমীক্ষা",
    "মাথাপিছু আয়", "বৈদেশিক মুদ্রা", "বঙ্গবন্ধু টানেল",
]
EXAM_EXCLUDE = [
    "fire", "clash", "snatched", "shot dead", "murder", "robbery",
    "raid", "expired milk", "accident", "traffic", "cricket match",
    "celebrity", "entertainment", "weather today",
    "দুর্ঘটনা", "আগুন", "হত্যা", "ছিনতাই", "সংঘর্ষ", "অভিযান",
    "armed attack", "killed in", "shot dead", "at least", "stocks rise",
    "goes from", "ruthless autocrat", "call out putin",
    "bondi", "surf lifesavers", "shooting", "hostage", "জিম্মি",
    "christmas", "new year celebrations", "security during christmas",
    "football fraternity", "football fixing probe", "fixing probe", "big fishes",
    "top enforcer", "underworld enforcer", "gangster", "shooter raihan",
    "seven biranganas", "biranganas still await recognition", "still await recognition",
    "প্রভোস্ট", "অব্যাহতি", "বিজ্ঞপ্তি", "welcomes election of first",
    "গ্রেপ্তার", "আটক", "মারা গেছেন", "দাফন", "বিনোদন", "অভিনেতা",
    # Routine personalities, ceremonial observances and quote-only political items
    # are not retained as exam-current-affairs leads without a substantive policy event.
    "দেখতে হাসপাতালে", "অসুস্থ হয়ে", "অসুস্থ হয়ে", "দিবস পালন",
    "দিবস উদযাপন", "স্লোগানে", "ব্যক্তির চেয়ে", "দলের চেয়ে",
    "visited the hospital", "hospitalised", "hospitalized", "observed the day",
    "celebrated the day", "day celebration", "slogan",
    # Routine crime/violence incidents and personality-led quotations.
    "crude bomb", "bomb explod", "bomb blast", "cocktail blast", "ককটেল বিস্ফোরণ",
    "বোমা বিস্ফোরণ", "বোমা হামলা", "সন্ত্রাসী হামলা", "shot dead", "gunfire",
    "criminals cannot hide", "must remain united", "strict action against road blockades",
    "justice will not depend on political identity", "ধরুন, কঠোর সাজা দিন",
    # Daily retail price movements and lifestyle/feature stories are not exam affairs.
    "gold becomes cheaper", "gold price", "gold rate", "per bhori",
    "inside .* factory", "factory where work, art and nature meet",
]
def exam_relevance(title: str, description: str = "") -> bool:
    t = (title + " " + description).casefold()
    if any(word in t for word in EXAM_EXCLUDE):
        return False
    return any(word in t for word in EXAM_TERMS)


def archive_category_id(text: str, lang: str, source: str = "") -> str:
    """Classify archive section from story subject, not just publisher language."""
    t = text.casefold()
    local = [
        "bangladesh", "dhaka", "chattogram", "chittagong", "sylhet", "khulna",
        "rajshahi", "rangpur", "cox's bazar", "padma bridge", "বাংলাদেশ", "ঢাকা",
        "চট্টগ্রাম", "সিলেট", "খুলনা", "রাজশাহী", "রংপুর", "পদ্মা সেতু",
        "bangladesh bank", "বাংলাদেশ ব্যাংক", "জাতীয় সংসদ", "জাতীয় সংসদ",
    ]
    international = [
        "iran", "ইরান", "india", "ভারত", "pakistan", "পাকিস্তান", "china", "চীন",
        "russia", "রাশিয়া", "ukraine", "ইউক্রেন", "israel", "ইসরায়েল",
        "palestine", "ফিলিস্তিন", "myanmar", "মিয়ানমার", "united states",
        "যুক্তরাষ্ট্র", "জাতিসংঘ", "united nations", "g20", "জি২০", "imf",
        "world bank", "বিশ্বব্যাংক", "nato", "asean", "european union",
    ]
    if any(x in t for x in local):
        return "bangladesh"
    if any(x in t for x in international):
        return "world"
    if lang == "bn" or source in {"The Daily Star", "bdnews24", "The Business Standard", "Dhaka Tribune"}:
        return "bangladesh"
    return "world"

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
                title = (item.get("title") or "").strip()
                if not title or not exam_relevance(title):
                    continue
                known.add(url)
                # Keep the publisher's actual headline. No fabricated translation or claim.
                text = title.replace("\n", " ").strip()
                if len(text) > 420:
                    text = text[:417].rsplit(" ", 1)[0] + "..."
                event_date = published.date().isoformat()
                combined = (title + " " + (item.get("description") or "")).casefold()
                cat_id = archive_category_id(combined, lang, source)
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

    # Remove previously collected publisher headlines that do not meet the exam-relevance rule.
    # Retain manually curated archive records.
    for cat in categories.values():
        kept = []
        for event in cat.get("events", []):
            if event.get("recordType") != "publisher-headline":
                kept.append(event)
                continue
            headline = event.get("text", "")
            if not exam_relevance(headline):
                continue
            destination = archive_category_id(
                headline, event.get("language", ""), event.get("source", "")
            )
            if destination != cat.get("id"):
                categories[destination].setdefault("events", []).append(event)
            else:
                kept.append(event)
        cat["events"] = kept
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
        "mode": "exam-focused-current-affairs",
        "targetIntervalHours": 6,
        "note": "Only headlines matching BCS/general-knowledge exam-relevant themes are retained. Routine local incidents and crime reports are excluded. Publisher headlines remain unverified leads; numeric facts and officeholder changes require primary-source verification."
    }
    ARCHIVE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"newHeadlines": len(added), "feeds": feed_status}, ensure_ascii=False, indent=2))
    # Fail only if every feed failed; partial source outages must not block healthy feeds.
    return 1 if not any(x["status"] == "ok" for x in feed_status) else 0

if __name__ == "__main__":
    raise SystemExit(main())
