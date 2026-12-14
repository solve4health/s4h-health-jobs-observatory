"""Office of Health Standards Compliance vacancies (WordPress): list items with
Vacancy Title, Reference Number and Closing Date; detail pages hold Requirements."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..normalise import clean
from .common import record, section

SOURCE_ID = "ohsc"
LIST_URL = "https://vacancies.ohsc.org.za/"
ORG = "Office of Health Standards Compliance (OHSC)"


def parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.find_all("a", href=re.compile(r"/vacancies/[^/]+/?$")):
        box = a.find_parent(["article", "li", "div"])
        text = clean(box.get_text(" ")) if box else ""
        title = re.search(r"Vacancy Title\s*:\s*(.+?)(?=Reference Number|Closing Date|$)", text)
        ref = re.search(r"Reference Number\s*:\s*(.+?)(?=Closing Date|$)", text)
        close = re.search(r"Closing Date\s*:\s*(\d{1,2} \w+ \d{4})", text)
        t = clean(title.group(1)) if title else clean(a.get_text(" "))
        if t and not any(o["url"] == a["href"] for o in out):
            out.append({"title": t, "reference": clean(ref.group(1)) if ref else "",
                        "closing": close.group(1) if close else "", "url": a["href"]})
    return out


def collect(session) -> tuple[list[dict], dict]:
    r = session.get(LIST_URL, timeout=60)
    r.raise_for_status()
    rows = [x for x in parse_list(r.text) if x["closing"]]
    recs = []
    for row in rows:
        text = ""
        try:
            d = session.get(row["url"], timeout=60)
            if d.ok:
                text = BeautifulSoup(d.text, "html.parser").get_text("\n")
        except Exception:
            pass
        req = section(text, r"requirements")
        sal = section(text, r"salary", r"requirements|duties")
        rec = record(SOURCE_ID, "OHSC vacancies", ORG, row["title"], req, row["closing"], row["url"],
                     row["url"], row["reference"], "Pretoria", package=sal)
        if rec:
            recs.append(rec)
    return recs, {"rows_listed": len(rows), "health_posts": len(recs)}
