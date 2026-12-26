#!/usr/bin/env python3
"""Priority-only publisher for Current Affairs source leads and job circulars.

This mode deliberately does not touch RSS editions, Home top headlines, archive
roll-ups, or digest content. It updates only the Current Affairs watch feed and
the jobs collection inside data/store.json.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "store.json"
WATCH = ROOT / "data" / "current_affairs_watch.json"
STATUS = ROOT / "data" / "priority_status.json"
TZ = ZoneInfo("Asia/Dhaka")

import sys
sys.path.insert(0, str(ROOT / "scripts"))
import live_collector as collector


def is_current_job_record(item: dict, today=None) -> bool:
    """Keep only job cards with a parseable, non-expired application deadline."""
    today = today or dt.datetime.now(TZ).date()
    end = item.get("end")
    if not end:
        return False
    try:
        return dt.date.fromisoformat(str(end)[:10]) >= today
    except Exception:
        return False


def main() -> int:
    store = json.loads(STORE.read_text(encoding="utf-8"))
    store.setdefault("jobs", [])

    group = next((g for g in store["jobs"] if g.get("id") == "teletalk-live-circulars"), None)
    # Remove stale/undated JagoJobs cards even when the source is down;
    # preserve other last-known-good government/private records.
    original_items = list((group or {}).get("items", []))
    retained_items = [
        x for x in original_items
        if isinstance(x, dict)
        and is_current_job_record(x)
        and not (x.get("source") == "JagoJobs public listing" and not collector.is_valid_jagojobs_job_record(x))
    ]
    pruned_stale_private = len(retained_items) != len(original_items)
    if group is not None and pruned_stale_private:
        group["items"] = retained_items
    previous_items = {
        x.get("id"): x for x in retained_items
        if isinstance(x, dict) and x.get("id")
    }

    fresh_jobs = collector.collect_jobs()
    job_changed = pruned_stale_private
    if fresh_jobs is not None:
        if group is None:
            group = {"id": "teletalk-live-circulars", "items": []}
            store["jobs"].append(group)
        merged = dict(previous_items)
        incoming_ids = set()
        for item in fresh_jobs:
            ident = item.get("id")
            if not ident:
                continue
            old = previous_items.get(ident, {})
            item["added"] = old.get("added", item.get("added") or dt.datetime.now(TZ).date().isoformat())
            merged[ident] = item
            incoming_ids.add(ident)
        for ident, old in merged.items():
            if ident not in incoming_ids and old.get("status") in ("open", "live"):
                old["status"] = "not-listed"
        new_items = list(merged.values())
        job_changed = job_changed or json.dumps(new_items, ensure_ascii=False, sort_keys=True) != json.dumps((group or {}).get("items", []), ensure_ascii=False, sort_keys=True)
        group["items"] = new_items
        group["checked"] = dt.datetime.now(TZ).date().isoformat()
        group["source"] = collector.TELETALK_STATUS.get("source", "Alljobs by Teletalk")
        group["lastStatus"] = collector.TELETALK_STATUS.get("status", "unknown")

    watch = {}
    if WATCH.exists():
        try:
            watch = json.loads(WATCH.read_text(encoding="utf-8"))
        except Exception:
            watch = {}

    checked_at = dt.datetime.now(TZ).isoformat(timespec="seconds")
    all_jobs = (group or {}).get("items", [])
    today = dt.datetime.now(TZ).date()
    def is_open(item):
        if item.get("status") not in (None, "open", "live"):
            return False
        end = item.get("end")
        # Private listings require an explicit source-reported deadline.
        if item.get("sector") == "private" and not end:
            return False
        if not end:
            return True
        try:
            return dt.date.fromisoformat(str(end)[:10]) >= today
        except Exception:
            return False

    government_count = sum(1 for x in all_jobs if (x.get("sector") or "government") == "government" and is_open(x))
    private_count = sum(1 for x in all_jobs if x.get("sector") == "private" and is_open(x))
    previous_private_status = store.get("privateJobStatus", {})
    private_status = dict(collector.PRIVATE_JOB_STATUS)
    private_status["activeJobs"] = private_count
    private_status["checkedAt"] = checked_at
    private_status["changed"] = any(previous_private_status.get(k) != private_status.get(k) for k in ("status", "activeJobs", "source"))
    store["privateJobStatus"] = private_status
    priority_status = {
        "checkedAt": checked_at,
        "mode": "priority-only",
        "currentAffairs": {
            "status": watch.get("status", "unknown"),
            "items": len(watch.get("items", [])),
            "newItems": watch.get("newItems", 0),
            "feedSuccess": watch.get("feedSuccess", 0),
            "feedTotal": watch.get("feedTotal", 0),
            "latestSourceDate": max((x.get("date", "") for x in watch.get("items", []) if x.get("date")), default=""),
        },
        "jobs": {
            **collector.TELETALK_STATUS,
            "governmentOpen": government_count,
            "privateOpen": private_count,
            "changed": job_changed,
        },
        "result": "published" if fresh_jobs is not None else "partial-source-check",
        "note": "Priority-only update: Current Affairs publisher leads and official job listings. General RSS/Home headlines and archive editions were not modified.",
    }
    store["priorityRefreshStatus"] = priority_status
    store["updatedAt"] = checked_at
    STORE.write_text(json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    STATUS.write_text(json.dumps(priority_status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "mode": "priority-only",
        "currentAffairsLeads": priority_status["currentAffairs"]["items"],
        "currentAffairsNewLeads": priority_status["currentAffairs"]["newItems"],
        "healthyAffairsFeeds": f'{priority_status["currentAffairs"]["feedSuccess"]}/{priority_status["currentAffairs"]["feedTotal"]}',
        "governmentOpen": government_count,
        "privateOpen": private_count,
        "jobsSourceStatus": collector.TELETALK_STATUS.get("status"),
        "jobsChanged": job_changed,
    }, ensure_ascii=False))
    # Source failures remain visible in priorityRefreshStatus but don't discard the
    # last known good jobs or prevent the other data source from publishing.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
