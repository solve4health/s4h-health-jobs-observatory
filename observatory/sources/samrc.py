"""South African Medical Research Council: positions on Breezy HR
(samrc.breezy.hr/json), with requirements on each position page."""
from __future__ import annotations

from bs4 import BeautifulSoup

from .common import record, section

SOURCE_ID = "samrc"
JSON_URL = "https://samrc.breezy.hr/json"
ORG = "South African Medical Research Council (SAMRC)"


def collect(session) -> tuple[list[dict], dict]:
    r = session.get(JSON_URL, timeout=60)
    r.raise_for_status()
    items = r.json() or []
    recs = []
    for it in items:
        url = it.get("url", "")
        text = ""
        try:
            d = session.get(url, timeout=60)
            if d.ok:
                text = BeautifulSoup(d.text, "html.parser").get_text("\n")
        except Exception:
            pass
        req = section(text, r"(?:minimum |core )?requirements|qualifications?") or text[:2000]
        loc = (it.get("location") or {}).get("name", "") if isinstance(it.get("location"), dict) else ""
        rec = record(SOURCE_ID, "SAMRC careers (Breezy HR)", ORG, it.get("name", ""), req, "",
                     url, url, it.get("friendly_id", ""), loc)
        if rec:
            recs.append(rec)
    return recs, {"positions": len(items), "health_posts": len(recs)}
