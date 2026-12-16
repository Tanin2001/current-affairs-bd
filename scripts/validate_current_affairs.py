#!/usr/bin/env python3
"""Validate the curated Current Affairs data and its linked MCQs."""
import json
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "data" / "current_affairs.json"
items = json.loads(path.read_text(encoding="utf-8"))
if not isinstance(items, list):
    raise SystemExit("current_affairs.json must contain a JSON array")

seen = set()
for i, item in enumerate(items, 1):
    for key in ("id", "eventDate", "category_bn", "title_bn", "details_bn", "why_bn", "source_url"):
        if not item.get(key):
            raise SystemExit(f"item {i}: missing required field {key}")
    if item["id"] in seen:
        raise SystemExit(f"item {i}: duplicate id {item['id']}")
    seen.add(item["id"])
    if not item["source_url"].startswith("https://"):
        raise SystemExit(f"item {i}: source_url must be HTTPS")
    questions = item.get("mcqs", [])
    if not questions:
        raise SystemExit(f"item {i}: at least one linked MCQ is required")
    for j, q in enumerate(questions, 1):
        for key in ("q_bn", "opts_bn", "ans", "exp_bn", "source", "url"):
            if key not in q or q[key] in (None, ""):
                raise SystemExit(f"item {i} MCQ {j}: missing {key}")
        if len(q["opts_bn"]) != 4 or not isinstance(q["ans"], int) or not 0 <= q["ans"] < 4:
            raise SystemExit(f"item {i} MCQ {j}: expected four options and a valid answer index")
        if not q["url"].startswith("https://"):
            raise SystemExit(f"item {i} MCQ {j}: source URL must be HTTPS")
print(f"Validated {len(items)} Current Affairs entries and {sum(len(x['mcqs']) for x in items)} MCQs.")
