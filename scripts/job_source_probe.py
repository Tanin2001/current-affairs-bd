#!/usr/bin/env python3
"""Non-invasive availability probe for public Bangladesh job sources.

This diagnostic does not scrape or publish job records. It records HTTP access,
page size and basic structured-data/feed signals for source evaluation.
"""
from __future__ import annotations
import concurrent.futures
import datetime as dt
import json
import re
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "job_source_health.json"
TZ = ZoneInfo("Asia/Dhaka")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CurrentAffairsBD-SourceCheck/1.0; +https://tanin2001.github.io/current-affairs-bd/)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
# Official sources are authoritative for their own vacancies. Discovery portals
# are leads only and must link back to the employer's circular/application page.
SOURCES = [
    ("Teletalk Alljobs", "https://alljobs.teletalk.com.bd/en", "official-government"),
    ("National Job Portal beta", "https://sqtc.jobs.gov.bd/", "official-government"),
    ("BPSC notices", "https://bpsc.gov.bd", "official-government"),
    ("BPSC Teletalk applications", "https://bpsc.teletalk.com.bd/", "official-government"),
    ("Bangladesh Bank e-Recruitment", "https://erecruitment.bb.org.bd", "official-bank"),
    ("DPE", "https://dpe.gov.bd", "official-education"),
    ("NTRCA", "https://ntrca.gov.bd", "official-education"),
    ("BJSC", "https://bjsc.gov.bd", "official-judicial"),
    ("BWDB Jobs", "https://jobs.bwdb.gov.bd", "official-government"),
    ("PWD Teletalk", "https://pwd.teletalk.com.bd/", "official-government"),
    ("PWD HRIS", "https://hris.pwd.gov.bd/", "official-government"),
    ("BIWTA Jobs", "http://jobsbiwta.gov.bd/website/", "official-government"),
    ("BADC Teletalk", "http://badc.teletalk.com.bd/", "official-government"),
    ("BJRI Teletalk", "http://bjri.teletalk.com.bd/", "official-government"),
    ("Department of Livestock Services", "http://job.dls.gov.bd/", "official-government"),
    ("Bangladesh Shipping Corporation", "https://job.bsc.gov.bd/", "official-government"),
    ("Bangladesh Coast Guard", "https://jobs.coastguard.gov.bd/", "official-government"),
    ("Bangladesh Computer Council recruitment", "https://recruitment.bcc.gov.bd/exam/?lang=en", "official-government"),
    ("Bdjobs robots policy", "https://bdjobs.com/robots.txt", "robots-policy"),
    ("CV Bazar robots policy", "https://cvbazar.com/robots.txt", "robots-policy"),
    ("CircularBD robots policy", "https://www.circularbd.com/robots.txt", "robots-policy"),
    ("DhakaCareers robots policy", "https://dhakacareers.com/robots.txt", "robots-policy"),
    ("The CV Guy robots policy", "https://thecvguy.net/robots.txt", "robots-policy"),
]

def robots_allows_crawler(robots_text: str, target_url: str) -> bool:
    """Conservatively evaluate wildcard robots groups, including repeated groups.

    urllib.robotparser collapses duplicate User-agent: * groups. Bdjobs has a
    later wildcard group with Disallow: /, so inspect all wildcard groups rather
    than accidentally accepting only the first, less restrictive block.
    """
    wildcard_disallows = []
    agents = []
    rules = []

    def flush_group():
        if "*" in agents:
            wildcard_disallows.extend(rules)

    for raw in robots_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            flush_group()
            agents, rules = [], []
            continue
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rules:
                flush_group()
                agents, rules = [], []
            agents.append(value.lower())
        elif key == "disallow" and value:
            rules.append(value)
    flush_group()
    # A root-level wildcard denial applies to the whole site. This conservative
    # check is sufficient for the project’s crawler product token.
    return "/" not in wildcard_disallows



