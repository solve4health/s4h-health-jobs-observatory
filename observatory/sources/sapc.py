"""South African Pharmacy Council vacancies page: adverts are posted inline as
POSITION / REQUIREMENTS / CLOSING DATE blocks (or 'No vacancies.')."""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..normalise import clean
from .common import record, section

SOURCE_ID = "sapc"
LIST_URL = "https://pharmcouncil.co.za/Vacancies"
ORG = "South African Pharmacy Council (SAPC)"


def parse_page(html: str) -> list[dict]:
    text = BeautifulSoup(html, "html.parser").get_text("\n")
    parts = re.split(r"\n\s*POSITION\s*:\s*", text, flags=re.I)[1:]
    out = []
    for part in parts:
        title = clean(part.splitlines()[0])
        close = re.search(r"closing date[^:]*:\s*([^\n]+)", part, re.I)
        out.append({"title": title, "requirements": section(part, r"requirements", r"duties|remuneration|closing|enquir|applications?|position"),
                    "closing": clean(close.group(1)) if close else ""})
    return out


def collect(session) -> tuple[list[dict], dict]:
    r = session.get(LIST_URL, timeout=60)
    r.raise_for_status()
    rows = parse_page(r.text)
    recs = [x for x in (record(SOURCE_ID, "SAPC vacancies", ORG, row["title"], row["requirements"], row["closing"],
                               LIST_URL, LIST_URL, centre="Pretoria") for row in rows) if x]
    return recs, {"rows_listed": len(rows), "health_posts": len(recs)}
