"""SAHPRA e-recruitment portal (apply.sahpra.org.za:6006): cards on the home
page, each with a details page giving closing date, reference and qualification."""
from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..normalise import clean
from .common import record

SOURCE_ID = "sahpra"
BASE = "https://apply.sahpra.org.za:6006/"
ORG = "South African Health Products Regulatory Authority (SAHPRA)"


def parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.find_all("a", href=re.compile(r"/Home/Details/")):
        card = a.find_parent(class_="card-body") or a.parent
        h = card.find(["h5", "h4", "h3"]) if card else None
        p = card.find(string=re.compile(r"Closing date", re.I)) if card else None
        if h:
            out.append({"title": clean(h.get_text(" ")), "closing": clean(str(p or "")).split(":", 1)[-1],
                        "url": urljoin(BASE, a["href"])})
    return out


def parse_detail(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    out = {}
    for p in soup.find_all("p"):
        b = p.find("b")
        if not b:
            continue
        key = clean(b.get_text()).lower()
        val = clean(p.get_text(" ").replace(b.get_text(), "", 1)).lstrip(": ").strip()
        if key.startswith("closing"):
            out["closing"] = val
        elif key.startswith("job reference"):
            out["reference"] = val
        elif key.startswith("qualification") or key.startswith("requirement"):
            out["requirements"] = (out.get("requirements", "") + " " + val).strip()
    return out


def collect(session) -> tuple[list[dict], dict]:
    r = session.get(BASE, timeout=60)
    r.raise_for_status()
    rows = parse_list(r.text)
    recs = []
    for row in rows:
        d = {}
        try:
            dr = session.get(row["url"], timeout=60)
            if dr.ok:
                d = parse_detail(dr.text)
        except Exception:
            pass
        rec = record(SOURCE_ID, "SAHPRA careers portal", ORG, row["title"], d.get("requirements", ""),
                     d.get("closing") or row["closing"], row["url"], BASE, d.get("reference", ""), "Pretoria")
        if rec:
            recs.append(rec)
    return recs, {"rows_listed": len(rows), "health_posts": len(recs)}
