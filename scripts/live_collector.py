#!/usr/bin/env python3
"""Collect free RSS headlines and official Teletalk live job-list rows into data/store.json.

No paid APIs, tokens, or AI keys are used. RSS content is kept in its source language
and explicitly labelled; this script does not pretend to translate or verify article claims.
"""
from __future__ import annotations
import datetime as dt
import concurrent.futures
from html import unescape
import json
import re
import sys
import subprocess
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, urljoin, quote, urlsplit, urlunsplit, parse_qsl, urlencode

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "store.json"
TZ = ZoneInfo("Asia/Dhaka")
NOW = dt.datetime.now(TZ)
TODAY = NOW.date()
MONTH_ID = TODAY.strftime("%Y-%m")
YEAR_ID = TODAY.strftime("%Y")
ENRICH_LIMIT_PER_RUN = 2  # Keep optional translations within public endpoint rate limits.
PRIVATE_JOB_STATUS = {"source": "Alljobs by Teletalk + JagoJobs", "status": "unknown", "activeJobs": 0, "changed": False}

FEEDS = [
    # Bangladesh sources: prefer publisher RSS endpoints with recent third-party
    # feed-monitor evidence; source failures are isolated by the watch collector.
    ("Dhaka Post", "https://www.dhakapost.com/rss", "bn"),
    ("Prothom Alo", "https://www.prothomalo.com/stories.rss", "bn"),
    ("bdnews24", "https://prod-qt-images.s3.amazonaws.com/production/bdnews24-english/feed.xml", "en"),
    ("The Business Standard", "https://www.tbsnews.net/top-news/rss.xml", "en"),
    ("The Daily Star", "https://www.thedailystar.net/taxonomy/term/1/rss.xml", "en"),
    ("Dhaka Tribune", "https://www.dhakatribune.com/rss/home", "en"),
    ("Jago News 24", "https://www.jagonews24.com/rss/rss.xml", "bn"),


    ("BBC News বাংলা", "https://feeds.bbci.co.uk/bengali/rss.xml", "bn"),
    # International sources
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "en"),
    ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml", "en"),
]
TELETALK_URL = "https://vas.teletalk.com.bd/clientLivejobs.php"
JOB_BN = {
    "DCFENI": "জেলা প্রশাসকের কার্যালয়, ফেনী",
    "DPHE": "জনস্বাস্থ্য প্রকৌশল অধিদপ্তর",
    "DCNARAIL": "জেলা প্রশাসকের কার্যালয়, নড়াইল",
    "DIGCTG": "রেঞ্জ ডিআইজি কার্যালয়, চট্টগ্রাম",
    "BACCP": "প্রতিরক্ষা মন্ত্রণালয় / BACCP",
    "RRFRANGPUR": "রেঞ্জ রিজার্ভ ফোর্স, রংপুর",
    "DCKC": "জেলা প্রশাসকের কার্যালয়, খাগড়াছড়ি",
    "DCJASHORE": "জেলা প্রশাসকের কার্যালয়, যশোর",
    "DCRAJSHAHI": "জেলা প্রশাসকের কার্যালয়, রাজশাহী",
    "ACC": "দুর্নীতি দমন কমিশন",
    "HED": "স্বাস্থ্য প্রকৌশল অধিদপ্তর",
    "DME": "মাদ্রাসা শিক্ষা অধিদপ্তর",
    "PMGCC": "ডাক বিভাগের কেন্দ্রীয় সার্কেল",
    "TAX8": "কর অঞ্চল-৮, ঢাকা",
    "SYLVAT": "কাস্টমস, এক্সাইজ ও ভ্যাট কমিশনারেট, সিলেট",
    "CSSYLHET": "সিভিল সার্জনের কার্যালয়, সিলেট",
    "BEPZA": "বাংলাদেশ রপ্তানি প্রক্রিয়াকরণ এলাকা কর্তৃপক্ষ",
    "BIWTC": "বাংলাদেশ অভ্যন্তরীণ নৌপরিবহন করপোরেশন",
    "DIVCOMBSL": "বিভাগীয় কমিশনারের কার্যালয়, বরিশাল",
    "BIAM": "বাংলাদেশ ইনস্টিটিউট অব অ্যাডমিনিস্ট্রেশন অ্যান্ড ম্যানেজমেন্ট ফাউন্ডেশন",
    "TAX23": "কর অঞ্চল-২৩, ঢাকা",
    "NDR": "প্রধানমন্ত্রীর কার্যালয়",
    "SYLTAX": "কর অঞ্চল, সিলেট",
    "CCB": "বাংলাদেশ প্রতিযোগিতা কমিশন",
    "TAX10": "কর অঞ্চল-১০, ঢাকা",
    "TAX24": "কর অঞ্চল-২৪, ঢাকা",
    "DGI": "কর নিরীক্ষা অধিদপ্তর, ঢাকা",
    "TAX9": "কর অঞ্চল-৯, ঢাকা",
    "MSW": "সমাজকল্যাণ মন্ত্রণালয়",
    "KATAX": "কর আপিল অঞ্চল, খুলনা",
    "RDA": "পল্লী উন্নয়ন একাডেমি, বগুড়া",
    "BPC": "বাংলাদেশ পেট্রোলিয়াম করপোরেশন",
    "DSCC": "ঢাকা দক্ষিণ সিটি করপোরেশন",
    "DCSIRAJGANJ": "জেলা প্রশাসকের কার্যালয়, সিরাজগঞ্জ",
    "DCCTG": "জেলা প্রশাসকের কার্যালয়, চট্টগ্রাম",
    "TAX15": "কর অঞ্চল-১৫, ঢাকা",
    "RNPL": "আরপিসিএল-নরিনকো ইন্টারন্যাশনাল পাওয়ার লিমিটেড",
    "ERLB": "ইস্টার্ন রিফাইনারি পিএলসি",
    "LGED": "স্থানীয় সরকার প্রকৌশল অধিদপ্তর",
    "BITAC": "বাংলাদেশ শিল্প কারিগরি সহায়তা কেন্দ্র",
    "DCNOAKHALI": "জেলা প্রশাসকের কার্যালয়, নোয়াখালী",
    "BRRI": "বাংলাদেশ ধান গবেষণা ইনস্টিটিউট",
    "DCKUSHTIA": "জেলা প্রশাসকের কার্যালয়, কুষ্টিয়া",
    "SBC": "সাধারণ বীমা করপোরেশন",
    "DCSHARIATPUR": "জেলা প্রশাসকের কার্যালয়, শরীয়তপুর",
}
HEADERS = {"User-Agent": "CurrentAffairsBD/1.0 (+https://tanin2001.github.io/current-affairs-bd/)"}
TELETALK_STATUS = {"source": "Teletalk official live jobs list", "status": "unknown", "activeJobs": 0}

def fetch(url: str, timeout: int = 20, retries: int = 3) -> bytes:
    """Fetch a public source with bounded retries and exponential backoff."""
    req = urllib.request.Request(url, headers=HEADERS)
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = response.read()
                if not body:
                    raise ValueError("empty response body")
                return body
        except Exception as exc:
            last_error = exc
            if attempt >= retries:
                break
            delay = min(2 ** attempt, 8)
            print(
                f"Request failed ({attempt}/{retries}) for {url}: {exc}; retrying in {delay}s.",
                file=sys.stderr,
            )
            time.sleep(delay)
    raise RuntimeError(f"Request failed after {retries} attempts: {last_error}") from last_error

def canonical_url(url: str) -> str:
    """Normalize tracking-only URL differences for reliable cross-feed deduplication."""
    try:
        parts = urlsplit((url or "").strip())
        if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
            return (url or "").strip()
        host = parts.netloc.lower()
        path = re.sub(r"/{2,}", "/", parts.path or "/").rstrip("/")
        if not path:
            path = "/"
        ignored = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "ref_src"}
        query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                 if not k.lower().startswith("utm_") and k.lower() not in ignored]
        query.sort()
        return urlunsplit((parts.scheme.lower(), host, path, urlencode(query, doseq=True), ""))
    except Exception:
        return (url or "").strip()