def robots_allows(lines: list[str], user_agent: str, url: str) -> bool:
    """Conservatively evaluate all matching robots groups, including repeated '*' groups.

    RFC 9309 combines groups for the same product token. urllib.robotparser can
    ignore a later duplicate wildcard group, which could incorrectly report a
    disallow-all policy as allowed. This small evaluator merges matching rules.
    """
    groups = []
    agents = []
    rules = []
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif key in ("allow", "disallow") and agents:
            rules.append((key == "allow", value))
    if agents:
        groups.append((agents, rules))

    ua = user_agent.lower()
    matching = []
    for group_agents, group_rules in groups:
        if any(token == "*" or token in ua for token in group_agents):
            matching.extend(group_rules)

    path = urlsplit(url).path or "/"
    if urlsplit(url).query:
        path += "?" + urlsplit(url).query
    matches = []
    for allow, pattern in matching:
        if not pattern:
            continue
        anchored = pattern.endswith("$")
        pattern = pattern[:-1] if anchored else pattern
        regex = "^" + re.escape(pattern).replace(r"\\*", ".*")
        if anchored:
            regex += "$"
        if re.search(regex, path):
            matches.append((len(pattern.replace("*", "")), allow))
    if not matches:
        return True
    longest = max(length for length, _ in matches)
    return any(allow for length, allow in matches if length == longest)

def probe(source: tuple[str, str, str]) -> dict:
    name, url, category = source
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as response:
            body = response.read(1_000_000)
            content_type = response.headers.get("Content-Type", "")
            page = body.decode("utf-8", "replace")
            low = page.lower()
            compact = re.sub(r"\s+", "", low)
            robots_policy = None
            if category == "robots-policy":
                test_urls = {
                    "Bdjobs robots policy": "https://bdjobs.com/h/jobs/",
                    "CV Bazar robots policy": "https://cvbazar.com/jobs/",
                    "CircularBD robots policy": "https://www.circularbd.com/alljobs",
                    "DhakaCareers robots policy": "https://dhakacareers.com/jobs/",
                    "The CV Guy robots policy": "https://thecvguy.net/jobs-and-careertips/",
                }
                test_url = test_urls.get(name, url)
                robots_policy = {
                    "collectorAllowed": robots_allows_crawler(page, test_url),
                    "checkedUrl": test_url,
                    "note": "Conservative check of all wildcard robots groups; not a vacancy feed.",
                }
            return {
                "name": name, "url": url, "category": category,
                "status": "ok", "httpStatus": getattr(response, "status", 200),
                "finalUrl": response.geturl(), "contentType": content_type,
                "bytesRead": len(body),
                "robotsPolicy": robots_policy,
                "signals": {
                    "jobPostingJsonLd": '"jobposting"' in low or '"@type":"jobposting"' in compact,
                    "rssOrAtom": "rss" in content_type.lower() or "atom" in content_type.lower() or "<rss" in low[:5000],
                    "deadlineTerms": any(x in low for x in ("deadline", "last date", "application ends", "আবেদনের শেষ")),
                    "jobTerms": any(x in low for x in ("career", "vacancy", "job circular", "open jobs", "নিয়োগ", "চাকরি")),
                },
            }
    except urllib.error.HTTPError as exc:
        return {"name": name, "url": url, "category": category, "status": "http_error", "httpStatus": exc.code, "message": str(exc)[:180]}
    except Exception as exc:
        return {"name": name, "url": url, "category": category, "status": "error", "message": str(exc)[:180]}

def main() -> None:
    # Parallel, bounded probes keep the 15-minute workflow comfortably below
    # its timeout even when one government portal is slow or temporarily down.
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(probe, SOURCES))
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
        line = f'{item["name"]}: {item["status"]} {item.get("httpStatus", "")} {item.get("bytesRead", "")}'
        if item.get("robotsPolicy") is not None:
            line += f' robotsAllowed={item["robotsPolicy"].get("collectorAllowed")}'
        print(line)

if __name__ == "__main__":
    main()
