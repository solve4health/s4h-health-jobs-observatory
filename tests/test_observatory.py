import datetime as dt
import json
from pathlib import Path

import pytest

from observatory import normalise, site, store, taxonomy
from observatory.sources import gauteng, psvc

FIX = Path(__file__).parent / "fixtures"


def psvc_records(name, kind):
    pages = (FIX / name).read_text(encoding="utf-8").split("\f")
    posts = psvc.parse_pages(pages, kind)
    return posts, psvc.to_records(posts, "https://www.gov.za/x/Province.pdf", "PSVC 44 of 4 December 2026")


# ---------- normalise ----------
@pytest.mark.parametrize("text,expected", [
    ("Grade 1: R907 617 - R995 592 per annum Grade 3: R1 221 843 - R1 436 913", (907617, 1436913)),
    ("R 1 041 402.00 Per annual", (1041402, 1041402)),
    ("R1 395 528,00 per annum", (1395528, 1395528)),
    ("Tel 011 488 3373", (None, None)),
])
def test_salaries(text, expected):
    assert normalise.salaries(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("21 December 2026, 17:00PM", dt.date(2026, 12, 21)),
    ("2026/12/10", dt.date(2026, 12, 10)),
    ("10-12-2026", dt.date(2026, 12, 10)),
    ("not stated", None),
])
def test_dates(text, expected):
    assert normalise.parse_date(text) == expected


def test_reference_and_count():
    h = "PROFESSIONAL NURSE GRADE 1 (GENERAL NURSING) (PN-A2) REF NO: WC 2026/03/152 (X2 POSTS)"
    assert normalise.reference(h) == "WC 2026/03/152"
    assert normalise.post_count(h) == 2
    assert normalise.strip_title(h).startswith("Professional Nurse Grade 1")
    mixed = normalise.strip_title("NURSING ASSISTANT GRADE 1 TO 3 Cape Winelands Health District")
    assert mixed == "Nursing Assistant Grade 1 to 3 Cape Winelands Health District"


# ---------- taxonomy ----------
@pytest.mark.parametrize("title,dept,group", [
    ("Clinical Manager (Dental)", "Department of Health", "dental"),
    ("Oral Hygienist Grade 1-2", "Department of Health", "dental"),
    ("Pharmacist Assistant (Post Basic)", "Department of Health", "pharmacy"),
    ("Medical Specialist (Sub-specialty) Grade 1 to 3 (Medicine: Cardiology)", "Department of Health", "medical_specialist"),
    ("Medical Officer Grade 1-3", "Department of Health", "medical"),
    ("Operational Manager PN-B3 (Speciality)", "Department of Health", "nursing"),
    ("Professional Nurse Grade 1", "Department of Correctional Services", "nursing"),
    ("Clinical Psychologist", "Department of Health", "mental_social"),
    ("Dietician Grade 1", "Department of Health", "rehab"),
    ("Diagnostic Radiographer Grade 1", "Department of Health", "diagnostics"),
    ("Emergency Care Officer", "Department of Health", "ems"),
    ("Environmental Health Practitioner", "Department of Health", "public_health"),
    ("Chief Executive Officer", "Department of Health", "management"),
    ("Administration Clerk: Supply Chain", "Department of Health", "support"),
    ("Security Officer", "Department of Correctional Services", None),
    ("Director: Finance", "Department of Agriculture", None),
    ("Assistant Registrar of Deeds: Tracking", "Department of Land Reform and Rural Development", None),
    ("Registrar's Clerk", "Office of The Chief Justice", None),
    ("Laboratory Assistant", "Department of Agriculture and Rural Development", None),
    ("Veterinary Nurse", "Department of Agriculture", None),
    ("Social Worker", "Department of Education", None),
    ("Occupational Health & Safety Practitioner", "Department of Co-Operative Governance", None),
    ("Staff Nurse Grade 1 to Grade 3", "Department of Education", "nursing"),
    ("Sessional Clinical Psychologist", "Gauteng Department of Education", "mental_social"),
    ("Registrar (Paediatrics)", "Department of Health", "medical_specialist"),
])
def test_classify(title, dept, group):
    assert taxonomy.classify(title, dept)[0] == group