def deduplicate_feed_entries(entries: list[dict], limit: int = 100) -> list[dict]:
    """Keep the newest entry per canonical article URL across all publisher feeds."""
    unique: dict[str, dict] = {}
    for item in entries:
        key = canonical_url(item.get("url", ""))
        if not key:
            continue
        current = unique.get(key)
        if current is None or item.get("publishedAt", "") > current.get("publishedAt", ""):
            unique[key] = item
    return sorted(unique.values(), key=lambda item: item.get("publishedAt", ""), reverse=True)[:limit]


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s, flags=re.S)
    s = re.sub(r"&nbsp;?", " ", s, flags=re.I)
    s = re.sub(r"&amp;", "&", s)
    s = re.sub(r"&quot;", '"', s)
    s = re.sub(r"&#39;|&apos;", "'", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def tag_text(node, name: str) -> str:
    m = re.search(r"<(?:[\w.-]+:)?"+name+r"\b[^>]*>(.*?)</(?:[\w.-]+:)?"+name+r">", node, re.I|re.S)
    if not m:
        return ""
    v = m.group(1)
    if v.startswith("<![CDATA[") and v.endswith("]]>"):
        v = v[9:-3]
    return clean(v)

def parse_feed(xml: bytes, source: str, lang: str):
    text = xml.decode("utf-8", "replace")
    entries = re.findall(r"<item\b[^>]*>(.*?)</item\s*>", text, re.I|re.S)
    if not entries:
        entries = re.findall(r"<entry\b[^>]*>(.*?)</entry\s*>", text, re.I|re.S)
    out = []
    for node in entries[:80]:
        title = tag_text(node, "title")
        link = tag_text(node, "link")
        if not link:
            lm = re.search(r"<link\b[^>]*href=[\"']([^\"']+)", node, re.I)
            link = lm.group(1) if lm else ""
        guid = tag_text(node, "guid")
        link = link or guid
        desc = tag_text(node, "description") or tag_text(node, "summary") or tag_text(node, "content")
        pub = tag_text(node, "pubDate") or tag_text(node, "published") or tag_text(node, "updated")
        if not title or not link or not link.startswith(("http://", "https://")):
            continue
        try:
            d = parsedate_to_datetime(pub) if pub else None
            if d and d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)
            published = d.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z") if d else ""
        except Exception:
            published = ""
        if published:
            try:
                age = NOW.astimezone(dt.timezone.utc) - dt.datetime.fromisoformat(published.replace("Z","+00:00"))
                if age > dt.timedelta(days=3) or age < -dt.timedelta(hours=2):
                    continue
            except Exception:
                pass
        title = title[:350]
        desc = desc[:900]
        out.append({"title": title, "description": desc, "url": link, "source": source, "language": lang, "publishedAt": published})
    return out

class ArticleParagraphs(HTMLParser):
    """Extract readable article paragraphs without executing page content."""
    def __init__(self):
        super().__init__()
        self.in_p = False
        self.parts = []
        self.current = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "p":
            self.in_p = True
            self.current = []
    def handle_data(self, data):
        if self.in_p:
            self.current.append(data)
    def handle_endtag(self, tag):
        if tag.lower() == "p" and self.in_p:
            value = clean(" ".join(self.current))
            if len(value) >= 45:
                self.parts.append(value)
            self.in_p = False
            self.current = []

def _translated_payload(payload) -> str:
    """Extract text from Google public translation response formats."""
    if isinstance(payload, list) and payload and isinstance(payload[0], list):
        return "".join(segment[0] for segment in payload[0] if segment and segment[0])
    if isinstance(payload, dict):
        sentences = payload.get("sentences", [])
        return "".join(x.get("trans", "") for x in sentences if isinstance(x, dict)).strip()
    return ""


def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """Try public no-key Google endpoints; fail transparently when rate-limited."""
    text = (text or "").strip()
    if not text or source_lang == target_lang:
        return text
    chunks = []
    while text:
        part = text[:3000]
        if len(text) > 3000:
            cut = max(part.rfind(". "), part.rfind("? "), part.rfind("! "), part.rfind("। "))
            if cut > 1200:
                part = part[:cut + 1]
        chunks.append(part)
        text = text[len(part):].lstrip()
    translated = []
    for part in chunks[:4]:
        query = urlencode({"client": "gtx", "sl": source_lang, "tl": target_lang, "dt": "t", "q": part})
        endpoints = [
            "https://translate.googleapis.com/translate_a/single?" + query,
            "https://translate.google.com/translate_a/single?" + query,
            "https://clients5.google.com/translate_a/t?" + urlencode({"client": "dict-chrome-ex", "sl": source_lang, "tl": target_lang, "q": part}),
        ]
        result = ""
        errors = []
        for endpoint in endpoints:
            try:
                payload = json.loads(fetch(endpoint, timeout=10, retries=1).decode("utf-8"))
                result = _translated_payload(payload)
                if result:
                    break
                errors.append("empty translation response")
            except Exception as exc:
                errors.append(str(exc)[:120])
        if not result:
            # Last-resort no-key translation for short titles. MyMemory has public
            # daily limits, so it is used only after the three Google endpoints fail.
            try:
                fallback_url = "https://api.mymemory.translated.net/get?" + urlencode({
                    "q": part[:500], "langpair": source_lang + "|" + target_lang
                })
                fallback = json.loads(fetch(fallback_url, timeout=12, retries=1).decode("utf-8"))
                response_data = fallback.get("responseData") or {}
                candidate = clean(str(response_data.get("translatedText") or ""))
                if fallback.get("responseStatus") == 200 and candidate and candidate.casefold() != part.casefold():
                    result = candidate
                    print("Translation used public MyMemory fallback for a short source title.")
            except Exception as exc:
                errors.append("MyMemory fallback: " + str(exc)[:120])
        if not result:
            print("Translation " + source_lang + "->" + target_lang + " unavailable: " + "; ".join(errors), file=sys.stderr)
            return ""
        translated.append(result)
    return " ".join(translated).strip()

def translate_to_bangla(text: str) -> str:
    return translate_text(text, "en", "bn")


def translate_to_english(text: str) -> str:
    return translate_text(text, "bn", "en")


def enrich_rss_item(item: dict) -> bool:
    """Create a bilingual rendering where possible; retain source text on translation failure."""
    language = item.get("language", "en")
    if language not in ("bn", "en"):
        return False

    source_title = item.get("bn") if language == "bn" else item.get("en")
    source_detail = item.get("d_bn") if language == "bn" else item.get("d_en")
    source_title = source_title or ""
    source_detail = source_detail or source_title
    target_title_key = "en" if language == "bn" else "bn"
    target_detail_key = "d_en" if language == "bn" else "d_bn"
    target_title = item.get(target_title_key) or ""
    target_detail = item.get(target_detail_key) or ""
    title_placeholder = (not target_title or
                         target_title.startswith("Original Bangla headline:") or
                         target_title.startswith("মূল ইংরেজি শিরোনাম:"))
    detail_placeholder = (not target_detail or
                          target_detail.startswith("Original Bengali-source description:") or
                          target_detail.startswith("ইংরেজি সূত্রের মূল বিবরণ:"))
    needs_source_extract = len(source_detail) < 700 and detail_placeholder

    if item.get("translationAttemptedAt") == TODAY.isoformat() and item.get("translationStatus") == "source-language-only":
        return False
    if not (title_placeholder or detail_placeholder or not item.get("det", {}).get("what")):
        return False

    changed = False
    translate = translate_to_english if language == "bn" else translate_to_bangla
    if title_placeholder:
        translated_title = translate(source_title)
        if translated_title:
            item[target_title_key] = translated_title
        else:
            # Never publish a fake "Original Bangla headline" as if it were English.
            item[target_title_key] = ""
        changed = True

    body = ""
    if needs_source_extract:
        try:
            raw = fetch(item.get("url", ""), timeout=12, retries=1).decode("utf-8", "replace")
            parser = ArticleParagraphs()
            parser.feed(raw)
            body = " ".join(parser.parts[:12])[:6500]
        except Exception as exc:
            print(f"Article detail fetch skipped ({item.get('url','')}): {exc}", file=sys.stderr)

    full_source = body or source_detail or source_title
    if body and (not source_detail or len(source_detail) < len(body)):
        item["d_bn" if language == "bn" else "d_en"] = body
        source_detail = body
        changed = True
    if detail_placeholder:
        translated_detail = translate(full_source)
        item[target_detail_key] = translated_detail or ""
        changed = True

    item["translationAttemptedAt"] = TODAY.isoformat()
    published = item.get("publishedAt") or item.get("date") or ""
    det = item.setdefault("det", {})
    if published and not det.get("upd"):
        det["upd"] = published
        changed = True
    if full_source and not det.get("what"):
        det["what"] = full_source[:1800]
        changed = True
    if changed:
        item["detailSource"] = "Original publisher RSS/article; no independent fact-check performed"
        has_bilingual_title = bool(item.get("en") and item.get("bn"))
        has_bilingual_detail = bool(item.get("d_en") and item.get("d_bn"))
        item["translationStatus"] = "translated" if has_bilingual_title and has_bilingual_detail else "source-language-only"
        item["sourceVerification"] = "publisher-feed-lead"
        item["verified"] = False
    return changed

def category(text: str, source_lang: str) -> str:
    t = text.lower()
    if any(k in t for k in ["cricket","football","fifa","olympic","sport","খেলা","ক্রিকেট","ফুটবল"]): return "sport"
    if any(k in t for k in ["economy","bank","inflation","budget","business","trade","export","remittance","অর্থনীতি","ব্যাংক","বাজেট","রেমিট্যান্স"]): return "eco"
    if any(k in t for k in ["science","technology","ai ","artificial intelligence","space","নাসা","বিজ্ঞান","প্রযুক্তি"]): return "sci"
    if any(k in t for k in ["climate","weather","flood","cyclone","environment","দুর্যোগ","বন্যা","ঘূর্ণিঝড়","আবহাওয়া"]): return "env"
    if any(k in t for k in ["health","hospital","disease","vaccine","measles","স্বাস্থ্য","হাসপাতাল","রোগ","টিকা"]): return "hlt"
    if any(k in t for k in ["election","parliament","government","minister","court","law","police","রাজনীতি","নির্বাচন","সংসদ","সরকার","আদালত","আইন"]): return "pol" if source_lang == "en" else "bd"
    if any(k in t for k in ["world","international","united nations","g20","un ","global","ukraine","iran","ইউরোপ","বিশ্ব","জাতিসংঘ"]): return "intl"
    return "bd" if source_lang == "bn" else "intl"

