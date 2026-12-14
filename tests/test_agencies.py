import datetime as dt

from observatory.sources import hpcsa, nhls, ohsc, sahpra, sapc
from observatory.sources.common import record
from observatory.taxonomy import classify_strict

SAHPRA_CARD = '''<div class="card-body property2-content"><div><div><h5 class="mb-3">Pharmacovigilance Specialist (1-year contract) </h5>
<p class="mb-5">Closing date: Tuesday, 29 December 2026</p><a href="/Home/Details/CfDJ8abc">More</a></div></div></div>'''
SAHPRA_DETAIL = '''<div class="card-body"><h3>Job Summary</h3><p><b>Closing Date</b><span>: Tuesday, 29 December 2026</span></p>
<p><b>Job Reference</b> <span>: 8209PHA2026</span></p><p><b>Qualification</b> <span>: Bachelor of Pharmacy degree and current
registration with the South African Pharmacy Council (SAPC), or an MBChB degree.</span></p></div>'''


def test_strict_rule():
    assert classify_strict("Payroll Specialist", "Degree in finance") == (None, "")
    assert classify_strict("Deputy Inspector", "Registration with HPCSA as a health practitioner")[0] == "regulation"
    assert classify_strict("Medical Scientist", "BSc Honours")[0] == "diagnostics"
    assert classify_strict("Professional Nurse: Inspector", "")[0] == "nursing"
    assert classify_strict("Assistant Director: Compliance Inspectorate",
                           "A three-year bachelor's degree or diploma in the health sciences field.")[0] == "regulation"


def test_sahpra():
    rows = sahpra.parse_list(SAHPRA_CARD)
    assert rows[0]["title"].startswith("Pharmacovigilance Specialist") and "29 December 2026" in rows[0]["closing"]
    d = sahpra.parse_detail(SAHPRA_DETAIL)
    assert d["reference"] == "8209PHA2026"
    rec = record("sahpra", "x", sahpra.ORG, rows[0]["title"], d["requirements"], d["closing"], rows[0]["url"])
    assert rec["group"] == "pharmacy" and rec["closing_date"] == "2026-12-29" and rec["strict"]


def test_hpcsa_open_items():
    items = [{"jobTitle": "Deputy Inspector", "closingDate": "2026-12-27T22:00:00.000+00:00"},
             {"jobTitle": "Deputy Inspector", "closingDate": "2026-12-20T22:00:00.000+00:00"},
             {"jobTitle": "Payroll", "closingDate": "2026-12-01T22:00:00.000+00:00"}]
    assert [i["jobTitle"] for i in hpcsa.open_items(items, dt.date(2026, 12, 14))] == ["Deputy Inspector"]


def test_nhls():
    html = '''<table><tr><td>NHLS November 2026 External Bulletin</td><td><a href="https://x/b.pdf">Download</a></td><td>07/12/2026</td></tr></table>'''
    assert nhls.parse_list(html)[0]["closing"] == "07/12/2026"
    text = """VACANCY
Medical Technologist
Business unit: Johannesburg Microbiology
Location: Braamfontein
Paygrade: D1
Reference number: JHBMIC1126/001-01
Minimum requirements and key competencies
National Diploma in Biomedical Technology and registration with the HPCSA as a Medical Technologist
Enquiries may be directed to HR
Senior Credit Controller
Business unit: Academic Affairs
Location: Sandringham
Reference number: CORP1126/001
Minimum requirements and key competencies
Grade 12 and a finance-related diploma
Enquiries may be directed to HR"""
    ads = nhls.split_adverts(text)
    assert [a["title"] for a in ads] == ["Medical Technologist", "Senior Credit Controller"]
    assert ads[0]["reference"] == "JHBMIC1126/001-01"
    keep = [record("nhls", "x", "NHLS", a["title"], a["requirements"], "07/12/2026", "u") for a in ads]
    assert keep[0]["group"] == "diagnostics" and keep[1] is None


def test_ohsc_list():
    html = '''<article><a href="https://vacancies.ohsc.org.za/vacancies/assistant-director-compliance-inspectorate/">Read</a>
Vacancy Title : Assistant Director: Compliance Inspectorate Reference Number : OHSC 9/2026 Closing Date : 06 July 2026</article>'''
    row = ohsc.parse_list(html)[0]
    assert row["title"] == "Assistant Director: Compliance Inspectorate" and row["reference"] == "OHSC 9/2026"
    assert row["closing"] == "06 July 2026"


def test_sapc_page():
    html = """<div><h2>Vacancies</h2><p>POSITION: Moderator for Portfolio of Evidence submitted by Pharmacist Interns (x2)</p>
<p>REQUIREMENTS:</p><p>(a) A Bachelor of Pharmacy (BPharm) degree and registration with the South African Pharmacy Council (SAPC) as a practising pharmacist;</p>
<p>CLOSING DATE: 15 January 2027</p></div>"""
    rows = sapc.parse_page(html)
    assert rows[0]["title"].startswith("Moderator") and rows[0]["closing"] == "15 January 2027"
    assert record("sapc", "x", sapc.ORG, rows[0]["title"], rows[0]["requirements"], rows[0]["closing"], "u")["group"] == "pharmacy"
    assert sapc.parse_page("<p>Vacancies</p><p>No vacancies.</p>") == []