# ---------- PSVC parser ----------
def test_psvc_provincial():
    posts, recs = psvc_records("psvc_provincial_sample.txt", "provincial")
    nums = [p.number for p in posts]
    assert "43/101" not in nums, "amendments before the first annexure must be skipped"
    by = {r["post_number"]: r for r in recs}
    assert "44/390" not in by and "44/984" not in by, "non-health posts excluded"
    psy = by["44/395"]
    assert psy["province"] == "KwaZulu-Natal" and psy["department"] == "Department of Health"
    assert psy["group"] == "mental_social" and psy["reference"] == "DPKISMH38/2026"
    assert (psy["salary_min"], psy["salary_max"]) == (907617, 1436913)
    assert psy["closing_date"] == "2026-12-19" and psy["centre"] == "Dr Pixley Ka Isaka Seme Memorial Hospital"
    assert psy["advert_url"].endswith("#page=1")
    assert "Mpuku" not in json.dumps(psy), "contact people are never stored"
    dem = by["44/573"]
    assert dem["province"] == "Limpopo" and dem["posts"] == 2 and dem["group"] == "management"
    assert dem["closing_date"] == "2026-12-21", "department-level closing date applies"
    assert dem["apply_url"] == "https://erecruitment.limpopo.gov.za"
    assert by["44/580"]["group"] == "dental" and by["44/580"]["advert_url"].endswith("#page=2")
    card = by["44/985"]
    assert card["province"] == "Western Cape" and card["department"] == "Department of Health and Wellness"
    assert card["title"].endswith("(Medicine: Cardiology)") and card["salary_max"] == 2014278
    assert card["closing_date"] == "2026-12-21"
    assert by["44/986"]["employment_type"] == "Contract"
    assert by["44/987"]["group"] == "support"


def test_psvc_national():
    posts, recs = psvc_records("psvc_national_sample.txt", "national")
    assert [r["post_number"] for r in recs] == ["44/12"]
    r = recs[0]
    assert r["province"] == "National" and r["department"] == "Department of Correctional Services"
    assert r["posts"] == 2 and r["group"] == "nursing" and r["closing_date"] == "2026-12-19"


# ---------- Gauteng ----------
def test_gauteng_list_and_detail():
    rows = gauteng.parse_list((FIX / "gauteng_jobs.html").read_text())
    assert len(rows) == 5
    assert rows[0]["centre"].startswith("Charlotte Maxeke")
    assert rows[0]["url"] == "https://jobs.gauteng.gov.za/Public/ViewJob.aspx?u=9GxFZ3cHtSVTjK/E446Xiw=="
    d = gauteng.parse_detail((FIX / "gauteng_detail.html").read_text())
    assert d["reference"] == "REFS/057607" and d["posts"] == "1"
    assert "Luvhengo" not in json.dumps(d)


class FakeResp:
    def __init__(self, text, ok=True):
        self.text, self.ok, self.content = text, ok, text.encode()

    def raise_for_status(self):
        pass


class FakeSession:
    def get(self, url, timeout=0):
        if "Jobs.aspx" in url:
            return FakeResp((FIX / "gauteng_jobs.html").read_text())
        return FakeResp((FIX / "gauteng_detail.html").read_text())


def test_gauteng_collect_filters_non_health():
    recs, meta = gauteng.collect(FakeSession(), delay=0)
    assert meta["rows_listed"] == 5 and len(recs) == 4
    groups = {r["title"]: r["group"] for r in recs}
    assert groups["Operational Manager PN-B3 (Speciality)"] == "nursing"
    assert any(g == "nursing" for t, g in groups.items() if t.startswith("Lecturer"))


# ---------- store and site ----------
def test_merge_stable_ids_and_status(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "JOBS_FILE", tmp_path / "jobs.json")
    _, recs = psvc_records("psvc_provincial_sample.txt", "provincial")
    s = store.load_store()
    c1 = store.merge(s, recs, dt.date(2026, 12, 9))
    ids = {j["key"]: j["id"] for j in s["jobs"]}
    c2 = store.merge(s, recs, dt.date(2026, 12, 10))
    assert c1["added"] == len(recs) and c2["added"] == 0
    assert ids == {j["key"]: j["id"] for j in s["jobs"]}, "IDs are stable across runs"
    assert s["jobs"][0]["id"].startswith("HJO-") and len(s["jobs"][0]["id"]) == 14
    store.refresh_status(s, dt.date(2026, 12, 22))
    assert all(j["status"] == "closed" for j in s["jobs"])