class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]; self.row=None; self.cell=None; self.hrefs=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="tr": self.row={"cells":[],"hrefs":[]}
        elif self.row is not None and tag in ("td","th"): self.cell=[]
        elif self.row is not None and tag=="a" and a.get("href"): self.row["hrefs"].append(a["href"])
    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row["cells"].append(clean(" ".join(self.cell))); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None; self.cell=None

def parse_date(v: str):
    try: return dt.datetime.strptime(v.strip(), "%d-%b-%Y").date().isoformat()
    except Exception: return ""


class AnchorLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href", "")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            self.links.append((self.href, clean(" ".join(self.text))))
            self.href = None
            self.text = []


def find_official_circular(app_url: str) -> str:
    """Find a public advertisement/circular link on an official Teletalk portal."""
    try:
        html = fetch(app_url, timeout=8, retries=1).decode("utf-8", "replace")
        parser = AnchorLinks()
        parser.feed(html)
        app_host = (urlparse(app_url).hostname or "").lower()
        candidates = []
        for href, label in parser.links:
            absolute = urljoin(app_url, href)
            parsed = urlparse(absolute)
            host = (parsed.hostname or "").lower()
            if parsed.scheme not in ("http", "https") or not host:
                continue
            if host != app_host and not host.endswith(".teletalk.com.bd") and host != "teletalk.com.bd":
                continue
            path = parsed.path.lower()
            text = label.lower()
            is_pdf = path.endswith(".pdf") or ".pdf?" in absolute.lower()
            is_advertisement = any(word in text for word in ("advertisement", "circular", "নিয়োগ", "বিজ্ঞপ্তি"))
            if is_pdf or is_advertisement:
                candidates.append((0 if is_pdf else 1, absolute))
        return sorted(candidates)[0][1] if candidates else ""
    except Exception:
        return ""


