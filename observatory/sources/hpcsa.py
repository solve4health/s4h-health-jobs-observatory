"""HPCSA careers: JSON from /api/website/get-careers; each advert is a DOCX or
PDF downloadable from /api/website?filename=..."""
from __future__ import annotations

import datetime as dt
from urllib.parse import quote

from .common import doc_text, record, section

SOURCE_ID = "hpcsa"
BASE = "https://www.hpcsa.co.za"
ORG = "Health Professions Council of South Africa (HPCSA)"


def open_items(items: list[dict], today: dt.date) -> list[dict]:
    seen, out = set(), []
    for it in items:
        close = (it.get("closingDate") or "")[:10]
        key = (it.get("jobTitle") or "").strip().lower()
        if close and close >= today.isoformat() and key not in seen:
            seen.add(key)
            out.append(it)
    return out


def collect(session, today: dt.date | None = None) -> tuple[list[dict], dict]:
    today = today or dt.date.today()
    r = session.get(BASE + "/api/website/get-careers", timeout=60)
    r.raise_for_status()
    items = open_items(r.json(), today)
    recs = []
    for it in items:
        url = BASE + "/api/website?filename=" + quote(it.get("fileName", ""))
        text = ""
        try:
            f = session.get(url, timeout=60)
            if f.ok:
                text = doc_text(f.content, it.get("fileName", ""))
        except Exception:
            pass
        req = section(text, r"(?:minimum )?requirements|qualifications?") or text
        # The API gives dates in UTC at 22:00, i.e. midnight SAST the next day.
        close = dt.datetime.fromisoformat(it["closingDate"][:19]) + dt.timedelta(hours=2)
        rec = record(SOURCE_ID, "HPCSA careers", ORG, it.get("jobTitle", ""), req,
                     close.date().isoformat(), url, "mailto:" + (it.get("applyTo") or "").strip(" ,"),
                     centre=it.get("location", ""))
        if rec:
            recs.append(rec)
    return recs, {"open_adverts": len(items), "health_posts": len(recs)}
