#!/usr/bin/env python3
"""Collect public Bdjobs listing metadata; link applicants to the original listing.

Only metadata (title, employer, location, dates and listing URL) is stored.
Full job descriptions are not republished. If Bdjobs changes its public markup
or blocks automated access, the collector fails safely and keeps prior records.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import re
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "store.json"
BASE = "https://bdjobs.com"
LIST_URLS = [
    "https://bdjobs.com/h/jobs/",
    "https://jobs.bdjobs.com/jobsearch.asp?fcatId=0&icatId=",
]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; CurrentAffairsBD/1.0; +https://tanin2001.github.io/current-affairs-bd/)"}
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).date()
MAX_UNDATED_AGE_DAYS = 45

def fetch(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(4_000_000).decode("utf-8", "replace")

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]; self.href=None; self.text=[]
        self.in_json=False; self.buf=[]; self.docs=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag.lower()=="a":
            self.href=a.get("href",""); self.text=[]
        if tag.lower()=="script" and "ld+json" in a.get("type","").lower():
            self.in_json=True; self.buf=[]
    def handle_data(self, data):
        if self.href is not None: self.text.append(data)
        if self.in_json: self.buf.append(data)
    def handle_endtag(self, tag):
        if tag.lower()=="a" and self.href is not None:
            self.links.append((self.href," ".join(" ".join(self.text).split())))
            self.href=None; self.text=[]
        if tag.lower()=="script" and self.in_json:
            try: self.docs.append(json.loads("".join(self.buf).strip()))
            except Exception: pass
            self.in_json=False; self.buf=[]

def walk(value):
    if isinstance(value,dict):
        typ=value.get("@type")
        if typ=="JobPosting" or (isinstance(typ,list) and "JobPosting" in typ):
            yield value
        for child in value.values(): yield from walk(child)
    elif isinstance(value,list):
        for child in value: yield from walk(child)

def plain(value):
    return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",str(value or ""))).strip()

def parse_date(value):
    if not value: return ""
    raw=str(value).strip()
    try: return dt.datetime.fromisoformat(raw.replace("Z","+00:00")).date().isoformat()
    except Exception:
        m=re.search(r"\d{4}-\d{2}-\d{2}",raw)
        if m: return m.group(0)
    for fmt in ("%d %B %Y","%d %b %Y","%B %d, %Y","%b %d, %Y"):
        try: return dt.datetime.strptime(raw,fmt).date().isoformat()
        except ValueError: pass
    return ""

def collect():
    listing_html=None; listing_url=None; parser=None
    errors=[]
    for url in LIST_URLS:
        try:
            html=fetch(url)
            p=Parser(); p.feed(html)
            if p.links or p.docs:
                listing_html,listing_url,parser=html,url,p
                break
        except Exception as exc:
            errors.append(f"{url}: {exc}")
    if parser is None:
        raise RuntimeError("Bdjobs public listings unavailable: "+"; ".join(errors)[:1800])

    detail_urls=[]
    for href,label in parser.links:
        absolute=urljoin(listing_url,href)
        host=(urlparse(absolute).hostname or "").lower()
        path=urlparse(absolute).path.lower()
        if host.endswith("bdjobs.com") and ("/h/details/" in path or "/jobdetails/" in path or "/jobdetails" in path or "/jobs/" in path or "jobdetails" in path):
            if absolute not in detail_urls: detail_urls.append(absolute)
    # Some pages expose JobPosting JSON-LD directly; keep those as a valid path.
    direct_posts=[post for doc in parser.docs for post in walk(doc)]
    posts=[]
    for post in direct_posts:
        posts.append((post, listing_url))
    for url in detail_urls[:45]:
        try:
            detail=Parser(); detail.feed(fetch(url))
            found=[post for doc in detail.docs for post in walk(doc)]
            for post in found: posts.append((post,url))
        except Exception:
            pass
        time.sleep(0.2)

    records=[]; seen=set()
    for post,source_url in posts:
        title=plain(post.get("title"))
        org=post.get("hiringOrganization") or {}
        company=plain(org.get("name") if isinstance(org,dict) else org)
        if not title or not company: continue
        valid=parse_date(post.get("validThrough"))
        posted=parse_date(post.get("datePosted"))
        if valid and dt.date.fromisoformat(valid)<TODAY: continue
        if not valid and posted and (TODAY-dt.date.fromisoformat(posted)).days>MAX_UNDATED_AGE_DAYS: continue
        location=""
        loc=post.get("jobLocation") or []
        if isinstance(loc,dict): loc=[loc]
        for entry in loc:
            addr=entry.get("address",{}) if isinstance(entry,dict) else {}
            if isinstance(addr,dict):
                location=", ".join(x for x in [plain(addr.get("addressLocality")),plain(addr.get("addressRegion"))] if x)
                if location: break
        ident="private-bdjobs-"+hashlib.sha1((title+"|"+company+"|"+source_url).encode()).hexdigest()[:14]
        if ident in seen: continue
        seen.add(ident)
        txt=(title+" "+company).lower()
        category="other"
        if any(k in txt for k in ("bank","finance","account")): category="bank"
        elif any(k in txt for k in ("teacher","lecturer","school","university","education")): category="edu"
        elif any(k in txt for k in ("doctor","nurse","medical","health","hospital")): category="health"
        records.append({
            "id":ident,"sector":"private","org_en":company,"title_en":title,
            "org_bn":"","title_bn":"","cat":category,"start":posted,"end":valid,
            "note":"Private-sector vacancy • "+(location or "See original listing")+
                  " • Apply and verify eligibility on the Bdjobs listing.",
            "link":source_url,"source":"Bdjobs public listings","sourceUrl":source_url,
            "added":TODAY.isoformat(),"status":"open"
        })
    if not records:
        raise RuntimeError("Bdjobs page loaded but no current structured job listings were parseable; keeping previous records.")
    return records

def main():
    store=json.loads(STORE.read_text(encoding="utf-8"))
    groups=store.setdefault("jobs",[])
    group=next((g for g in groups if g.get("id")=="private-bdjobs"),None)
    if group is None:
        group={"id":"private-bdjobs","source":"Bdjobs public listings","items":[]}
        groups.append(group)
    try:
        found=collect()
        old={x.get("id"):x for x in group.get("items",[])}
        for item in found: item["added"]=old.get(item["id"],{}).get("added",item["added"])
        before=json.dumps(group.get("items",[]),ensure_ascii=False,sort_keys=True)
        group["items"]=found
        group["checked"]=TODAY.isoformat()
        group["status"]="ok"
        group["activeJobs"]=len(found)
        store["bdjobsStatus"]={"status":"ok","source":"Bdjobs public listings","activeJobs":len(found),"changed":before!=json.dumps(found,ensure_ascii=False,sort_keys=True),"checkedAt":TODAY.isoformat()}
        print(f"Bdjobs collector: {len(found)} current public listings.")
    except Exception as exc:
        previous=[]
        for item in group.get("items",[]):
            end=parse_date(item.get("end")); start=parse_date(item.get("start")) or parse_date(item.get("added"))
            if end and dt.date.fromisoformat(end)<TODAY: continue
            if not end and (not start or (TODAY-dt.date.fromisoformat(start)).days>MAX_UNDATED_AGE_DAYS): continue
            previous.append(item)
        group["items"]=previous
        group["status"]="error"; group["message"]=str(exc)[:240]
        group["activeJobs"]=len(previous)
        store["bdjobsStatus"]={"status":"error","source":"Bdjobs public listings","activeJobs":len(previous),"changed":False,"checkedAt":TODAY.isoformat()}
        print(f"Bdjobs source unavailable; kept {len(previous)} plausibly current records: {exc}")
    STORE.write_text(json.dumps(store,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