def enrich_official_circular_links(items: list[dict]) -> int:
    """Attach direct official advertisement links without blocking the whole feed."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        links = list(pool.map(find_official_circular, [item["link"] for item in items]))
    found = 0
    for item, circular_url in zip(items, links):
        if circular_url:
            item["circularUrl"] = circular_url
            found += 1
    return found


def teletalk_titles(org_en: str, org_bn: str = "") -> tuple[str, str]:
    """Use a transparent recruitment label when the live index omits individual post titles."""
    org_en = clean(org_en) or "Government organisation"
    org_bn = clean(org_bn)
    return f"Recruitment circular — {org_en}", (
        f"নিয়োগ বিজ্ঞপ্তি — {org_bn}" if org_bn else f"নিয়োগ বিজ্ঞপ্তি — {org_en}"
    )


class JagoJobsHomepageParser(HTMLParser):
    """Read only public job-card links grouped under employer headings."""
    def __init__(self):
        super().__init__()
        self.company = ""
        self.anchor = None
        self.entries = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            attrs = dict(attrs)
            self.anchor = {"href": attrs.get("href", ""), "text": []}

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor["text"].append(data)

    def handle_endtag(self, tag):
        if tag.lower() != "a" or self.anchor is None:
            return
        href = urljoin("https://jagojobs.com/", self.anchor.get("href", ""))
        label = clean(" ".join(self.anchor.get("text", [])))
        self.anchor = None
        if not href or not label or label.casefold() in {"\u09ac\u09bf\u09b8\u09cd\u09a4\u09be\u09b0\u09bf\u09a4", "details", "view all", "view all jobs"}:
            return
        path = urlparse(href).path
        parts = [part for part in path.split("/") if part]
        # Employer blogs and article links sometimes inherit the previous
        # company heading; they are not job circulars.
        if any(part.casefold() in {"blog", "blogs", "article", "articles", "news"} for part in parts):
            return
        if label.casefold().startswith("বিস্তারিত") or label.casefold().startswith("details"):
            return
        if "company-jobs" in parts:
            if "view all" not in label.casefold():
                self.company = label
            return
        # Individual JagoJobs cards use a category slug followed by a numeric ID.
        if len(parts) >= 2 and parts[-1].isdigit() and parts[-2] != "company-jobs":
            if is_private_jagojobs_employer(self.company):
                self.entries.append({
                    "company": self.company,
                    "title": label,
                    "url": href,
                    "id": parts[-1],
                })


def is_private_jagojobs_employer(name: str) -> bool:
    value = clean(name).casefold()
    if not value:
        return False
    government_markers = (
        "bangladesh", "ministry", "directorate", "university", "commission",
        "police", "office", "authority", "department", "government", "govt",
        "board", "tax commissioner", "railway", "port authority", "bepza",
        "post directorate", "prime minister", "customs", "district",
    )
    if any(marker in value for marker in government_markers):
        return False
    private_markers = (
        "group", "limited", " ltd", "plc", "industries", "pharmaceuticals",
        "pharma", "garments", "textile", "telecom", "communications",
        "holdings", "trading", "motors", "corporation",
    )
    return any(marker in value for marker in private_markers)


def parse_jagojobs_detail_dates(page: str) -> tuple[str, str]:
    """Extract published/deadline dates from visible text or JobPosting JSON-LD."""
    bengali_digits = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
    bengali_months = {
        "জানুয়ারি": 1, "জানুয়ারি": 1, "ফেব্রুয়ারি": 2, "ফেব্রুয়ারি": 2,
        "মার্চ": 3, "এপ্রিল": 4, "মে": 5, "জুন": 6, "জুলাই": 7,
        "আগস্ট": 8, "সেপ্টেম্বর": 9, "অক্টোবর": 10, "নভেম্বর": 11, "ডিসেম্বর": 12,
    }

    def normalize(value):
        if not value:
            return ""
        value = unescape(str(value)).strip().translate(bengali_digits)
        value = re.sub(r"\s+", " ", value).strip(" .,:;")
        try:
            if re.match(r"^20\d{2}-\d{2}-\d{2}", value):
                return dt.date.fromisoformat(value[:10]).isoformat()
        except Exception:
            pass
        for fmt in ("%d %b %Y", "%d %B %Y", "%B %d %Y", "%b %d %Y",
                    "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return dt.datetime.strptime(value.replace(",", ""), fmt).date().isoformat()
            except Exception:
                continue
        match = re.search(r"(\d{1,2})\s+([\u0980-\u09FF]+)\s+(20\d{2})", value)
        if match:
            month = bengali_months.get(match.group(2))
            if month:
                try:
                    return dt.date(int(match.group(3)), month, int(match.group(1))).isoformat()
                except Exception:
                    pass
        return ""

    def find_job_posting(node):
        if isinstance(node, dict):
            kind = node.get("@type", "")
            kinds = kind if isinstance(kind, list) else [kind]
            if any(str(x).casefold() == "jobposting" for x in kinds):
                return node
            for value in node.values():
                found = find_job_posting(value)
                if found:
                    return found
        elif isinstance(node, list):
            for value in node:
                found = find_job_posting(value)
                if found:
                    return found
        return None

    published = ""
    deadline = ""
    for match in re.finditer(
        r"<script[^>]+type=['\"]application/ld\+json['\"][^>]*>(.*?)</script>",
        page or "", re.I | re.S,
    ):
        try:
            posting = find_job_posting(json.loads(match.group(1)))
            if posting:
                published = normalize(posting.get("datePosted"))
                deadline = normalize(posting.get("validThrough"))
                if published or deadline:
                    break
        except Exception:
            continue

    text = clean(page)
    date_pattern = r"(\d{1,2}\s+[A-Za-z]{3,12}\s+20\d{2}|20\d{2}-\d{2}-\d{2}(?:T[^ ]+)?|\d{1,2}[/-]\d{1,2}[/-]20\d{2}|[A-Za-z]{3,12}\s+\d{1,2},?\s+20\d{2}|[০-৯]{1,2}\s+[\u0980-\u09FF]+\s+[০-৯]{4})"
    if not deadline:
        deadline_match = re.search(
            r"(?:Application\s+)?(?:Deadline|Last\s+Date|Closing\s+Date|আবেদনের\s*শেষ\s*তারিখ)\s*:?\s*" + date_pattern,
            text, re.I,
        )
        if deadline_match:
            deadline = normalize(deadline_match.group(1))
    if not published:
        published_match = re.search(
            r"(?:Published|Posted|Date\s+Posted|প্রকাশিত)\s*:?\s*" + date_pattern,
            text, re.I,
        )
        if published_match:
            published = normalize(published_match.group(1))
    return published, deadline


def jagojobs_listing_is_current(published: str, deadline: str, today=None) -> bool:
    """Require a future deadline or recent publication date; never keep undated jobs."""
    today = today or TODAY
    if deadline:
        try:
            return dt.date.fromisoformat(str(deadline)[:10]) >= today
        except Exception:
            return False
    if published:
        try:
            return dt.date.fromisoformat(str(published)[:10]) >= today - dt.timedelta(days=45)
        except Exception:
            return False
    return False


def is_valid_jagojobs_job_record(item: dict) -> bool:
    """Reject employer blog/article links accidentally retained as job cards."""
    title = clean(item.get("title_en") or item.get("title_bn") or "").casefold()
    link = item.get("link") or item.get("url") or ""
    path_parts = [part.casefold() for part in urlparse(link).path.split("/") if part]
    if any(part in {"blog", "blogs", "article", "articles", "news"} for part in path_parts):
        return False
    if title.startswith(("বিস্তারিত", "details", "read more", "view details")):
        return False
    return bool(title and len(title) >= 5)


def collect_jagojobs_private(old_by_id=None):
    """Collect a small set of public private-sector listings from JagoJobs.

    The collector checks its public robots policy through job_source_probe.py,
    requests only the public homepage and at most 12 linked job detail pages,
    and stores only title, employer, published/deadline dates and source URL.
    """
    old_by_id = old_by_id or {}
    previous = [
        item for item in old_by_id.values()
        if item.get("source") == "JagoJobs public listing"
        and item.get("sector") == "private"
        and item.get("status") == "open"
        and jagojobs_listing_is_current(item.get("start", ""), item.get("end", ""))
        and is_valid_jagojobs_job_record(item)
    ]
    # Respect the latest robots check; a missing/denied policy means no scraping.
    try:
        health_path = ROOT / "data" / "job_source_health.json"
        health = json.loads(health_path.read_text(encoding="utf-8")) if health_path.exists() else {}
        policy = next((x for x in health.get("sources", []) if x.get("name") == "JagoJobs robots policy"), None)
        if not policy or policy.get("status") != "ok" or not (policy.get("robotsPolicy") or {}).get("collectorAllowed"):
            print("JagoJobs collector skipped: latest robots policy is missing or does not allow this path.", file=sys.stderr)
            return previous
    except Exception as exc:
        print(f"JagoJobs robots-policy check unavailable; retaining previous public listings: {exc}", file=sys.stderr)
        return previous
    # Avoid repeated detail requests during an immediate manual refresh.
    recent_checks = [x.get("sourceCheckedAt") for x in previous if x.get("sourceCheckedAt")]
    if recent_checks:
        try:
            last_checked = max(dt.datetime.fromisoformat(x) for x in recent_checks)
            if (NOW - last_checked).total_seconds() < 600:
                print(f"JagoJobs public listings reused from recent check at {last_checked.isoformat()}.")
                return previous
        except Exception:
            pass
    try:
        raw = fetch("https://jagojobs.com/", timeout=18, retries=2).decode("utf-8", "replace")
        parser = JagoJobsHomepageParser()
        parser.feed(raw)
        home_text = clean(raw)
        home_folded = home_text.casefold()
        unique = {}
        for entry in parser.entries:
            unique[entry["id"]] = entry
        candidates = list(unique.values())[:12]

        def enrich(entry):
            try:
                published = ""
                deadline = ""
                title_index = home_folded.find(entry["title"].casefold())
                if title_index >= 0:
                    # Some public listing cards show dates beside the title,
                    # even when their linked detail route is JavaScript-rendered.
                    card_text = home_text[max(0, title_index - 180):title_index + 1100]
                    published, deadline = parse_jagojobs_detail_dates(card_text)
                if not deadline or not published:
                    try:
                        detail = fetch(entry["url"], timeout=12, retries=1).decode("utf-8", "replace")
                        detail_published, detail_deadline = parse_jagojobs_detail_dates(detail)
                        published = published or detail_published
                        deadline = detail_deadline or deadline
                    except Exception as detail_error:
                        if not published and not deadline:
                            print(f"JagoJobs detail skipped ({entry['url']}): {detail_error}", file=sys.stderr)
                            return None
                # Some current JagoJobs posts expose a publication date but omit
                # a deadline. Keep only recent (45-day) posts in that case and
                # make the missing deadline explicit in the card note.
                if not jagojobs_listing_is_current(published, deadline):
                    return None
                ident = "jagojobs-" + entry["id"]
                old = old_by_id.get(ident, {})
                return {
                    "id": ident,
                    "sourceCheckedAt": NOW.isoformat(timespec="seconds"),
                    "org_en": entry["company"],
                    "title_en": entry["title"],
                    "title_bn": "",
                    "cat": "other",
                    "start": published,
                    "end": deadline,
                    "note": "Listed publicly by JagoJobs. " + ("The deadline is shown as reported by the source." if deadline else "The source did not publish an application deadline; verify it on the original listing/employer page.") + " Confirm eligibility and all instructions on the original listing and employer page.",
                    "link": entry["url"],
                    "added": old.get("added", TODAY.isoformat()),
                    "status": "open",
                    "sector": "private",
                    "source": "JagoJobs public listing",
                }
            except Exception as exc:
                print(f"JagoJobs detail skipped ({entry.get('url')}): {exc}", file=sys.stderr)
                return None

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            rows = list(pool.map(enrich, candidates))
        items = [row for row in rows if row]
        with_deadline = sum(1 for item in items if item.get("end"))
        print(f"JagoJobs public listings: {len(candidates)} checked; {len(items)} current private listings, {with_deadline} with a source-listed deadline.")
        return items
    except Exception as exc:
        print(f"JagoJobs public listing check unavailable: {exc}", file=sys.stderr)
        return previous


def parse_api_date(value):
    """Normalize public Alljobs API date fields to YYYY-MM-DD."""
    if value is None:
        return ""
    raw = str(value).strip()
    if not raw:
        return ""
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            return dt.date.fromisoformat(raw).isoformat()
        try:
            return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
        except Exception:
            pass
        for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                return dt.datetime.strptime(raw[:25], fmt).date().isoformat()
            except Exception:
                continue
    except Exception:
        pass
    match = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if match:
        try:
            return dt.date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
        except Exception:
            return ""
    return ""


def _find_api_list(document, keys):
    """Find a named list through common API response wrappers."""
    wanted = {x.casefold() for x in keys}
    if isinstance(document, dict):
        for key, value in document.items():
            if str(key).casefold() in wanted and isinstance(value, list):
                return value
        for value in document.values():
            found = _find_api_list(value, keys)
            if found is not None:
                return found
    elif isinstance(document, list):
        for value in document[:5]:
            found = _find_api_list(value, keys)
            if found is not None:
                return found
    return None


def _api_value(record, *keys):
    if not isinstance(record, dict):
        return ""
    for key in keys:
        value = record.get(key)
        if value not in (None, ""):
            return value
    lowered = {str(k).casefold(): v for k, v in record.items()}
    for key in keys:
        value = lowered.get(key.casefold())
        if value not in (None, ""):
            return value
    return ""


def _normalize_alljobs_record(record, sector, old_by_id):
    primary_id = _api_value(record, "job_primary_id", "jobPrimaryId", "id", "job_id", "jobId")
    title_en = clean(str(_api_value(record, "job_title", "jobTitle", "title", "post_name", "postName")))
    title_bn = clean(str(_api_value(record, "job_title_bn", "jobTitleBn", "title_bn", "post_name_bn", "postNameBn")))
    org_en = clean(str(_api_value(record, "org_name", "orgName", "organization_name", "organizationName", "company_name", "companyName")))
    org_bn = clean(str(_api_value(record, "org_name_bn", "orgNameBn", "organization_name_bn", "company_name_bn")))
    deadline = parse_api_date(_api_value(record, "deadline_date", "deadlineDate", "application_end_date", "applicationEndDate", "end_date", "last_date", "lastDate"))
    start = parse_api_date(_api_value(record, "application_start_date", "applicationStartDate", "start_date", "startDate"))
    published = parse_api_date(_api_value(record, "published_date", "publishedDate", "date_posted", "datePosted"))
    salary_value = _api_value(record, "salary", "salary_range", "salaryRange", "salary_text", "salaryText")
    location_value = _api_value(record, "job_location", "jobLocation", "location", "job_location_name", "jobLocationName")
    job_type = clean(str(_api_value(record, "job_type", "jobType", "employment_type", "employmentType")))
    def display_value(value):
        if isinstance(value, (dict, list)):
            return clean(json.dumps(value, ensure_ascii=False))
        return clean(str(value)) if value not in (None, "") else ""
    status_raw = str(_api_value(record, "status", "job_status", "jobStatus", "application_status")).casefold()
    # Do not reject unfamiliar status labels: the public API may use values
    # such as "ongoing" or numeric codes. Reject only explicit terminal states.
    if any(x in status_raw for x in ("expired", "closed", "inactive", "cancelled", "canceled", "draft", "deleted")):
        return None
    if deadline and dt.date.fromisoformat(deadline) < TODAY:
        return None
    # Private-sector cards must carry a source-reported, future deadline.
    # A missing deadline is not evidence that an application is still open.
    if sector == "private" and not deadline:
        return None
    # Do not disguise an employer name as a job title (or vice versa).
    # Skip incomplete API rows instead of publishing misleading job cards.
    if not (title_en or title_bn) or not (org_en or org_bn) or not primary_id:
        return None
    detail_url = str(_api_value(record, "job_detail_url", "jobDetailUrl", "detail_url", "detailUrl", "job_url", "jobUrl", "url"))
    apply_url = str(_api_value(record, "application_site_url", "applicationSiteUrl", "application_url", "applicationUrl", "apply_url", "applyUrl"))
    link = detail_url or apply_url
    if link and not link.startswith(("https://", "http://")):
        link = urljoin("https://alljobs.teletalk.com.bd/", link.lstrip("/"))
    if not link:
        link = f"https://alljobs.teletalk.com.bd/jobs/{sector}/{primary_id}"
    vacancy = _api_value(record, "vacancy", "vacancies", "number_of_vacancy", "numberOfVacancy", "total_vacancy", "totalVacancy")
    ident = "alljobs-" + str(primary_id).strip()
    old = old_by_id.get(ident, {})
    item = {
        "id": ident,
        "org_bn": org_bn,
        "org_en": org_en,
        "title_en": title_en or title_bn,
        "title_bn": title_bn or title_en,
        "cat": "other",
        "start": start,
        "publishedAt": published,
        "end": deadline,
        "note": "Alljobs by Teletalk published-jobs API. Check the linked official circular for eligibility, grade, fee and final instructions; the API does not supply full eligibility criteria.",

        "link": link,
        "added": old.get("added", TODAY.isoformat()),
        "status": "open",
        "sector": sector,
        "source": "Alljobs by Teletalk official published-jobs API",
        "primaryId": str(primary_id),
    }
    if org_bn:
        item["org_bn"] = org_bn
    salary = display_value(salary_value)
    location = display_value(location_value)
    if salary:
        item["salary"] = salary
    if location:
        item["location"] = location
    if job_type:
        item["jobType"] = job_type
    if vacancy not in (None, ""):
        item["vac"] = clean(str(vacancy))
    return item


def collect_alljobs_api(old_by_id=None):
    """Fetch current government/private listings from Teletalk's public Alljobs API."""
    old_by_id = old_by_id or {}
    endpoint = "https://alljobs.teletalk.com.bd/api/v1/published-jobs/search?searchKeyword="
    request = urllib.request.Request(endpoint, headers={
        **HEADERS,
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://alljobs.teletalk.com.bd/en/jobs",
    })
    with urllib.request.urlopen(request, timeout=25) as response:
        raw = response.read()
    payload = json.loads(raw.decode("utf-8", "replace"))
    govt = _find_api_list(payload, ("govtJobs", "governmentJobs", "govt_jobs", "government_jobs"))
    private = _find_api_list(payload, ("privateJobs", "private_jobs", "privateVacancies"))
    if govt is None and private is None:
        raise ValueError("Alljobs API response did not contain govtJobs/privateJobs arrays")
    records = []
    if govt or private:
        sample = (govt or private)[0]
        print("Alljobs API sample fields: " + ", ".join(str(k) for k in sample.keys()) if isinstance(sample, dict) else "Alljobs API sample row is not an object.")
    for sector, rows in (("government", govt or []), ("private", private or [])):
        for row in rows:
            item = _normalize_alljobs_record(row, sector, old_by_id)
            if item:
                records.append(item)
    print(f"Alljobs API: {len(govt or [])} government rows, {len(private or [])} private rows; {len(records)} current records normalized.")
    return records


