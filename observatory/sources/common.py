"""Shared helpers for health agency, council and university sources."""
from __future__ import annotations

import io
import re
import zipfile

from ..normalise import (clean, employment_type, parse_date, post_count, salaries,
                         strip_title)
from ..taxonomy import classify_strict


def doc_text(data: bytes, name: str = "") -> str:
    """Plain text from a PDF or DOCX advert (empty string if unreadable)."""
    try:
        if data[:4] == b"%PDF" or name.lower().endswith(".pdf"):
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
        if data[:2] == b"PK" or name.lower().endswith(".docx"):
            xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode("utf8", "ignore")
            xml = re.sub(r"</w:p>", "\n", xml)
            return re.sub(r"<[^>]+>", "", xml)
    except Exception:
        return ""
    return ""


def section(text: str, start: str, stops: str = r"duties|responsibilit|key performance|competenc|skills|enquir|closing|note|remuneration|salary") -> str:
    """Text following a heading such as 'Requirements' up to the next heading."""
    m = re.search(start + r"\s*[:\-]?\s*(.+?)(?=\n\s*(?:" + stops + r")\b|\Z)", text, re.I | re.S)
    return clean(m.group(1)) if m else ""


def record(source: str, label: str, org: str, title: str, requirements: str, closing: str,
           url: str, apply_url: str = "", reference: str = "", centre: str = "",
           province: str = "National", package: str = "") -> dict | None:
    """Build a store record, or None if the post fails the health rule."""
    group, glabel = classify_strict(title, requirements)
    if not group:
        return None
    n = post_count(title)
    smin, smax = salaries(package)
    d = parse_date(closing) if closing else None
    return {
        "source": source,
        "source_label": label,
        "post_number": "",
        "title": strip_title(clean(title)),
        "reference": clean(reference)[:80],
        "posts": n or 1,
        "posts_stated": n is not None,
        "department": org,
        "province": province,
        "centre": clean(centre) or org,
        "group": group,
        "group_label": glabel,
        "salary_text": clean(package)[:300],
        "salary_min": smin,
        "salary_max": smax,
        "employment_type": employment_type(title + " " + package),
        "requirements": clean(requirements)[:900],
        "closing_date": d.isoformat() if d else None,
        "advert_url": url,
        "apply_url": apply_url,
        "strict": True,
    }
