"""NHLS (including NICD) careers page: a table of bulletin PDFs with closing dates.
Each bulletin holds several adverts labelled Business unit, Location, Paygrade,
Reference number and Minimum requirements."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..normalise import clean
from .common import doc_text, record, section

SOURCE_ID = "nhls"
LIST_URL = "https://www.nhls.ac.za/careers/"
LABELS = r"business unit|discipline|location|paygrade|pay grade|reference number|job purpose|key job responsibilities|minimum requirements"


def parse_list(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for tr in soup.find_all("tr"):
        a = tr.find("a", href=re.compile(r"\.pdf$", re.I))
        tds = tr.find_all("td")
        if a and len(tds) >= 3:
            out.append({"bulletin": clean(tds[0].get_text(" ")), "url": a["href"], "closing": clean(tds[-1].get_text(" "))})
    return out


def split_adverts(text: str) -> list[dict]:
    lines = [clean(x) for x in text.splitlines()]
    lines = [x for x in lines if x]
    starts = [i for i, x in enumerate(lines) if re.match(r"business unit\b", x, re.I)]
    out = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        j = i - 1  # title: nearest line above that is not a label or boilerplate
        while j >= 0 and (re.match(LABELS, lines[j], re.I) or len(lines[j]) < 4):
            j -= 1
        block = "\n".join(lines[i:end])
        field = lambda k: (re.search(k + r"\s*:?\s*(.+)", block, re.I) or [None, ""])[1]
        out.append({"title": lines[j] if j >= 0 else "", "location": field(r"location"),
                    "reference": field(r"reference number"), "grade": field(r"pay ?grade"),
                    "requirements": section(block, r"minimum requirements(?: and key competencies)?") or block[-900:],
                    "nicd": "NICD" in block})
    return out


def collect(session) -> tuple[list[dict], dict]:
    r = session.get(LIST_URL, timeout=60)
    r.raise_for_status()
    rows = parse_list(r.text)
    recs, adverts = [], 0
    for row in rows:
        try:
            f = session.get(row["url"], timeout=120)
            text = doc_text(f.content, row["url"]) if f.ok else ""
        except Exception:
            text = ""
        for ad in split_adverts(text):
            adverts += 1
            org = "National Institute for Communicable Diseases (NICD, NHLS)" if ad["nicd"] else "National Health Laboratory Service (NHLS)"
            rec = record(SOURCE_ID, "NHLS careers bulletin", org, ad["title"], ad["requirements"], row["closing"],
                         row["url"], LIST_URL, ad["reference"], ad["location"], package=ad["grade"])
            if rec:
                recs.append(rec)
    return recs, {"bulletins": len(rows), "adverts": adverts, "health_posts": len(recs)}
