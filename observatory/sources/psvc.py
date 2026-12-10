"""DPSA Public Service Vacancy Circular (PSVC).

The circular is published weekly (except over December) as PDFs on gov.za:
one for national departments and one for provincial administrations.
Every annexure names a department; every post starts with "POST nn/nnn :".
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin

from ..normalise import (PROVINCES, clean, squash, employment_type, parse_date,
                         post_count, reference, salaries, strip_title)
from ..taxonomy import classify

SOURCE_ID = "psvc"
INDEX_URLS = [
    "https://www.gov.za/government-jobs-week",
    "https://www.gov.za/af/government-jobs-week",
]
FIELD_RE = re.compile(
    r"^(SALARY|CENTRE|REQUIREMENTS|DUTIES|ENQUIRIES|ENQUIRES|APPLICATIONS?|CLOSING DATE|NOTE|FOR ATTENTION|"
    r"POST LEVEL|COMPONENT|DIRECTORATE)\s*:?\s*(.*)$")
POST_RE = re.compile(r"^POST\s+(\d{1,3}\s*/\s*\d{1,4})\s*:?\s*(.*)$")
ANNEX_RE = re.compile(r"^ANNEXURE\s+[A-Z]{1,3}$")
PROV_RE = re.compile(r"^PROVIN[CI]+AL ADMINISTRATION\s*:?\s*(.+)$")
DEPT_RE = re.compile(r"^(?:DEPARTMENT|OFFICE|NATIONAL|SOUTH AFRICAN|GOVERNMENT|STATISTICS|"
                     r"INDEPENDENT|PUBLIC|CIVILIAN|MILITARY)\b[A-Z ,&()'\-:]*$")
NOISE_RE = re.compile(r"^(?:\d{1,4}|PUBLIC|OTHER POSTS|MANAGEMENT ECHELON|SMS POSTS?)$")


@dataclass
class Post:
    number: str
    heading: str
    department: str
    province: str
    page: int
    fields: dict = field(default_factory=dict)


def discover(session) -> dict:
    """Find this week's circular. Returns {"label", "pdfs": [(kind, url)]}."""
    last_err = None
    for url in INDEX_URLS:
        try:
            r = session.get(url, timeout=60)
            r.raise_for_status()
        except Exception as e:  # try the next mirror
            last_err = e
            continue
        html = r.text
        label = ""
        m = re.search(r"Public Service Vacancy Circular No\.?\s*(\d+)\s*of\s*([0-9]{1,2}\s+\w+\s+\d{4})", html, re.I)
        if m:
            label = f"PSVC {m.group(1)} of {m.group(2)}"
        pdfs = []
        for href in re.findall(r'href="([^"]+\.pdf)"', html, re.I):
            full = urljoin(url, href)
            name = full.rsplit("/", 1)[-1].lower()
            if "z83" in name:
                continue
            kind = "provincial" if "prov" in name else "national" if "national" in name else "complete"
            if (kind, full) not in pdfs:
                pdfs.append((kind, full))
        # Prefer the split PDFs; fall back to the complete circular.
        split = [p for p in pdfs if p[0] in ("national", "provincial")]
        if split or pdfs:
            return {"label": label, "pdfs": split or pdfs[:1]}
    raise RuntimeError(f"PSVC index not reachable: {last_err}")


def pdf_pages(data: bytes) -> list[str]:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return [(p.extract_text() or "") for p in reader.pages]


