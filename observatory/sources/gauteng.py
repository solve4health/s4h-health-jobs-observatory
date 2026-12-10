"""Gauteng Provincial Government Professional Job Centre (jobs.gauteng.gov.za).

The All Jobs page lists every open post in one table (Position, Department,
Location, Package, Closing). Each post has a detail page with the reference
number and number of posts.
"""
from __future__ import annotations

import re
import time

from bs4 import BeautifulSoup

from ..normalise import (clean, employment_type, parse_date, post_count,
                         salaries, strip_title)
from ..taxonomy import classify

SOURCE_ID = "gauteng"
BASE = "https://jobs.gauteng.gov.za/Public/"
LIST_URL = BASE + "Jobs.aspx"


def parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", id="tblJobs") or soup.find("table")
    rows = []
    if not table:
        return rows
    for tr in table.find_all("tr"):
        tds = tr.find_all("td")
        a = tr.find("a", href=re.compile(r"ViewJob", re.I))
        if len(tds) < 5 or not a:
            continue
        rows.append({
            "title": clean(tds[0].get_text(" ")),
            "department": clean(tds[1].get_text(" ")),
            "centre": clean(tds[2].get_text(" ")) if len(tds) >= 6 else "",
            "package": clean(tds[-3].get_text(" ")),
            "closing": clean(tds[-2].get_text(" ")),
            "url": BASE + a["href"].lstrip("/").replace("Public/", ""),
        })
    return rows


def parse_detail(html: str) -> dict:
    text = BeautifulSoup(html, "html.parser").get_text("\n")
    lines = [clean(x) for x in text.splitlines() if clean(x)]
    out = {}
    for i, line in enumerate(lines):
        key = line.rstrip(" :").lower()
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if key == "reference number":
            out["reference"] = nxt
        elif key == "number of posts":
            out["posts"] = nxt
        elif key == "requirements":
            out["requirements"] = nxt
        elif key == "directorate":
            out["directorate"] = nxt
    return out


def collect(session, fetch_details: bool = True, delay: float = 0.4) -> tuple[list[dict], dict]:
    r = session.get(LIST_URL, timeout=60)
    r.raise_for_status()
    rows = parse_list(r.text)
    records = []
    for row in rows:
        group, label = classify(row["title"], row["department"], row["centre"])
        if not group:
            continue
        detail = {}
        if fetch_details:
            try:
                d = session.get(row["url"], timeout=60)
                if d.ok:
                    detail = parse_detail(d.text)
            except Exception:
                detail = {}
            time.sleep(delay)
        n = None
        if detail.get("posts", "").isdigit():
            n = int(detail["posts"])
        n = n or post_count(row["title"])
        smin, smax = salaries(row["package"])
        closing = parse_date(row["closing"])
        records.append({
            "source": SOURCE_ID,
            "source_label": "Gauteng Professional Job Centre",
            "post_number": "",
            "title": strip_title(row["title"]),
            "reference": detail.get("reference", ""),
            "posts": n or 1,
            "posts_stated": n is not None,
            "department": "Gauteng " + row["department"] if not row["department"].lower().startswith("gauteng") else row["department"],
            "province": "Gauteng",
            "centre": row["centre"],
            "group": group,
            "group_label": label,
            "salary_text": row["package"][:300],
            "salary_min": smin,
            "salary_max": smax,
            "employment_type": employment_type(row["title"] + " " + row["package"]),
            "requirements": detail.get("requirements", "")[:900],
            "closing_date": closing.isoformat() if closing else None,
            "advert_url": row["url"],
            "apply_url": "https://jobs.gauteng.gov.za",
        })
    return records, {"rows_listed": len(rows), "health_posts": len(records)}
