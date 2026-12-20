#!/usr/bin/env python3
"""Build the high-priority, source-linked Current Affairs watch list.

This is a discovery feed, not an AI fact checker. It stores recent publisher
headlines that match the repository's exam-relevance rules. Curated facts and
Quiz Center MCQs remain in data/current_affairs.json and are never fabricated.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "current_affairs_watch.json"
TZ = ZoneInfo("Asia/Dhaka")
NOW = dt.datetime.now(dt.timezone.utc)
CUTOFF = NOW - dt.timedelta(days=3)
RETAIN_AFTER = NOW - dt.timedelta(days=7)
MAX_ITEMS = 60
TRANSLATE_LIMIT = 8

sys.path.insert(0, str(ROOT / "scripts"))
import live_collector as collector
import update_archive as archive_rules


def canonical(url: str) -> str:
    return collector.canonical_url(url)


def category_for(source: str, language: str, title: str, summary: str) -> str:
    text = (title + " " + summary).casefold()
    local_markers = (
        "bangladesh", "dhaka", "chattogram", "chittagong", "sylhet",
        "khulna", "rajshahi", "rangpur", "kurigram", "birangana", "বীরাঙ্গনা", "cox's bazar", "বাংলাদেশ",
        "ঢাকা", "চট্টগ্রাম", "সিলেট", "খুলনা", "রাজশাহী", "রংপুর",
        "padma bridge", "পদ্মা সেতু", "bangladesh bank", "বাংলাদেশ ব্যাংক",
        "bangladesh parliament", "জাতীয় সংসদ", "জাতীয় সংসদ",
        "dhaka stock exchange", "ঢাকা স্টক এক্সচেঞ্জ",
    )
    international_markers = (
        "iran", "ইরান", "united states", "যুক্তরাষ্ট্র", "মার্কিন",
        "trump", "donald trump", "white house", "washington", "us president", "u.s. president", "election fraud",
        "india", "ভারত", "pakistan", "পাকিস্তান", "china", "চীন",
        "russia", "রাশিয়া", "ukraine", "ইউক্রেন", "israel", "ইসরায়েল",
        "palestine", "ফিলিস্তিন", "myanmar", "মিয়ানমার", "nepal", "নেপাল",
        "afghanistan", "আফগানিস্তান", "saudi", "সৌদি", "europe", "ইউরোপ",
        "জাতিসংঘ", "united nations", "brics", "nato", "asean", "বিশ্ব", "আন্তর্জাতিক",
        "g20", "জি২০", "imf", "আইএমএফ", "world bank", "বিশ্বব্যাংক",
        "world trade organization", "wto", "european union", "cop30", "cop31",
    )
    local_publishers = {"The Daily Star", "bdnews24", "The Business Standard", "Dhaka Tribune"}
    if any(x in text for x in local_markers):
        return "bd"
    if any(x in text for x in international_markers):
        return "intl"
    if language == "bn" or source in local_publishers:
        return "bd"
    return "intl"


def read_previous() -> tuple[dict[str, dict], dict]:
    if not OUT.exists():
        return {}, {}
    try:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        items = data.get("items", [])
        return {x.get("id"): x for x in items if isinstance(x, dict) and x.get("id")}, data
    except Exception as exc:
        print(f"Previous watch file could not be read; rebuilding from sources: {exc}", file=sys.stderr)
        return {}, {}


def main() -> int:
    previous, previous_doc = read_previous()
    found: dict[str, dict] = {}
    feed_status = []
    new_ids = set()

    for source, feed_url, language in collector.FEEDS:
        try:
            payload = collector.fetch(feed_url, timeout=20, retries=2)
            entries = collector.parse_feed(payload, source, language)
            entries = sorted(entries, key=lambda x: x.get("publishedAt", ""), reverse=True)[:30]
            accepted = 0
            for entry in entries:
                published_at = entry.get("publishedAt") or ""
                if not published_at or not entry.get("url"):
                    continue
                try:
                    published = dt.datetime.fromisoformat(published_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
                except Exception:
                    continue
                if published < CUTOFF or published > NOW + dt.timedelta(hours=2):
                    continue

                title = (entry.get("title") or "").strip()
                summary = (entry.get("description") or "").strip()
                if not title or not archive_rules.exam_relevance(title, summary):
                    continue

                url = canonical(entry["url"])
                ident = "watch-" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
                old = previous.get(ident, {})
                found[ident] = {
                    "id": ident,
                    "category": category_for(source, language, title, summary),
                    "date": published.date().isoformat(),
                    "title": title[:350],
                    "title_bn": old.get("title_bn", ""),
                    "summary": summary[:500],
                    "source": source,
                    "url": entry["url"],
                    "language": language,
                    "verified": False,
                    "recordType": "publisher-headline",
                }
                if ident not in previous:
                    new_ids.add(ident)
                accepted += 1
                if len(found) >= MAX_ITEMS:
                    break

            feed_status.append({"source": source, "status": "ok", "items": accepted})
        except Exception as exc:
            feed_status.append({"source": source, "status": "error", "items": 0, "message": str(exc)[:180]})

    # Keep a short rolling window when a publisher feed is temporarily unavailable.
    for ident, item in previous.items():
        if ident in found:
            continue
        try:
            date = dt.datetime.strptime(item.get("date", ""), "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
        except Exception:
            continue
        if date >= RETAIN_AFTER:
            # Reapply today's exam-relevance and category rules to retained leads.
            # This prevents stale low-value headlines or old category mistakes from
            # surviving indefinitely when their original publisher feed is unavailable.
            title = (item.get("title") or "").strip()
            summary = (item.get("summary") or "").strip()
            if not title or not archive_rules.exam_relevance(title, summary):
                continue
            item = dict(item)
            item["category"] = category_for(
                item.get("source", ""), item.get("language", ""), title, summary
            )
            found[ident] = item

    # Translate a small number of English headlines per run; keep the original title too.
    translated = 0
    for item in sorted(found.values(), key=lambda x: x.get("date", ""), reverse=True):
        if translated >= TRANSLATE_LIMIT:
            break
        if item.get("language") == "en" and not item.get("title_bn"):
            bn = collector.translate_to_bangla(item.get("title", ""))
            if bn:
                item["title_bn"] = bn
                translated += 1

    items = sorted(found.values(), key=lambda x: (x.get("date", ""), x.get("source", "")), reverse=True)[:MAX_ITEMS]
    success_count = sum(x["status"] == "ok" for x in feed_status)
    checked_at = dt.datetime.now(TZ).isoformat(timespec="seconds")
    status = "ok" if success_count == len(collector.FEEDS) else ("warning" if success_count else "error")
    doc = {
        "schemaVersion": 1,
        "checkedAt": checked_at,
        "status": status,
        "feedSuccess": success_count,
        "feedTotal": len(collector.FEEDS),
        "newItems": len(new_ids),
        "translatedTitles": translated,
        "feeds": feed_status,
        "items": items,
        "note": "Recent exam-relevant publisher headlines only. These are unverified leads, not curated facts or MCQs.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(OUT)
    print(json.dumps({
        "status": status,
        "feedsOk": success_count,
        "feedsTotal": len(collector.FEEDS),
        "newLeads": len(new_ids),
        "retainedLeads": len(items),
        "translatedTitles": translated,
    }, ensure_ascii=False))
    # A source outage must not block the higher-priority job collectors.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
