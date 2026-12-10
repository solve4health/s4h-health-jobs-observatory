"""Parsing helpers: salaries, dates, post counts, employment type, cleaning."""
from __future__ import annotations

import datetime as dt
import hashlib
import re

PROVINCES = {
    "EASTERN CAPE": "Eastern Cape", "FREE STATE": "Free State", "GAUTENG": "Gauteng",
    "KWAZULU NATAL": "KwaZulu-Natal", "KWAZULU-NATAL": "KwaZulu-Natal",
    "LIMPOPO": "Limpopo", "MPUMALANGA": "Mpumalanga", "NORTHERN CAPE": "Northern Cape",
    "NORTH WEST": "North West", "WESTERN CAPE": "Western Cape",
}

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}

_AMOUNT = re.compile(r"R\s?(\d{1,3}(?:[   ]\d{3})+|\d{4,})(?:[.,]\d{2})?")


def squash(text: str) -> str:
    """Collapse whitespace only."""
    return " ".join((text or "").replace("\u00a0", " ").split())


def clean(text: str) -> str:
    """Collapse whitespace and trim separator punctuation at the ends."""
    return squash(text).strip(" :;,-")


def salaries(text: str) -> tuple[int | None, int | None]:
    """Lowest and highest rand amounts that look like annual salaries."""
    vals = []
    for m in _AMOUNT.finditer(text or ""):
        v = int(re.sub(r"\D", "", m.group(1)))
        if 50_000 <= v <= 5_000_000:  # ignore fees, phone numbers, monthly stipends
            vals.append(v)
    if not vals:
        return None, None
    return min(vals), max(vals)


def parse_date(text: str, today: dt.date | None = None) -> dt.date | None:
    text = clean(text)
    m = re.search(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", text)
    if m:
        y, mo, d = map(int, m.groups())
        return _safe(y, mo, d)
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
    if m:
        d, mo, y = map(int, m.groups())
        return _safe(y, mo, d)
    m = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+([A-Za-z]+)\s*,?\s*(\d{4})", text)
    if m and m.group(2).lower() in MONTHS:
        return _safe(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    return None


def _safe(y: int, mo: int, d: int) -> dt.date | None:
    try:
        return dt.date(y, mo, d)
    except ValueError:
        return None


def post_count(text: str) -> int | None:
    m = re.search(r"\(\s*x\s*0?(\d+)\s*posts?\s*\)", text or "", re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"number of posts\s*:?\s*(\d+)", text or "", re.I)
    return int(m.group(1)) if m else None


def employment_type(text: str) -> str:
    t = (text or "").lower()
    if "sessional" in t:
        return "Sessional"
    if "community service" in t:
        return "Community service"
    if re.search(r"contract|fixed[- ]term|\d+[- ]months?", t):
        return "Contract"
    if "permanent" in t:
        return "Permanent"
    return "Not stated"


def reference(text: str) -> str:
    m = re.search(r"REF(?:ERENCE)?\.?\s*(?:NO|NUMBER)?\.?\s*:?\s*([A-Z0-9][A-Z0-9/\-_. ]{2,60}?)(?=\s*\(|\s*$|\s{2,}|\s+[A-Z][a-z])",
                  text or "", re.I)
    return clean(m.group(1)) if m else ""


def strip_title(text: str) -> str:
    """Remove the reference number and post count from a post heading."""
    t = re.split(r"\bREF(?:ERENCE)?\.?\s*(?:NO|NUMBER)?\b", text or "", flags=re.I)[0]
    t = re.sub(r"\(\s*x\s*\d+\s*posts?\s*\)", "", t, flags=re.I)
    t = clean(t).rstrip(",")
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        t = smart_title(t)
    else:
        # Mixed headings: title-case only the shouted words.
        t = " ".join(smart_title(w) if (len(re.sub(r"[^A-Za-z]", "", w)) >= 4 and w.isupper()
                                         and re.sub(r"[^A-Za-z]", "", w) not in KEEP_UPPER)
                     else w.lower() if (i > 0 and w.isupper() and w.lower() in SMALL) else w
                     for i, w in enumerate(t.split()))
    return t


KEEP_UPPER = {"CEO", "EMS", "PHC", "HIV", "TB", "ICU", "MDR", "EHP", "HR", "IT", "ASD", "OSD", "HPCSA",
              "SANC", "ECD", "ENT", "MFOS", "OHS", "IPC", "CNP", "ART", "EEG", "ECG", "MRI", "CT",
              "II", "III", "IV", "PN", "SMS", "NHLS", "DDG", "PHC", "OT", "MO"}
SMALL = {"and", "of", "in", "to", "for", "the", "on", "at", "with", "or", "a"}


def smart_title(text: str) -> str:
    out = []
    for i, w in enumerate(text.split()):
        core = re.sub(r"[^A-Za-z]", "", w)
        if core.upper() in KEEP_UPPER or re.search(r"\d", w):
            out.append(w)
            continue
        low = w.lower()
        if i > 0 and core.lower() in SMALL and not w.startswith("("):
            out.append(low)
            continue
        out.append(re.sub(r"[a-z]", lambda m: m.group(0).upper(), low, count=1))
    return " ".join(out)


def dedupe_key(province: str, ref: str, title: str, centre: str, closing: str) -> str:
    ref_n = re.sub(r"[^a-z0-9]", "", (ref or "").lower())
    if len(ref_n) >= 4:
        base = f"{province}|ref|{ref_n}"
    else:
        base = "|".join([province, re.sub(r"[^a-z0-9]", "", title.lower()),
                         re.sub(r"[^a-z0-9]", "", (centre or "").lower())[:40], closing or ""])
    return hashlib.sha1(base.encode()).hexdigest()[:16]