def collect_jobs():
    global TELETALK_STATUS, PRIVATE_JOB_STATUS
    previous_group = None
    try:
        store = json.loads(STORE.read_text(encoding="utf-8"))
        previous_group = next((g for g in store.get("jobs", []) if g.get("id") == "teletalk-live-circulars"), None)
    except Exception:
        pass
    old_by_id = {j.get("id"): j for j in (previous_group or {}).get("items", []) if isinstance(j, dict)}
    # Prefer the current public Alljobs API because it includes real post titles,
    # organization names, deadlines and separate government/private collections.
    try:
        api_items = collect_alljobs_api(old_by_id)
        if api_items:
            private_items = collect_jagojobs_private(old_by_id)
            api_items.extend(private_items)
            private_open = [x for x in api_items if x.get("sector") == "private" and x.get("status") in (None, "open", "live") and x.get("end") and x.get("end") >= TODAY.isoformat()]
            old_private_ids = {x.get("id") for x in old_by_id.values() if x.get("sector") == "private" and x.get("status") in (None, "open", "live")}
            new_private_ids = {x.get("id") for x in private_open}
            PRIVATE_JOB_STATUS = {
                "source": "Alljobs by Teletalk API + JagoJobs public listings",
                "status": "ok" if private_open else "no-current-listings",
                "activeJobs": len(private_open),
                "checkedAt": NOW.isoformat(timespec="seconds"),
                "changed": old_private_ids != new_private_ids,
                "message": "" if private_open else "No verifiable current private-sector listings with source-reported deadlines were returned by the checked public sources."
            }
            TELETALK_STATUS = {
                "source": "Alljobs by Teletalk public published-jobs API",
                "status": "ok",
                "activeJobs": len([x for x in api_items if x.get("sector") == "government"]),
                "privateJobs": len([x for x in api_items if x.get("sector") == "private"]),
                "privateSources": ["JagoJobs public listings"],
            }
            return api_items
        print("Alljobs API returned no current rows; falling back to the legacy official live-jobs index.", file=sys.stderr)
    except Exception as exc:
        print(f"Alljobs API unavailable; trying legacy Teletalk index: {exc}", file=sys.stderr)

    try:
        try:
            raw=fetch(TELETALK_URL, timeout=25).decode("utf-8","replace")
        except Exception:
            result=subprocess.run(["curl","--insecure","--location","--fail","--silent","--show-error","--retry","2","--max-time","35","--tlsv1.2","-A",HEADERS["User-Agent"],TELETALK_URL],capture_output=True,check=True,timeout=40)
            raw=result.stdout.decode("utf-8","replace")
        if "teletalk" not in raw.lower() and "jobs" not in raw.lower():
            raise ValueError("Teletalk response did not look like the public jobs index")
        parser=Rows(); parser.feed(raw)
        items=[]
        for row in parser.rows:
            cells=[x for x in row["cells"] if x]
            joined=" | ".join(cells)
            dates=re.findall(r"\b\d{2}-[A-Za-z]{3}-\d{4}\b", joined)
            if len(dates)<2 or "live" not in joined.lower(): continue
            start,end=parse_date(dates[0]),parse_date(dates[1])
            if not start or not end or dt.date.fromisoformat(end)<TODAY: continue
            href=next((h for h in row["hrefs"] if urlparse(h).scheme in ("http","https") and ((urlparse(h).hostname or "").lower()=="teletalk.com.bd" or (urlparse(h).hostname or "").lower().endswith(".teletalk.com.bd"))), "")
            if not href: continue
            org=next((c for c in cells if c not in dates and c.lower() not in ("live","ongoing","apply")), "")
            short=next((c for c in cells if re.fullmatch(r"[A-Z0-9_-]{2,18}",c) and c.upper() not in {"LIVE","OPEN","ONGOING","APPLY","NEW","ADMIT","DOWNLOAD"}), "")
            label=org or short or "Government recruitment"
            if label.lower().startswith("ffice of "): label="O"+label
            ident=(short or re.sub(r"[^a-z0-9]+","-",label.lower()).strip("-"))+"-"+end
            items.append({
                "id":"teletalk-"+ident.lower(),
                "org_bn":JOB_BN.get(short, ""),
                "org_en":label,
                "title_en":teletalk_titles(label, JOB_BN.get(short, ""))[0],
                "title_bn":teletalk_titles(label, JOB_BN.get(short, ""))[1],
                "cat":"other",
                "start":start,
                "end":end,
                "note":"Teletalk-এর সরকারি All Government/Semi-Government/Autonomous Jobs তালিকায় LIVE হিসেবে পাওয়া গেছে। পদসংখ্যা, যোগ্যতা, ফি ও সময়সীমার সঠিক বিবরণ অফিসিয়াল বিজ্ঞপ্তি/পোর্টালে যাচাই করুন।",
                "link":href,
                "added":old_by_id.get("teletalk-"+ident.lower(),{}).get("added",TODAY.isoformat()),
                "status":"open",
                "source":"Teletalk official live jobs list",
                "sector":"government",
            })
        circular_links = enrich_official_circular_links(items)
        private_items = collect_jagojobs_private(old_by_id)
        items.extend(private_items)
        private_open = [x for x in items if x.get("sector") == "private" and x.get("status") in (None, "open", "live") and (not x.get("end") or x.get("end") >= TODAY.isoformat())]
        old_private_ids = {x.get("id") for x in old_by_id.values() if x.get("sector") == "private" and x.get("status") in (None, "open", "live")}
        new_private_ids = {x.get("id") for x in private_open}
        PRIVATE_JOB_STATUS = {
            "source": "Teletalk legacy index + JagoJobs public listings",
            "status": "ok" if private_open else "no-current-listings",
            "activeJobs": len(private_open),
            "checkedAt": NOW.isoformat(timespec="seconds"),
            "changed": old_private_ids != new_private_ids,
            "message": "" if private_open else "No verifiable current private-sector listings with source-reported deadlines were returned by the checked public sources."
        }
        if items:
            TELETALK_STATUS = {
                "source": "Teletalk official live jobs list (legacy fallback)",
                "status": "ok",
                "activeJobs": len([x for x in items if (x.get("sector") or "government") == "government"]),
                "privateJobs": len([x for x in items if x.get("sector") == "private"]),
                "privateSources": ["JagoJobs public listings"],
                "circularLinks": circular_links,
            }
            print(f"Teletalk legacy fallback: {TELETALK_STATUS['activeJobs']} government and {TELETALK_STATUS['privateJobs']} private jobs; {circular_links} official circular links found.")
            return items
        TELETALK_STATUS = {"source": "Alljobs by Teletalk + legacy official live jobs list", "status": "warning", "activeJobs": 0, "message": "No current public job rows were returned by either official source."}
        print("No live Teletalk rows were recognized.", file=sys.stderr)
    except Exception as e:
        TELETALK_STATUS = {"source": "Alljobs by Teletalk official jobs sources", "status": "error", "activeJobs": 0, "message": str(e)[:240]}
        print(f"Teletalk fetch unavailable: {e}", file=sys.stderr)
    previous_private_count = sum(1 for x in old_by_id.values() if x.get("sector") == "private" and x.get("status") in (None, "open", "live") and (not x.get("end") or x.get("end") >= TODAY.isoformat()))
    PRIVATE_JOB_STATUS = {
        "source": "Alljobs by Teletalk + JagoJobs public listings",
        "status": "warning",
        "activeJobs": previous_private_count,
        "checkedAt": NOW.isoformat(timespec="seconds"),
        "changed": False,
        "message": "The public job sources could not be refreshed; previously published records were retained."
    }
    return None

