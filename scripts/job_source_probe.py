#!/usr/bin/env python3
"""Non-invasive availability probe for public Bangladesh job sources.

This diagnostic does not scrape or publish job records. It records HTTP access,
page size and basic structured-data/feed signals for source evaluation.
"""
from __future__ import annotations
import datetime as dt
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "job_source_health.json"
TZ = ZoneInfo("Asia/Dhaka")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CurrentAffairsBD-SourceCheck/1.0; +https://tanin2001.github.io/current-affairs-bd/)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
SOURCES = [
    ("Teletalk Alljobs", "https://alljobs.teletalk.com.bd/en", "official-government"),
    ("BPSC", "https://bpsc.gov.bd", "official-government"),
    ("Bangladesh Bank e-Recruitment", "https://erecruitment.bb.org.bd", "official-bank"),
    ("DPE", "https://dpe.gov.bd", "official-education"),
    ("NTRCA", "https://ntrca.gov.bd", "official-education"),
    ("BJSC", "https://bjsc.gov.bd", "official-judicial"),
    ("BWDB Jobs", "https://jobs.bwdb.gov.bd", "official-government"),
    ("Bdjobs public jobs", "https://bdjobs.com/h/jobs/", "private-discovery"),
    ("Alljobs private jobs", "https://alljobs.teletalk.com.bd/jobs/private", "private-discovery"),
    ("DhakaCareers", "https://dhakacareers.com/jobs/", "private-aggregator"),
    ("The CV Guy", "https://thecvguy.net/jobs-and-careertips/", "private-aggregator"),
]

def probe(name: str, url: str, category: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=18) as response:
            body = response.read(1_500_000)
            content_type = response.headers.get("Content-Type", "")
            text = body.decode("utf-8", "replace")
            low = text.lower()
            return {
                "name": name, "url": url, "category": category,
                "status": "ok", "httpStatus": getattr(response, "status", 200),
                "finalUrl": response.geturl(), "contentType": content_type,
                "bytesRead": len(body),
                "signals": {
                    "jobPostingJsonLd": '"jobposting"' in low or '"@type":"jobposting"' in re.sub(r"\s+", "", low),
                    "rssOrAtom": "rss" in content_type.lower() or "atom" in content_type.lower() or "<rss" in low[:5000],
                    "deadlineTerms": any(x in low for x in ("deadline", "last date", "application ends", "আবেদনের শেষ")),
                    "jobTerms": any(x in low for x in ("career", "vacancy", "job circular", "নিয়োগ", "চাকরি")),
                },
            }
    except urllib.error.HTTPError as exc:
        return {"name": name, "url": url, "category": category, "status": "http_error", "httpStatus": exc.code, "message": str(exc)[:180]}
    except Exception as exc:
        return {"name": name, "url": url, "category": category, "status": "error", "message": str(exc)[:180]}

def main() -> None:
    results = [probe(*source) for source in SOURCES]
    report = {
        "checkedAt": dt.datetime.now(TZ).astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "purpose": "availability-only; not proof of a current vacancy",
        "sources": results,
        "summary": {
            "total": len(results),
            "reachable": sum(x.get("status") == "ok" for x in results),
            "httpErrors": sum(x.get("status") == "http_error" for x in results),
            "errors": sum(x.get("status") == "error" for x in results),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    for item in results:
        print(f'{item["name"]}: {item["status"]} {item.get("httpStatus", "")} {item.get("bytesRead", "")}')

if __name__ == "__main__":
    main()
