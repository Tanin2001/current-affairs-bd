#!/usr/bin/env python3
"""Validate curated bilingual Current Affairs and linked Quiz Center MCQs."""
import json
import re
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "data" / "current_affairs.json"
items = json.loads(path.read_text(encoding="utf-8"))
if not isinstance(items, list):
    raise SystemExit("current_affairs.json must contain a JSON array")

allowed_categories = {
    "Bangladesh Affairs": "বাংলাদেশ বিষয়াবলি",
    "International Affairs": "আন্তর্জাতিক বিষয়াবলি",
}
seen_ids = set()
seen_events = set()
total_mcqs = 0

def require_https(url, label):
    if not isinstance(url, str) or not url.startswith("https://"):
        raise SystemExit(f"{label}: source URL must be HTTPS")

def normalized(value):
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()

for i, item in enumerate(items, 1):
    label = f"item {i}"
    required = (
        "id", "date", "eventDate", "category_bn", "category_en",
        "title_bn", "title_en", "details_bn", "details_en",
        "why_bn", "source_url", "source_name",
    )
    for key in required:
        if not item.get(key):
            raise SystemExit(f"{label}: missing required field {key}")
    if item["id"] in seen_ids:
        raise SystemExit(f"{label}: duplicate id {item['id']}")
    seen_ids.add(item["id"])

    if item["category_en"] not in allowed_categories:
        raise SystemExit(f"{label}: category must be Bangladesh Affairs or International Affairs")
    if item["category_bn"] != allowed_categories[item["category_en"]]:
        raise SystemExit(f"{label}: Bangla and English categories do not match")

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["date"]):
        raise SystemExit(f"{label}: date must use YYYY-MM-DD")
    event_key = (item["date"], normalized(item["title_en"]))
    if event_key in seen_events:
        raise SystemExit(f"{label}: duplicate event title/date")
    seen_events.add(event_key)
    if item.get("publishedDate") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["publishedDate"]):
        raise SystemExit(f"{label}: publishedDate must use YYYY-MM-DD")

    require_https(item["source_url"], label)
    questions = item.get("mcqs", [])
    if not questions:
        raise SystemExit(f"{label}: at least one linked MCQ is required")
    for j, q in enumerate(questions, 1):
        qlabel = f"{label} MCQ {j}"
        for key in ("q_bn", "q_en", "opts_bn", "opts_en", "ans", "exp_bn", "exp_en", "src", "url", "date"):
            if key not in q or q[key] in (None, ""):
                raise SystemExit(f"{qlabel}: missing {key}")
        if len(q["opts_bn"]) != 4 or len(q["opts_en"]) != 4:
            raise SystemExit(f"{qlabel}: expected four options in both languages")
        if not isinstance(q["ans"], int) or not 0 <= q["ans"] < 4:
            raise SystemExit(f"{qlabel}: invalid answer index")
        require_https(q["url"], qlabel)
        total_mcqs += 1

print(f"Validated {len(items)} curated affairs, {total_mcqs} bilingual MCQs, and exactly two allowed top-level categories.")