def parse_pages(pages: list[str], kind: str = "provincial") -> list[Post]:
    """Parse circular text into posts. Text before the first annexure
    (amendments, withdrawals, index) is skipped."""
    posts: list[Post] = []
    province = "National" if kind == "national" else ""
    department = ""
    dept_defaults: dict = {}
    started = False
    cur: Post | None = None
    cur_field = None
    expect_prov_dept = False

    def close():
        nonlocal cur
        if cur:
            for k, v in dept_defaults.items():
                cur.fields.setdefault(k, v)
            posts.append(cur)
        cur = None

    for pno, text in enumerate(pages, start=1):
        for raw in text.splitlines():
            line = squash(raw)
            if not line or NOISE_RE.match(line):
                continue
            if ANNEX_RE.match(line):
                started = True
                close()
                cur_field = None
                expect_prov_dept = True
                if kind == "national":
                    department = ""
                continue
            if not started:
                continue
            pm = PROV_RE.match(line)
            if pm:
                close()
                key = clean(pm.group(1)).upper().replace("-", " ")
                province = PROVINCES.get(key, PROVINCES.get(key.replace(" ", "-"), clean(pm.group(1)).title()))
                department, dept_defaults, cur_field = "", {}, None
                continue
            in_heading = cur is not None and cur_field == "heading"
            if (not in_heading and DEPT_RE.match(line) and line.isupper() and len(line) > 8
                    and not FIELD_RE.match(line)):
                # A new department heading inside an annexure.
                close()
                department = line.title().replace(" And ", " and ").replace(" Of ", " of ")
                dept_defaults, cur_field = {}, None
                expect_prov_dept = False
                continue
            pmatch = POST_RE.match(line)
            if pmatch:
                close()
                cur = Post(number=pmatch.group(1).replace(" ", ""), heading=pmatch.group(2),
                           department=department, province=province, page=pno)
                cur_field = "heading"
                continue
            fm = FIELD_RE.match(line)
            if fm:
                name = fm.group(1).replace("ENQUIRES", "ENQUIRIES").replace("APPLICATION", "APPLICATIONS").replace("APPLICATIONSS", "APPLICATIONS")
                if cur is None:
                    # Department-level defaults (applications, closing date).
                    if name in ("APPLICATIONS", "CLOSING DATE"):
                        dept_defaults[name] = fm.group(2)
                        cur_field = ("dept", name)
                    else:
                        cur_field = None
                    continue
                cur.fields[name] = fm.group(2)
                cur_field = name
                continue
            # Continuation line.
            if cur is not None and cur_field == "heading" and not cur.fields:
                if re.match(r"^(?:Component|Unit|Directorate|Sub-?directorate|Chief Directorate)\s*:", line, re.I):
                    cur.fields.setdefault("COMPONENT", line.split(":", 1)[1])
                    cur_field = "COMPONENT"
                else:
                    cur.heading += " " + line
            elif cur is not None and isinstance(cur_field, str) and cur_field != "heading":
                cur.fields[cur_field] = cur.fields.get(cur_field, "") + " " + line
            elif isinstance(cur_field, tuple):
                dept_defaults[cur_field[1]] = dept_defaults.get(cur_field[1], "") + " " + line
    close()
    return posts


def to_records(posts: list[Post], pdf_url: str, circular: str) -> list[dict]:
    out = []
    for p in posts:
        heading = clean(p.heading)
        title = strip_title(heading)
        f = {k: clean(v) for k, v in p.fields.items()}
        centre = f.get("CENTRE", "")
        group, group_label = classify(title, p.department, centre)
        if not group:
            continue
        smin, smax = salaries(f.get("SALARY", ""))
        closing = parse_date(f.get("CLOSING DATE", ""))
        apply_url = ""
        m = re.search(r"https?://[^\s,;)]+", f.get("APPLICATIONS", ""))
        if m:
            apply_url = m.group(0).rstrip(".")
        out.append({
            "source": SOURCE_ID,
            "source_label": circular or "Public Service Vacancy Circular",
            "post_number": p.number,
            "title": title,
            "reference": reference(heading),
            "posts": post_count(heading) or 1,
            "posts_stated": post_count(heading) is not None,
            "department": p.department or "Not stated",
            "province": p.province or "Not stated",
            "centre": centre[:240],
            "group": group,
            "group_label": group_label,
            "salary_text": f.get("SALARY", "")[:300],
            "salary_min": smin,
            "salary_max": smax,
            "employment_type": employment_type(heading + " " + f.get("SALARY", "") + " " + f.get("NOTE", "")[:300]),
            "requirements": f.get("REQUIREMENTS", "")[:900],
            "closing_date": closing.isoformat() if closing else None,
            "advert_url": f"{pdf_url}#page={p.page}",
            "apply_url": apply_url,
        })
    return out


def collect(session) -> tuple[list[dict], dict]:
    info = discover(session)
    records, meta = [], {"circular": info["label"], "pdfs": []}
    for kind, url in info["pdfs"]:
        r = session.get(url, timeout=180)
        r.raise_for_status()
        pages = pdf_pages(r.content)
        posts = parse_pages(pages, "national" if kind == "national" else "provincial")
        recs = to_records(posts, url, info["label"])
        sections = {}
        for p in posts:
            key = f"{p.province} | {p.department}"
            sec = sections.setdefault(key, {"first_page": p.page, "posts": 0})
            sec["posts"] += 1
        meta["pdfs"].append({"url": url, "pages": len(pages), "posts_parsed": len(posts), "health_posts": len(recs),
                             "sections": sections})
        records.extend(recs)
    return records, meta