def ensure_edition(store, date_id):
    ed=next((x for x in store["editions"] if x.get("date")==date_id),None)
    if ed: return ed
    ed={"date":date_id,"source":"live-feed","updatedAt":NOW.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z"),
        "title_en":f"Daily Current Affairs — {date_id}","title_bn":f"দৈনিক কারেন্ট অ্যাফেয়ার্স — {date_id}",
        "top":[],"sections":[],"mcqs":[]}
    store["editions"].append(ed)
    return ed

def ensure_section(ed, cat):
    sc=next((x for x in ed["sections"] if x.get("cat")==cat),None)
    if not sc:
        names={"bd":("Bangladesh","বাংলাদেশ"),"intl":("International","আন্তর্জাতিক"),"eco":("Economy","অর্থনীতি"),"pol":("Politics & Governance","রাজনীতি ও প্রশাসন"),"sport":("Sports","খেলাধুলা"),"sci":("Science & Technology","বিজ্ঞান ও প্রযুক্তি"),"env":("Environment","পরিবেশ"),"hlt":("Health","স্বাস্থ্য"),"edu":("Education","শিক্ষা"),"law":("Law & Justice","আইন ও বিচার"),"def":("Defence & Security","প্রতিরক্ষা ও নিরাপত্তা"),"awd":("Awards & Achievements","পুরস্কার ও অর্জন")}
        en,bn=names.get(cat,("News","খবর"))
        sc={"cat":cat,"title_en":en,"title_bn":bn,"items":[]}
        ed["sections"].append(sc)
    return sc


def archive_category(concern: str, headline: str) -> str:
    t=(concern+" "+headline).lower()
    if any(k in t for k in ["foreign", "international", "relations", "বিদেশ", "আন্তর্জাতিক"]): return "intl"
    if any(k in t for k in ["election", "political", "parliament", "prime minister", "president", "party", "নির্বাচন", "রাজনীতি", "সংসদ", "সরকার"]): return "pol"
    if any(k in t for k in ["finance", "commerce", "econom", "bank", "trade", "বাণিজ্য", "অর্থনীতি", "ব্যাংক"]): return "eco"
    if any(k in t for k in ["education", "university", "school", "শিক্ষা", "বিশ্ববিদ্যালয়"]): return "edu"
    if any(k in t for k in ["health", "hospital", "disease", "স্বাস্থ্য", "হাসপাতাল", "রোগ"]): return "hlt"
    if any(k in t for k in ["environment", "climate", "weather", "পরিবেশ", "জলবায়ু"]): return "env"
    if any(k in t for k in ["sport", "football", "cricket", "খেলা", "ক্রিকেট", "ফুটবল"]): return "sport"
    if any(k in t for k in ["court", "law", "tribunal", "আইন", "আদালত", "ট্রাইব্যুনাল"]): return "law"
    if any(k in t for k in ["defence", "defense", "military", "armed forces", "বাহিনী", "প্রতিরক্ষা"]): return "def"
    if any(k in t for k in ["science", "technology", "telecommunication", "বিজ্ঞান", "প্রযুক্তি"]): return "sci"
    return "bd"


def collect_parliament_clippings(store):
    """Backfill phone-friendly monthly/yearly archives from the Parliament Library
    for 2025 and 2026. Each year is tracked independently so failed months retry."""
    meta = store.setdefault("archiveMeta", {})
    added_total = 0

    for archive_year in (2025, 2026):
        archive_key = f"parliamentClippings{archive_year}"
        done = set(meta.setdefault(archive_key, []))
        for month in range(1, 13):
            month_id = f"{archive_year}-{month:02d}"
            if month_id in done:
                continue
            page_url = f"https://library.parliament.gov.bd/e-clipping-single-archive-month.show/{month}/{archive_year}"
            try:
                raw = fetch(page_url, timeout=25).decode("utf-8", "replace")
                parser = Rows()
                parser.feed(raw)
                if "e-clipping" not in raw.lower() and "archive" not in raw.lower():
                    raise ValueError("Response did not look like the Parliament Library archive")

                candidates = []
                for serial, row in enumerate(parser.rows):
                    cells = row.get("cells", [])
                    if len(cells) < 7:
                        continue
                    headline = (cells[1] or "").strip()
                    concern = (cells[2] or "").strip()
                    source = (cells[3] or "").strip() or "Bangladesh Parliament Library e-Clipping"
                    date_id = parse_date(cells[-1] or "")
                    if not headline or not date_id or not date_id.startswith(month_id):
                        continue
                    lower = (headline + " " + concern).lower()
                    if any(x in lower for x in ["editorial", "op-ed", "opinion column", "সম্পাদকীয়", "মতামত কলাম"]):
                        continue
                    direct = ""
                    for href in row.get("hrefs", []):
                        absolute = urljoin(page_url, href)
                        parsed = urlparse(absolute)
                        host = (parsed.hostname or "").lower()
                        if parsed.scheme in ("http", "https") and host and host != "library.parliament.gov.bd":
                            direct = absolute
                            break
                    if direct:
                        candidates.append({"serial": serial, "headline": headline, "concern": concern,
                                           "source": source, "date": date_id, "url": direct})

                candidates.sort(key=lambda x: (x["date"], -x["serial"]), reverse=True)
                chosen = candidates[:30]
                if not chosen:
                    print(f"Parliament archive {month_id}: no linked rows parsed; will retry later.", file=sys.stderr)
                    continue

                ts = NOW.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
                month_record = next((x for x in store["months"] if x.get("date") == month_id), None)
                if not month_record:
                    month_record = {"date": month_id, "source": "parliament-library-archive", "updatedAt": ts,
                                    "title_en": f"Monthly Current Affairs — {month_id}",
                                    "title_bn": f"মাসিক কারেন্ট অ্যাফেয়ার্স — {month_id}", "sections": [], "mcqs": []}
                    store["months"].append(month_record)
                year_record = next((x for x in store["years"] if x.get("date") == str(archive_year)), None)
                if not year_record:
                    year_record = {"date": str(archive_year), "source": "parliament-library-archive", "updatedAt": ts,
                                   "title_en": f"Yearly Current Affairs — {archive_year}",
                                   "title_bn": f"বার্ষিক কারেন্ট অ্যাফেয়ার্স — {archive_year}", "sections": [], "mcqs": []}
                    store["years"].append(year_record)

                digest = next((x for x in store["digest"] if x.get("date", "").startswith(month_id)), None)
                if not digest:
                    if month == 12:
                        end_day = 31
                    else:
                        end_day = (dt.date(archive_year, month + 1, 1) - dt.timedelta(days=1)).day
                    digest = {"date": f"{month_id}-{end_day:02d}", "updatedAt": ts, "topics": [], "mcqs": []}
                    store["digest"].append(digest)

                def ensure_archive_section(record, cat):
                    sc = next((z for z in record.get("sections", []) if z.get("cat") == cat), None)
                    if not sc:
                        names = {
                            "bd": ("Bangladesh", "বাংলাদেশ"), "intl": ("International Affairs", "আন্তর্জাতিক বিষয়াবলি"),
                            "eco": ("Economy", "অর্থনীতি"), "pol": ("Politics & Governance", "রাজনীতি ও প্রশাসন"),
                            "sport": ("Sports", "খেলাধুলা"), "sci": ("Science & Technology", "বিজ্ঞান ও প্রযুক্তি"),
                            "env": ("Environment", "পরিবেশ"), "hlt": ("Health", "স্বাস্থ্য"),
                            "edu": ("Education", "শিক্ষা"), "law": ("Law & Justice", "আইন ও বিচার"),
                            "def": ("Defence & Security", "প্রতিরক্ষা ও নিরাপত্তা"),
                            "awd": ("Awards & Achievements", "পুরস্কার ও অর্জন")
                        }
                        en, bn = names.get(cat, ("News", "খবর"))
                        sc = {"cat": cat, "title_en": en, "title_bn": bn, "items": []}
                        record.setdefault("sections", []).append(sc)
                    return sc

                bydate = {}
                month_add = 0
                month_seen = {z.get("url") for sc in month_record["sections"] for z in sc.get("items", [])}
                year_seen = {z.get("url") for sc in year_record["sections"] for z in sc.get("items", [])}
                topic_seen = {z.get("url") for z in digest.get("topics", [])}
                for x in chosen:
                    cat = archive_category(x["concern"], x["headline"])
                    is_bn = any("\\u0980" <= ch <= "\\u09ff" for ch in x["headline"])
                    if is_bn:
                        en = "Original Bangla headline: " + x["headline"]
                        bn = x["headline"]
                        den = "Headline archived by the Bangladesh Parliament Library e-Clipping service. Open the linked newspaper report for the full story."
                        dbn = "বাংলাদেশ জাতীয় সংসদ লাইব্রেরির e-Clipping আর্কাইভে সংরক্ষিত শিরোনাম। বিস্তারিত প্রতিবেদনের জন্য মূল সংবাদ-লিংক খুলুন।"
                        lang = "bn"
                    else:
                        en = x["headline"]
                        bn = "মূল ইংরেজি শিরোনাম: " + x["headline"]
                        den = "Headline archived by the Bangladesh Parliament Library e-Clipping service. Open the linked newspaper report for the full story."
                        dbn = "বাংলাদেশ জাতীয় সংসদ লাইব্রেরির e-Clipping আর্কাইভে সংরক্ষিত ইংরেজি শিরোনাম। বিস্তারিত প্রতিবেদনের জন্য মূল সংবাদ-লিংক খুলুন।"
                        lang = "en"
                    item = {"src": x["source"], "url": x["url"], "en": en, "bn": bn, "d_en": den, "d_bn": dbn,
                            "feed": "parliament-archive", "language": lang, "archiveConcern": x["concern"], "date": x["date"]}
                    if item["url"] not in month_seen:
                        ensure_archive_section(month_record, cat)["items"].append(item)
                        month_seen.add(item["url"])
                        month_add += 1
                    if item["url"] not in year_seen:
                        ensure_archive_section(year_record, cat)["items"].append(item)
                        year_seen.add(item["url"])
                    if item["url"] not in topic_seen:
                        digest.setdefault("topics", []).append({"cat": cat, "title_en": en, "title_bn": bn, "sum_bn": dbn,
                                                               "src": x["source"], "url": x["url"], "date": x["date"],
                                                               "feed": "parliament-archive"})
                        topic_seen.add(item["url"])
                    bydate.setdefault(x["date"], []).append(item)

                for date_id, items in bydate.items():
                    ed = next((x for x in store["editions"] if x.get("date") == date_id), None)
                    if not ed:
                        ed = {"date": date_id, "source": "parliament-library-archive", "updatedAt": ts,
                              "title_en": f"Daily Current Affairs — {date_id}",
                              "title_bn": f"দৈনিক কারেন্ট অ্যাফেয়ার্স — {date_id}", "top": [], "sections": [], "mcqs": []}
                        store["editions"].append(ed)
                    added_for_day = []
                    for item in items:
                        cat = archive_category(item.get("archiveConcern", ""), item.get("en", ""))
                        day_sec = ensure_archive_section(ed, cat)
                        if not any(z.get("url") == item["url"] for sec in ed["sections"] for z in sec.get("items", [])):
                            day_sec["items"].append(item)
                            added_for_day.append(item)
                    if added_for_day:
                        existing_top = ed.get("top", [])
                        for item in added_for_day:
                            if len(existing_top) < 4:
                                existing_top.append({"en": item["en"], "bn": item["bn"]})
                        ed["top"] = existing_top
                        ed["updatedAt"] = ts

                if month_add:
                    month_record["updatedAt"] = ts
                    year_record["updatedAt"] = ts
                    digest["updatedAt"] = ts
                    month_record.setdefault("archiveSource", f"Bangladesh Parliament Library e-Clipping {archive_year}")
                    year_record.setdefault("archiveSource", f"Bangladesh Parliament Library e-Clipping {archive_year}")
                    digest.setdefault("archiveSource", f"Bangladesh Parliament Library e-Clipping {archive_year}")
                    added_total += month_add
                done.add(month_id)
                print(f"Parliament archive {month_id}: {month_add} new linked headlines from {len(chosen)} selected.")
            except Exception as exc:
                print(f"Parliament archive {month_id} skipped: {exc}", file=sys.stderr)

        meta[archive_key] = sorted(done)

    store["months"].sort(key=lambda x: x.get("date", ""), reverse=True)
    store["years"].sort(key=lambda x: x.get("date", ""), reverse=True)
    store["digest"].sort(key=lambda x: x.get("date", ""), reverse=True)
    store["editions"].sort(key=lambda x: x.get("date", ""), reverse=True)
    return added_total


