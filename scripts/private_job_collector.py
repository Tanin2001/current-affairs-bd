#!/usr/bin/env python3
"""Collect public private-sector job listings from DhakaCareers into data/store.json.

DhakaCareers is an aggregator, not the employer. Each record links to its source
listing; applicants must verify the original employer/application page.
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
BASE = "https://dhakacareers.com"
LIST_URL = BASE + "/jobs/"
HEADERS = {"User-Agent": "CurrentAffairsBD/1.0 (+https://tanin2001.github.io/current-affairs-bd/)"}
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=6))).date()
MAX_UNDATED_AGE_DAYS = 60

def fetch(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read(3_000_000).decode("utf-8", "replace")

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.href=None; self.text=[]
    def handle_starttag(self, tag, attrs):
        if tag.lower()=="a":
            self.href=dict(attrs).get("href",""); self.text=[]
    def handle_data(self, data):
        if self.href is not None: self.text.append(data)
    def handle_endtag(self, tag):
        if tag.lower()=="a" and self.href is not None:
            self.links.append((self.href," ".join(" ".join(self.text).split())))
            self.href=None; self.text=[]

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.in_json=False; self.buf=[]; self.docs=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag.lower()=="script" and "ld+json" in a.get("type","").lower():
            self.in_json=True; self.buf=[]
    def handle_data(self, data):
        if self.in_json: self.buf.append(data)
    def handle_endtag(self, tag):
        if tag.lower()=="script" and self.in_json:
            raw="".join(self.buf).strip()
            try: self.docs.append(json.loads(raw))
            except Exception: pass
            self.in_json=False; self.buf=[]

def walk(value):
    if isinstance(value, dict):
        typ=value.get("@type")
        if typ=="JobPosting" or (isinstance(typ,list) and "JobPosting" in typ):
            yield value
        for v in value.values(): yield from walk(v)
    elif isinstance(value,list):
        for v in value: yield from walk(v)

def plain(value):
    return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",str(value or ""))).strip()

def parse_date(value):
    if not value: return ""
    try: return dt.datetime.fromisoformat(str(value).replace("Z","+00:00")).date().isoformat()
    except Exception:
        m=re.search(r"\d{4}-\d{2}-\d{2}",str(value))
        return m.group(0) if m else ""

def human_date(value):
    if not value: return ""
    iso=parse_date(value)
    if iso: return iso
    for fmt in ("%d %B %Y","%d %b %Y","%B %d, %Y","%b %d, %Y"):
        try: return dt.datetime.strptime(value.strip(),fmt).date().isoformat()
        except ValueError: pass
    return ""

def collect():
    listing=fetch(LIST_URL)
    lp=Links(); lp.feed(listing)
    detail_urls=[]
    for href,label in lp.links:
        absolute=urljoin(BASE,href)
        p=urlparse(absolute)
        if p.netloc.lower() not in ("dhakacareers.com","www.dhakacareers.com"): continue
        if not p.path.startswith("/jobs/") or p.path.rstrip("/")=="/jobs": continue
        if "/page/" in p.path: continue
        if absolute not in detail_urls: detail_urls.append(absolute)
    records=[]
    successful_detail_pages=0
    # Keep the request load modest; a later run will pick up subsequent listings.
    for detail_url in detail_urls[:24]:
        try:
            html=fetch(detail_url)
            successful_detail_pages += 1
            low=html.lower()
            if re.search(r">\s*expired\s*<",low): continue
            sp=Scripts(); sp.feed(html)
            postings=[p for doc in sp.docs for p in walk(doc)]
            if not postings:
                # Fallback for public listings without schema.org JobPosting JSON-LD.
                visible=plain(html)
                hm=re.search(r"<h1\b[^>]*>(.*?)</h1>",html,re.I|re.S)
                title=plain(hm.group(1)) if hm else ""
                if title:
                    cm=re.search(r"([A-Z0-9&.,'’() /-]{3,100}?)\s+(?:is seeking|is hiring|seeks|has an opening)",visible,re.I)
                    company=cm.group(1).strip(" -:") if cm else "Private employer (see circular)"
                    dm=re.search(r"(?:application\s+deadline|deadline|apply\s+by|last\s+date)\s*:?\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{1,2}\s+[A-Za-z]{3}\s+\d{4}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})",visible,re.I)
                    valid=human_date(dm.group(1)) if dm else ""
                    if not valid or dt.date.fromisoformat(valid)>=TODAY:
                        lp=Links();lp.feed(html);apply_url=""
                        for href,label in lp.links:
                            absolute=urljoin(detail_url,href)
                            host=(urlparse(absolute).hostname or "").lower()
                            if host and host not in ("dhakacareers.com","www.dhakacareers.com") and ("apply" in label.lower() or "linkedin.com/jobs" in absolute.lower()):
                                apply_url=absolute;break
                        ident="private-dhakacareers-"+hashlib.sha1(detail_url.encode()).hexdigest()[:14]
                        vacancy=""
                        vm=re.search(r"(?:vacancy|vacancies)\s*[:\-]?\s*(\d{1,4})",visible,re.I)
                        if vm: vacancy=vm.group(1)
                        records.append({
                            "id":ident,"sector":"private","org_en":company,"org_bn":company,
                            "title_en":title,"title_bn":title,"cat":"other","start":"","end":valid,
                            "vac":vacancy,"note":"Private-sector listing • Source: DhakaCareers aggregator. Verify the employer original circular before applying.",
                            "link":apply_url or detail_url,"source":"DhakaCareers public listing","sourceUrl":detail_url,
                            "added":TODAY.isoformat(),"status":"open"
                        })
                time.sleep(0.35); continue
            post=postings[0]
            title=plain(post.get("title"))
            org=post.get("hiringOrganization") or {}
            company=plain(org.get("name") if isinstance(org,dict) else org) or "Private employer"
            if not title: time.sleep(0.35); continue
            valid=parse_date(post.get("validThrough"))
            posted=parse_date(post.get("datePosted"))
            if valid and dt.date.fromisoformat(valid)<TODAY:
                time.sleep(0.35); continue
            # Listings without an application deadline are not assumed open forever.
            # Drop records whose posting date is older than 60 days.
            if not valid and posted and (TODAY - dt.date.fromisoformat(posted)).days > MAX_UNDATED_AGE_DAYS:
                time.sleep(0.35); continue
            location=""
            loc=post.get("jobLocation") or []
            if isinstance(loc,dict): loc=[loc]
            for entry in loc:
                addr=entry.get("address",{}) if isinstance(entry,dict) else {}
                if isinstance(addr,dict):
                    location=", ".join(x for x in [plain(addr.get("addressLocality")),plain(addr.get("addressRegion"))] if x)
                    if location: break
            employment=plain(post.get("employmentType"))
            salary=plain(post.get("baseSalary"))
            description=plain(post.get("description"))[:650]
            links=Links(); links.feed(html)
            apply_url=""
            for href,label in links.links:
                absolute=urljoin(detail_url,href)
                host=(urlparse(absolute).hostname or "").lower()
                if host and host not in ("dhakacareers.com","www.dhakacareers.com") and ("apply" in label.lower() or "linkedin.com/jobs" in absolute.lower()):
                    apply_url=absolute; break
            category="other"
            txt=(title+" "+company+" "+description).lower()
            if any(k in txt for k in ("bank","finance","accounts")): category="bank"
            elif any(k in txt for k in ("teacher","lecturer","school","university","education")): category="edu"
            elif any(k in txt for k in ("doctor","nurse","medical","health","hospital")): category="health"
            elif any(k in txt for k in ("engineer","software","developer","it ")) : category="other"
            ident="private-dhakacareers-"+hashlib.sha1(detail_url.encode()).hexdigest()[:14]
            note="Private-sector listing • "+(location or "Location in source")+((" • "+employment) if employment else "")
            if salary: note+=" • Salary: "+salary
            if description: note+=" • "+description[:360]
            note+=" • Source: DhakaCareers aggregator; verify details with the employer before applying."
            records.append({
                "id":ident,"sector":"private","org_en":company,"title_en":title+" — "+company,
                "org_bn":"","title_bn":"","cat":category,"start":posted,"end":valid,
                "note":note,"link":apply_url or detail_url,"source":"DhakaCareers public listing",
                "sourceUrl":detail_url,"added":TODAY.isoformat(),"status":"open"
            })
        except Exception as exc:
            print(f"Private listing skipped ({detail_url}): {exc}")
        time.sleep(0.35)
    if successful_detail_pages == 0:
        raise RuntimeError("No job detail pages could be fetched; keeping the previous set.")
    if not records:
        # A successful HTTP response with no parseable postings is not proof
        # that the source has zero vacancies; preserve the last verified set.
        raise RuntimeError("Job pages loaded, but no current listings were parseable; keeping the previous set.")
    return records

def main():
    store=json.loads(STORE.read_text(encoding="utf-8"))
    jobs=store.setdefault("jobs",[])
    group=next((g for g in jobs if g.get("id")=="private-dhakacareers"),None)
    if group is None:
        group={"id":"private-dhakacareers","source":"DhakaCareers public listing","checked":TODAY.isoformat(),"items":[]}
        jobs.append(group)

    # Expire undated/over-age vacancies even when the upstream aggregator is
    # temporarily unreachable. A stale posting date must never be presented
    # as an active vacancy just because the source fetch failed.
    def is_stale(item):
        end=parse_date(item.get("end"))
        start=parse_date(item.get("start"))
        if end and dt.date.fromisoformat(end) < TODAY:
            return True
        if not end:
            # For listings without an explicit deadline, use the posting date;
            # if absent, use the first-seen date. Never keep an undated item
            # forever merely because its source omitted datePosted.
            basis=start or parse_date(item.get("added"))
            if not basis:
                return True
            age=(TODAY-dt.date.fromisoformat(basis)).days
            return age > MAX_UNDATED_AGE_DAYS
        return False

    group["items"]=[item for item in group.get("items",[]) if not is_stale(item)]
    try:
        found=collect()
        old={x.get("id"):x for x in group.get("items",[])}
        current=[]
        for item in found:
            previous=old.get(item["id"],{})
            item["added"]=previous.get("added",item["added"])
            current.append(item)
        # The source's current listing page is the active set. Do not retain
        # old IDs that have disappeared from it: that made closed vacancies
        # remain visible indefinitely. If collection fails or returns no
        # parseable records, the exception path above preserves the old set.
        before=json.dumps(group.get("items",[]),ensure_ascii=False,sort_keys=True)
        group["items"]=current
        group["checked"]=TODAY.isoformat()
        group["status"]="ok"
        group["activeJobs"]=sum(1 for x in found if x.get("status")=="open" and (not x.get("end") or x["end"]>=TODAY.isoformat()))
        after=json.dumps(group["items"],ensure_ascii=False,sort_keys=True)
        store["privateJobStatus"]={"status":"ok","source":"DhakaCareers","activeJobs":group["activeJobs"],"changed":before!=after,"checkedAt":TODAY.isoformat()}
        print(f"Private jobs collector: {len(found)} current listings; {len(group['items'])} retained.")
    except Exception as exc:
        # On source outages, preserve only listings that are still plausibly
        # current. A missing deadline must not keep a six-month-old vacancy
        # visible forever. Records with an explicit future deadline are kept.
        previous_items=group.get("items",[])
        safe_items=[]
        for item in previous_items:
            end=parse_date(item.get("end"))
            posted=parse_date(item.get("start"))
            if end and dt.date.fromisoformat(end)<TODAY:
                continue
            basis=posted or parse_date(item.get("added"))
            if not end and (not basis or (TODAY-dt.date.fromisoformat(basis)).days>MAX_UNDATED_AGE_DAYS):
                continue
            safe_items.append(item)
        group["items"]=safe_items
        group["status"]="error"
        group["message"]=str(exc)[:240]
        group["activeJobs"]=sum(1 for x in safe_items if x.get("status")=="open")
        store["privateJobStatus"]={"status":"error","source":"DhakaCareers","activeJobs":group["activeJobs"],"changed":len(safe_items)!=len(previous_items),"checkedAt":TODAY.isoformat()}
        print(f"Private jobs source unavailable; stale records pruned and {len(safe_items)} plausible listings retained: {exc}")
    STORE.write_text(json.dumps(store,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
