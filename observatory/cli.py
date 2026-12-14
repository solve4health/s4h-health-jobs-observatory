"""Command line: python -m observatory [collect|build|run|status]

collect  read every source, merge into data/jobs.json, record source health
build    regenerate site/ from the data
run      collect then build (what the daily workflow does)
status   print source health; exit code 2 if any source failed today
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import traceback

import requests

from . import config, site
from .sources import REGISTRY
from .store import (HEALTH_FILE, append_run, load_json, load_store, merge,
                    record_health, refresh_status, save_json, JOBS_FILE)

UA = ("S4H-Health-Jobs-Observatory/1.0 (+https://github.com/{repo}; public interest job listings; "
      "contact via repository issues)")


def now_sast() -> dt.datetime:
    return dt.datetime.utcnow().replace(microsecond=0) + dt.timedelta(hours=config.TIMEZONE_OFFSET_HOURS)


def session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = UA.format(repo=config.REPO or "solve4health")
    return s


def collect(only: list[str] | None = None) -> dict:
    now = now_sast()
    today = now.date()
    store = load_store()
    sess = session()
    summary = {"at": now.isoformat(), "sources": {}}
    for sid, spec in REGISTRY.items():
        if only and sid not in only:
            continue
        try:
            records, meta = spec["module"].collect(sess)
            if not records and not spec.get("allow_empty"):
                raise RuntimeError(f"no health posts parsed ({json.dumps(meta)[:300]})")
            counts = merge(store, records, today)
            record_health(sid, True, len(records), meta, "", now)
            summary["sources"][sid] = {"ok": True, "records": len(records), **counts, "meta": meta}
        except Exception as e:  # one failing source must not stop the others
            err = f"{type(e).__name__}: {e}"
            record_health(sid, False, 0, {}, err, now)
            summary["sources"][sid] = {"ok": False, "error": err}
            traceback.print_exc()
    refresh_status(store, today)
    save_json(JOBS_FILE, store)
    append_run(summary)
    return summary


def status() -> int:
    health = load_json(HEALTH_FILE, {})
    today = now_sast().date().isoformat()
    failed = []
    for sid in REGISTRY:
        h = health.get(sid, {})
        ok_today = (h.get("last_success") or "").startswith(today)
        print(f"{sid:10} last success {h.get('last_success','never'):17} count {h.get('last_count','-'):>5}  "
              f"{'OK' if ok_today else 'FAILED: ' + (h.get('error') or 'not run today')}")
        if not ok_today:
            failed.append(sid)
    return 2 if failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="observatory")
    ap.add_argument("command", choices=["collect", "build", "run", "status", "pull", "push"])
    ap.add_argument("--only", nargs="*", help="limit collection to these source ids")
    a = ap.parse_args(argv)
    if a.command in ("pull", "push"):
        from . import remote
        print(remote.pull() if a.command == "pull" else remote.push())
        return 0
    if a.command in ("collect", "run"):
        s = collect(a.only)
        print(json.dumps(s, indent=1, default=str)[:4000])
    if a.command in ("build", "run"):
        print(site.build())
    if a.command == "status":
        return status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