def migrate_legacy_language_placeholders(store: dict) -> int:
    """Remove fake pseudo-translations from all editions and roll-ups."""
    changed = 0
    for collection_name in ("editions", "months", "years"):
        for record in store.get(collection_name, []):
            for top in record.get("top", []):
                if top.get("en", "").startswith("Original Bangla headline: "):
                    top["en"] = ""
                    changed += 1
                if top.get("bn", "").startswith("মূল ইংরেজি শিরোনাম: "):
                    top["bn"] = ""
                    changed += 1
            for section in record.get("sections", []):
                for item in section.get("items", []):
                    lang = item.get("sourceLanguage") or item.get("language")
                    if item.get("en", "").startswith("Original Bangla headline: "):
                        item["en"] = ""
                        lang = "bn"
                        changed += 1
                    if item.get("d_en", "").startswith("Original Bengali-source description: "):
                        item["d_en"] = ""
                        lang = "bn"
                        changed += 1
                    if item.get("bn", "").startswith("মূল ইংরেজি শিরোনাম: "):
                        item["bn"] = ""
                        lang = "en"
                        changed += 1
                    if item.get("d_bn", "").startswith("ইংরেজি সূত্রের মূল বিবরণ: "):
                        item["d_bn"] = ""
                        lang = "en"
                        changed += 1
                    if lang in ("bn", "en"):
                        item["sourceLanguage"] = lang
                        status = ("translated" if item.get("en") and item.get("bn")
                                  and item.get("d_en") and item.get("d_bn")
                                  else "source-language-only")
                        if item.get("translationStatus") != status:
                            item["translationStatus"] = status
                            changed += 1
    for digest in store.get("digest", []):
        for topic in digest.get("topics", []):
            if topic.get("title_en", "").startswith("Original Bangla headline: "):
                original = topic["title_en"][len("Original Bangla headline: "):].strip()
                topic["title_en"] = topic.get("title_bn") or original
                topic["sourceLanguage"] = "bn"
                topic["translationStatus"] = "source-language-only"
                changed += 1
            if not topic.get("title_en") and topic.get("title_bn"):
                topic["sourceLanguage"] = "bn"
                topic["translationStatus"] = "source-language-only"
                changed += 1
            elif topic.get("title_en") and not topic.get("title_bn"):
                topic["sourceLanguage"] = "en"
                topic["translationStatus"] = "source-language-only"
                changed += 1
    return changed


def backfill_recent_titles(store: dict, limit: int = 2) -> int:
    """Try a small number of missing headline translations each run."""
    attempts = 0
    editions = sorted(store.get("editions", []), key=lambda x: x.get("date", ""), reverse=True)
    for edition in editions:
        for section in edition.get("sections", []):
            for item in section.get("items", []):
                if attempts >= limit:
                    return attempts
                if item.get("feed") != "rss":
                    continue
                if item.get("translationAttemptedAt") == TODAY.isoformat():
                    continue
                lang = item.get("sourceLanguage") or item.get("language")
                if lang == "en" and item.get("en") and not item.get("bn"):
                    target = "bn"
                    translated = translate_to_bangla(item["en"])
                elif lang == "bn" and item.get("bn") and not item.get("en"):
                    target = "en"
                    translated = translate_to_english(item["bn"])
                else:
                    continue
                attempts += 1
                item["translationAttemptedAt"] = TODAY.isoformat()
                if translated:
                    item[target] = translated
                    item["translationStatus"] = "title-translated"
                    item["translationEngine"] = "public-google-translate-endpoint"
    return attempts

