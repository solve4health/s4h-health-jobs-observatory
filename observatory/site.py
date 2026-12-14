"""Builds the static site (site/) from the data store."""
from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
import statistics
from collections import Counter, defaultdict
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

from . import config
from .sources import PLANNED, REGISTRY
from .store import HEALTH_FILE, load_json, load_store
from .taxonomy import OCCUPATIONS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"

PUBLIC_FIELDS = ("id", "title", "group", "group_label", "occupation", "occupation_label", "department", "province", "centre",
                 "posts", "posts_stated", "salary_min", "salary_max", "salary_text",
                 "employment_type", "reference", "closing_date", "first_seen", "last_seen",
                 "requirements", "links", "apply_url", "status")
CSV_FIELDS = ("id", "status", "title", "group_label", "occupation_label", "department", "province", "centre", "posts",
              "salary_min", "salary_max", "employment_type", "reference", "closing_date",
              "first_seen", "last_seen", "advert_url")


def public(job: dict) -> dict:
    return {k: job.get(k) for k in PUBLIC_FIELDS}


def insights(jobs: list[dict], active: list[dict], today: dt.date) -> dict:
    g_posts, g_label, p_posts = Counter(), {}, Counter()
    sal = defaultdict(list)
    for j in active:
        g_posts[j["group"]] += j.get("posts") or 1
        g_label[j["group"]] = j["group_label"]
        p_posts[j["province"]] += j.get("posts") or 1
        if j.get("salary_min"):
            sal[j["group"]].append(j["salary_min"])
    # New adverts per ISO week (Monday), last 16 weeks.
    start = today - dt.timedelta(days=today.weekday()) - dt.timedelta(weeks=15)
    weeks = [(start + dt.timedelta(weeks=i)) for i in range(16)]
    counts = Counter()
    for j in jobs:
        d = dt.date.fromisoformat(j["first_seen"])
        monday = d - dt.timedelta(days=d.weekday())
        counts[monday] += 1
    return {
        "by_group": [[g_label[g], n] for g, n in g_posts.most_common()],
        "by_province": [[p, n] for p, n in p_posts.most_common()],
        "median_salary": sorted(([g_label[g], int(statistics.median(v))] for g, v in sal.items() if len(v) >= 3),
                                key=lambda r: -r[1]),
        "weekly": [[w.isoformat(), counts.get(w, 0)] for w in weeks],
    }


def source_rows(now: dt.datetime) -> tuple[list[dict], bool]:
    health = load_json(HEALTH_FILE, {})
    rows, any_stale = [], False
    for sid, s in REGISTRY.items():
        h = health.get(sid, {})
        last = h.get("last_success")
        stale = True
        if last:
            age = now - dt.datetime.fromisoformat(last)
            stale = age.days > config.STALE_AFTER_DAYS.get(sid, 3)
        any_stale = any_stale or stale
        rows.append({"name": s["name"], "url": s["url"], "coverage": s["coverage"],
                     "last_success": (last or "").replace("T", " "), "stale": stale})
    return rows, any_stale


def build(today: dt.date | None = None, now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.utcnow() + dt.timedelta(hours=config.TIMEZONE_OFFSET_HOURS)
    today = today or now.date()
    store = load_store()
    jobs = store["jobs"]
    active = [j for j in jobs if j.get("status") == "active"]
    active.sort(key=lambda j: j.get("closing_date") or "9999")
    rows, any_stale = source_rows(now)

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "site_static", OUT)

    repo_url = f"https://github.com/{config.REPO}" if config.REPO else ""
    payload = {
        "today": today.isoformat(),
        "lab_id": config.LAB_ID,
        "jobs": [public(j) for j in active],
        "sources": rows,
        "planned": [name for name, _ in PLANNED],
        "occupations": [[oid, label] for oid, label, _ in OCCUPATIONS],
        "any_stale": any_stale,
        "stale_note": "some sources need checking" if any_stale else "all sources current",
        "report_url": (repo_url + "/issues/new?template=report-vacancy.yml") if repo_url else "#about",
        "contact": config.CONTACT_EMAIL,
    }
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8").replace("__PAYLOAD__", data)
    (OUT / "index.html").write_text(html, encoding="utf-8")

    write_feed(active, now)
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    if config.CNAME:
        (OUT / "CNAME").write_text(config.CNAME + "\n")
    return {"active": len(active), "all": len(jobs), "any_stale": any_stale}


def write_feed(active: list[dict], now: dt.datetime) -> None:
    base = config.SITE_URL or ""
    items = sorted(active, key=lambda j: j["first_seen"], reverse=True)[:60]
    parts = []
    for j in items:
        link = f"{base}/#{j['id']}" if base else (j.get("links") or [{}])[0].get("url", "")
        pub = dt.datetime.fromisoformat(j["first_seen"] + "T06:00:00").replace(tzinfo=dt.timezone(dt.timedelta(hours=2)))
        desc = f"{j.get('centre') or ''} · {j['department']} · {j['province']}. Closes {j.get('closing_date') or 'not stated'}."
        parts.append(f"<item><title>{escape(j['title'])}</title><link>{escape(link)}</link>"
                     f"<guid isPermaLink=\"false\">{j['id']}</guid><pubDate>{format_datetime(pub)}</pubDate>"
                     f"<category>{escape(j['group_label'])}</category><description>{escape(desc)}</description></item>")
    feed = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?><rss version=\"2.0\"><channel>"
            f"<title>{escape(config.SITE_NAME)}</title><link>{escape(base or 'https://github.com/' + config.REPO)}</link>"
            "<description>New public sector health vacancies in South Africa</description>"
            f"<lastBuildDate>{format_datetime(now.replace(tzinfo=dt.timezone(dt.timedelta(hours=2))))}</lastBuildDate>"
            + "".join(parts) + "</channel></rss>")
    (OUT / "feed.xml").write_text(feed, encoding="utf-8")
