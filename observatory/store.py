"""The data store: a versioned JSON file in the repository.

Every advert keeps a stable ID (HJO-YYYY-NNNNN) from the day it is first
seen. Adverts are never deleted: once the closing date passes they are
marked closed, which is what makes trend analysis possible.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .normalise import dedupe_key

# Working data lives only on the runner during a build; it is never committed.
DATA = Path(__file__).resolve().parent.parent / "build_data"
JOBS_FILE = DATA / "jobs.json"
HEALTH_FILE = DATA / "source_health.json"
RUNS_FILE = DATA / "runs.jsonl"

UPDATE_FIELDS = ("title", "reference", "posts", "posts_stated", "department", "province",
                 "centre", "group", "group_label", "salary_text", "salary_min", "salary_max",
                 "employment_type", "requirements", "closing_date", "strict")


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False), encoding="utf-8")
    tmp.replace(path)


def load_store() -> dict:
    return load_json(JOBS_FILE, {"version": 1, "seq": {}, "jobs": []})


def merge(store: dict, records: list[dict], today: dt.date) -> dict:
    """Merge collected records into the store. Returns counts."""
    by_key = {j["key"]: j for j in store["jobs"]}
    added = updated = 0
    for rec in records:
        key = dedupe_key(rec["province"], rec.get("reference", ""), rec["title"],
                         rec.get("centre", ""), rec.get("closing_date") or "")
        link = {"source": rec["source"], "label": rec["source_label"], "url": rec["advert_url"]}
        job = by_key.get(key)
        if job is None:
            job = {"id": "HJO-" + key[:10].upper(), "key": key, "first_seen": today.isoformat(),
                   "sources": [], "links": []}
            store["jobs"].append(job)
            by_key[key] = job
            added += 1
        else:
            updated += 1
        for f in UPDATE_FIELDS:
            if rec.get(f) not in (None, "") or f not in job:
                job[f] = rec.get(f)
        job["apply_url"] = job.get("apply_url") or rec.get("apply_url", "")
        job["last_seen"] = today.isoformat()
        if rec["source"] not in job["sources"]:
            job["sources"].append(rec["source"])
        if not any(l["url"] == link["url"] for l in job["links"]):
            job["links"].append(link)
    refresh_status(store, today)
    return {"added": added, "updated": updated}


def refresh_status(store: dict, today: dt.date) -> None:
    from .taxonomy import classify, classify_strict, occupation  # re-screen with current rules
    for j in store["jobs"]:
        if j.get("strict"):
            group, label = classify_strict(j.get("title", ""), j.get("requirements", ""))
        else:
            group, label = classify(j.get("title", ""), j.get("department", ""), j.get("centre", ""))
        if not group:
            j["status"] = "excluded"
            continue
        j["group"], j["group_label"] = group, label
        j["occupation"], j["occupation_label"] = occupation(j.get("title", ""))
        if j.get("closing_date"):
            j["status"] = "active" if j["closing_date"] >= today.isoformat() else "closed"
        else:
            last = dt.date.fromisoformat(j["last_seen"])
            j["status"] = "active" if (today - last).days <= 14 else "closed"


def record_health(source: str, ok: bool, count: int, meta: dict, error: str, now: dt.datetime) -> dict:
    health = load_json(HEALTH_FILE, {})
    h = health.get(source, {})
    h["last_attempt"] = now.isoformat(timespec="minutes")
    if ok:
        h["last_success"] = h["last_attempt"]
        h["last_count"] = count
        h["error"] = ""
        h["meta"] = meta
    else:
        h["error"] = error[:500]
    health[source] = h
    save_json(HEALTH_FILE, health)
    return health


def append_run(entry: dict) -> None:
    RUNS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RUNS_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