def main():
    store=json.loads(STORE.read_text(encoding="utf-8"))
    for k in ("editions","months","years","digest","prep","jobs"):
        store.setdefault(k,[])
    archive_added=0
    migrated_placeholders = migrate_legacy_language_placeholders(store)
    title_backfill_attempts = backfill_recent_titles(store, limit=2)
    date_id=TODAY.isoformat()
    # Refresh government circulars from the official Teletalk live list.
    jobs=collect_jobs()
    job_status=dict(TELETALK_STATUS)
    job_changed=False
    if jobs is not None:
        group=next((g for g in store["jobs"] if g.get("id")=="teletalk-live-circulars"),None)
        before=json.dumps(group,ensure_ascii=False,sort_keys=True) if group else None
        if not group:
            group={"id":"teletalk-live-circulars","checked":date_id,"items":[]}
            store["jobs"].append(group)
        previous={j.get("id"):j for j in group.get("items",[])}
        for j in jobs:
            old=previous.get(j["id"],{})
            j["added"]=old.get("added",j["added"])
            previous[j["id"]]=j
        current_ids={j["id"] for j in jobs}
        for ident,old in previous.items():
            if ident not in current_ids and old.get("status")=="open":
                old["status"]="not-listed"
        group["items"]=list(previous.values())
        group["checked"]=date_id
        after=json.dumps(group,ensure_ascii=False,sort_keys=True)
        job_changed=(before!=after)

    found=[]
    feed_status=[]
    for source,url,lang in FEEDS:
        started = time.monotonic()
        try:
            batch=parse_feed(fetch(url),source,lang)
            found.extend(batch)
            status = "ok" if batch else "warning"
            entry = {"source": source, "status": status, "items": len(batch),
                     "seconds": round(time.monotonic() - started, 1)}
            if not batch:
                entry["message"] = "Feed responded, but no recent items could be parsed."
            feed_status.append(entry)
        except Exception as e:
            feed_status.append({"source": source, "status": "error", "items": 0,
                                "seconds": round(time.monotonic() - started, 1),
                                "message": str(e)[:240]})
            print(f"Feed skipped ({source}): {e}",file=sys.stderr)
    # Deduplicate RSS entries by canonical article URL, newest first.
    found = deduplicate_feed_entries(found, limit=100)
    date_id=TODAY.isoformat()
    had_edition=any(x.get("date")==date_id for x in store["editions"])
    ed=ensure_edition(store,date_id)
    seen={canonical_url(it.get("url", "")) for section in ed.get("sections",[]) for it in section.get("items",[])}
    added=[]
    enriched_this_run = 0
    for x in found:
        canonical = canonical_url(x["url"])
        if canonical in seen: continue
        cat=category(x["title"]+" "+x["description"],x["language"])
        if x["language"]=="bn":
            en=""
            bn=x["title"]
            de=""
            db=x["description"] or x["title"]
        else:
            en=x["title"]
            bn=""
            de=x["description"] or x["title"]
            db=""
        item={"src":x["source"],"url":x["url"],"en":en,"bn":bn,"d_en":de,"d_bn":db,
              "feed":"rss","language":x["language"],"sourceLanguage":x["language"],"publishedAt":x["publishedAt"],"date":date_id,
              "verified":False,"sourceVerification":"publisher-feed-lead","translationStatus":"source-language-only"}
        if enriched_this_run < ENRICH_LIMIT_PER_RUN:
            enrich_rss_item(item)
            enriched_this_run += 1
        ensure_section(ed,cat)["items"].append(item)
        added.append({"cat":cat,"title_en":item.get("en", en),"title_bn":item.get("bn", bn),"sum_bn":item.get("d_bn", db),"src":x["source"],"url":x["url"],"date":date_id,"publishedAt":x["publishedAt"],"feed":"rss"})
        seen.add(canonical)

    # Backfill English RSS stories already in today's edition so the language/detail
    # fix also applies to existing entries, not only future headlines.
    enriched_existing = 0
    for section in ed.get("sections", []):
        for existing_item in section.get("items", []):
            if existing_item.get("feed") == "rss" and existing_item.get("language") in ("bn", "en"):
                if enriched_this_run >= ENRICH_LIMIT_PER_RUN:
                    break
                if enrich_rss_item(existing_item):
                    enriched_existing += 1
                enriched_this_run += 1
        if enriched_this_run >= ENRICH_LIMIT_PER_RUN:
            break

    # Only touch news timestamps and archive roll-ups when new stories arrived.
    if added or migrated_placeholders or title_backfill_attempts or enriched_existing:
        ed["updatedAt"]=NOW.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
        all_items=[]
        for section in ed.get("sections",[]):
            for it in section.get("items",[]):
                if it.get("feed")=="rss": all_items.append(it)
        all_items.sort(key=lambda it:it.get("publishedAt",""),reverse=True)
        if all_items:
            from update_archive import exam_relevance
            priority_items = [x for x in all_items
                              if exam_relevance(x.get("en") or x.get("bn", ""),
                                                x.get("d_en") or x.get("d_bn", ""))]
            ed["top"]=[{"en":x.get("en",""),"bn":x.get("bn","")} for x in priority_items[:4]]

        def rollup(collection, key, title_en, title_bn):
            record=next((x for x in collection if x.get("date")==key),None)
            if not record:
                record={"date":key,"source":"live-rollup","updatedAt":ed["updatedAt"],"title_en":title_en,"title_bn":title_bn,"sections":[],"mcqs":[]}
                collection.append(record)
            bycat={s.get("cat"):s for s in record.get("sections",[])}
            changed=False
            for section in ed.get("sections",[]):
                for item in section.get("items",[]):
                    if item.get("feed")!="rss": continue
                    dest=bycat.get(section["cat"])
                    if not dest:
                        dest={"cat":section["cat"],"title_en":section["title_en"],"title_bn":section["title_bn"],"items":[]}
                        record["sections"].append(dest); bycat[section["cat"]]=dest
                    item_key = canonical_url(item.get("url", ""))
                    existing_index = next((i for i, old in enumerate(dest.get("items", []))
                                            if canonical_url(old.get("url", "")) == item_key), None)
                    if existing_index is None:
                        dest["items"].append(item); changed=True
                    elif dest["items"][existing_index] != item:
                        dest["items"][existing_index] = item; changed=True
            if changed or record.get("updatedAt") is None:
                record["updatedAt"]=ed["updatedAt"]

        rollup(store["months"],MONTH_ID,f"Monthly Current Affairs — {MONTH_ID}",f"মাসিক কারেন্ট অ্যাফেয়ার্স — {MONTH_ID}")
        rollup(store["years"],YEAR_ID,f"Yearly Current Affairs — {YEAR_ID}",f"বার্ষিক কারেন্ট অ্যাফেয়ার্স — {YEAR_ID}")

        dig=next((x for x in store["digest"] if x.get("date")==date_id),None)
        if not dig:
            dig={"date":date_id,"updatedAt":ed["updatedAt"],"topics":[],"mcqs":[]}
            store["digest"].append(dig)
        existing_topics={canonical_url(x.get("url", "")):i for i,x in enumerate(dig.get("topics",[]))}
        for section in ed.get("sections", []):
            for item in section.get("items", []):
                if item.get("feed") != "rss":
                    continue
                topic = {
                    "cat": section.get("cat", ""),
                    "title_en": item.get("en", ""),
                    "title_bn": item.get("bn", ""),
                    "sourceLanguage": item.get("sourceLanguage") or item.get("language", ""),
                    "translationStatus": item.get("translationStatus", "source-language-only"),
                    "sum_bn": item.get("d_bn", ""),
                    "src": item.get("src", ""),
                    "url": item.get("url", ""),
                    "date": item.get("date", date_id),
                    "publishedAt": item.get("publishedAt", ""),
                    "feed": "rss",
                }
                topic_key = canonical_url(topic["url"])
                if topic_key in existing_topics:
                    dig["topics"][existing_topics[topic_key]] = topic
                else:
                    dig["topics"].append(topic)
                    existing_topics[topic_key] = len(dig["topics"]) - 1
        dig["updatedAt"]=ed["updatedAt"]

    # Lower-priority historical clipping backfill runs after current affairs checks and both job collectors.
    archive_added=collect_parliament_clippings(store)

    # Don't create an empty day or a no-op commit when there is nothing new.
    if not had_edition and not added:
        store["editions"]=[x for x in store["editions"] if x.get("date")!=date_id]
    checked_at=dt.datetime.now(TZ).astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    previous_private_status=store.get("privateJobStatus", {})
    private_job_status=dict(PRIVATE_JOB_STATUS)
    private_job_status["checkedAt"]=checked_at
    private_job_changed=any(previous_private_status.get(k)!=private_job_status.get(k) for k in ("status", "activeJobs", "source"))
    private_job_status["changed"]=private_job_changed
    store["privateJobStatus"]=private_job_status
    changed=bool(added) or job_changed or bool(archive_added) or private_job_changed or bool(enriched_existing) or bool(migrated_placeholders) or bool(title_backfill_attempts)
    job_status["checkedAt"]=checked_at
    successful_feeds=sum(1 for x in feed_status if x["status"]=="ok")
    store["collectorStatus"]={
        "checkedAt": checked_at,
        "intervalMinutes": 15,
        "status": "ok" if successful_feeds==len(FEEDS) and job_status["status"]=="ok" and private_job_status.get("status") in ("ok", "no-current-listings") else "warning",
        "feeds": feed_status,
        "feedSuccess": successful_feeds,
        "feedTotal": len(FEEDS),
        "jobs": job_status,
        "privateJobs": private_job_status,
        "privateJobsChanged": private_job_changed,
        "newRssStories": len(added),
        "existingStoriesEnriched": enriched_existing,
        "legacyPlaceholdersRemoved": migrated_placeholders,
        "titleBackfillAttempts": title_backfill_attempts,
        "archiveHeadlinesAdded": archive_added,
        "jobsChanged": job_changed,
        "result": "published" if changed else "checked-no-new-content"
    }
    if changed:
        store["updatedAt"]=checked_at
        print(f"Live collector published: {len(added)} new RSS stories; {archive_added} Parliament archive headlines; Teletalk changed={job_changed}.")
        print(f"Current day {date_id}; updatedAt={store['updatedAt']}")
    else:
        print(f"No new content on {date_id}; collector heartbeat will still be published.")
    store["note"] = "Historical archives use up to 30 linked newspaper clippings per month from the Bangladesh Parliament Library e-Clipping service for 2025 and 2026; these are selected linked headlines, not full-text newspaper reproductions. Curated exam-focused Current Affairs are maintained separately in data/current_affairs.json, with Bangladesh and International categories and related MCQs in Quiz Center. The live RSS/Teletalk collector runs on an approximate 15-minute GitHub Actions schedule."
    # Always publish a heartbeat so a quiet news cycle is distinguishable from a stopped collector.
    STORE.write_text(json.dumps(store,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Collector check completed at {checked_at}; RSS feeds OK: {successful_feeds}/{len(FEEDS)}; Teletalk: {job_status['status']}.")

    # Treat a total upstream outage as a failed attempt so the workflow-level
    # retry can try again. Partial outages remain publishable with a warning.
    if successful_feeds == 0 and job_status.get("status") != "ok":
        print("All news feeds and the official jobs source are unavailable; requesting a workflow retry.", file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