def test_cross_source_dedupe(tmp_path):
    rec = {"source": "psvc", "source_label": "PSVC", "advert_url": "https://a/x.pdf#page=3", "title": "Medical Specialist",
           "reference": "REFS/057607", "province": "Gauteng", "centre": "CMJAH", "closing_date": "2026-12-20",
           "group": "medical_specialist", "group_label": "x", "department": "d", "posts": 1}
    rec2 = dict(rec, source="gauteng", source_label="Gauteng", advert_url="https://jobs.gauteng.gov.za/v", centre="Charlotte Maxeke")
    s = {"version": 1, "seq": {}, "jobs": []}
    store.merge(s, [rec, rec2], dt.date(2026, 12, 9))
    assert len(s["jobs"]) == 1 and len(s["jobs"][0]["links"]) == 2


def test_site_build_escapes_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "JOBS_FILE", tmp_path / "jobs.json")
    monkeypatch.setattr(site, "load_store", store.load_store)
    monkeypatch.setattr(site, "OUT", tmp_path / "site")
    _, recs = psvc_records("psvc_provincial_sample.txt", "provincial")
    recs[0]["title"] = "Nurse </script><script>alert(1)</script>"
    s = store.load_store()
    store.merge(s, recs, dt.date(2026, 12, 9))
    store.save_json(store.JOBS_FILE, s)
    out = site.build(today=dt.date(2026, 12, 9), now=dt.datetime(2026, 12, 9, 6, 0))
    html = (tmp_path / "site" / "index.html").read_text()
    assert out["active"] == len(recs)
    assert "</script><script>alert(1)" not in html
    assert (tmp_path / "site" / "feed.xml").exists()
    assert not (tmp_path / "site" / "data").exists(), "no public data exports"
    assert 'id="insights"' not in html
    assert "Mpuku" not in html


# ---------- OneDrive history store ----------
class FakeDrive:
    def __init__(self, files=None):
        self.files = dict(files or {})
    def download(self, name):
        return self.files.get(name)
    def upload(self, name, data):
        self.files[name] = data


def test_history_roundtrip_and_guard(tmp_path, monkeypatch):
    from observatory import remote
    monkeypatch.setattr(store, "DATA", tmp_path)
    drive = FakeDrive({"jobs.json": b'{"version":1,"seq":{},"jobs":[]}'})
    with pytest.raises(RuntimeError):
        remote.push(drive)  # nothing pulled yet: must refuse to overwrite history
    assert "jobs.json" in remote.pull(drive)
    (tmp_path / "jobs.json").write_bytes(b'{"version":1,"jobs":[1]}')
    assert "snapshot" in remote.push(drive, today=dt.date(2026, 12, 10))
    assert drive.files["jobs.json"] == b'{"version":1,"jobs":[1]}'
    assert "snapshots/2026-12-10_jobs.json" in drive.files


@pytest.mark.parametrize("title,occ", [
    ("Clinical Associate Grade 1 to 3", "clinical_associate"),
    ("Physiotherapist Grade 1 to 3 (6/8TH)", "physiotherapy"),
    ("Occupational Therapist Grade 1 to 3 (Sessional)", "occupational_therapy"),
    ("Occupational Therapy Technician Grade 1 – 3", "occupational_therapy"),
    ("Ultrasound Radiographer/ Sonographer Grade 1-3", "radiography"),
    ("Sessional Diagnostic Radiographer", "radiography"),
    ("Chief Speech and Audiology (Grade 1)", "speech_audiology"),
    ("Dietician Grade 1", "dietetics"),
    ("Occupational Health Nurse", None),
    ("Professional Nurse PN-A2", None),
])
def test_occupation(title, occ):
    from observatory.taxonomy import occupation
    assert occupation(title)[0] == occ


def test_clinical_associate_group():
    from observatory.taxonomy import classify
    assert classify("Clinical Associate Grade 1", "Department of Health")[0] == "medical"
    assert classify("Clinical Associate", "Department of Correctional Services")[0] == "medical"
