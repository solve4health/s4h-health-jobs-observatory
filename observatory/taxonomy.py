"""Health profession taxonomy for the S4H Health Jobs Observatory.

Rules are checked in order and the first match wins, so narrow groups
(dental, pharmacy) come before broad ones (medical, nursing).
Each rule: (group_id, label, regulator, [regex patterns on the post title]).
"""
from __future__ import annotations

import re

GROUPS: list[tuple[str, str, str, list[str]]] = [
    ("dental", "Dental and oral health", "HPCSA / SADTC", [
        r"\bdental\b", r"\bdentist", r"oral hygien", r"\boral health\b",
        r"maxillo", r"orthodont", r"prosthodont", r"periodont", r"endodont",
    ]),
    ("pharmacy", "Pharmacy", "SAPC", [
        r"pharmac",
    ]),
    ("ems", "Emergency medical services", "HPCSA", [
        r"emergency care (?:practitioner|officer|technician|assistant)",
        r"\bparamedic", r"\bEMS\b", r"ambulance", r"emergency medical",
        r"basic life support|intermediate life support|advanced life support",
    ]),
    ("forensic", "Forensic pathology", "HPCSA", [
        r"forensic pathology officer", r"forensic pathologist",
    ]),
    ("medical_specialist", "Medical specialists and registrars", "HPCSA", [
        r"medical specialist", r"\bspecialist\b.*\b(?:medicine|surgery|paediatric|psychiatr|anaesth|obstetric|radiology|pathology|family)",
        r"sub-?specialist", r"\bregistrar", r"family physician", r"\bconsultant\b",
        r"head of (?:clinical )?(?:department|unit)", r"chief specialist",
    ]),
    ("medical", "Medical officers, clinical associates and clinical managers", "HPCSA", [
        r"clinical associate", r"medical officer", r"medical practitioner", r"clinical manager",
        r"\bdoctor", r"medical manager", r"\bintern\b.*medical",
    ]),
    ("nursing", "Nursing and midwifery", "SANC", [
        r"\bnurs", r"\bPN-?[A-C]\d", r"midwi", r"operational manager",
        r"enrolled", r"\bcnp\b", r"clinical programme coordinator",
    ]),
    ("rehab", "Rehabilitation professionals", "HPCSA", [
        r"physiotherap", r"occupational therap", r"speech", r"audiolog",
        r"dieti[ct]i", r"nutritionist", r"podiatr", r"orthotist|prosthetist",
        r"biokinetic", r"optometr", r"orthoptist", r"rehabilitation",
        r"arts? therap", r"music therap", r"chiropract", r"homeopath",
    ]),
    ("mental_social", "Psychology, counselling and social work", "HPCSA / SACSSP", [
        r"psycholog", r"psychometr", r"registered counsellor", r"social work",
        r"social auxiliary",
    ]),
    ("diagnostics", "Diagnostics and clinical technology", "HPCSA", [
        r"radiograph", r"sonograph", r"ultrasound", r"medical technolog",
        r"medical scientist", r"clinical technolog", r"medical physic",
        r"laboratory", r"phlebotom", r"cytotechn", r"medical orthotic",
        r"electroencephalograph|\bEEG\b|cardiograph",
    ]),
    ("public_health", "Public and environmental health", "HPCSA", [
        r"environmental health", r"epidemiolog", r"health promot",
        r"community health worker", r"\bCHW\b", r"public health",
        r"health information", r"infection prevention", r"school health",
        r"occupational health",
    ]),
    ("regulation", "Health regulation, inspection and research", "", []),
    ("management", "Health management and leadership", "", [
        r"chief executive officer", r"\bCEO\b", r"district (?:executive )?manager",
        r"hospital manager", r"facility manager", r"\bdirector\b",
        r"health programme", r"quality assurance", r"clinical governance",
        r"\bmanager\b.*(?:medical|clinical|health|hospital|nursing)",
    ]),
]

# Specific professions offered as a second, finer filter. These sit inside the
# broad groups above and are matched on the post title only. Each covers the
# discipline (for example therapists, technicians and assistants in it).
OCCUPATIONS: list[tuple[str, str, list[str]]] = [
    ("clinical_associate", "Clinical associate", [r"clinical associate"]),
    ("physiotherapy", "Physiotherapy", [r"physiotherap"]),
    ("occupational_therapy", "Occupational therapy", [r"occupational therap"]),
    ("radiography", "Radiography and ultrasound", [r"radiograph", r"sonograph", r"ultrasound"]),
    ("speech_audiology", "Speech therapy and audiology", [r"speech", r"audiolog"]),
    ("dietetics", "Dietetics and nutrition", [r"dieti[ct]i", r"nutritionist"]),
]
_OCC = [(oid, label, [re.compile(p, re.I) for p in pats]) for oid, label, pats in OCCUPATIONS]


def occupation(title: str) -> tuple[str | None, str]:
    """Return (occupation_id, label) for a specific profession, or (None, "")."""
    text = " ".join((title or "").split())
    for oid, label, pats in _OCC:
        if any(p.search(text) for p in pats):
            return oid, label
    return None, ""


# Words in a title that mark a health department post as non-clinical support.
SUPPORT_LABEL = ("support", "Health support and administration", "")

_COMPILED = [(gid, label, reg, [re.compile(p, re.I) for p in pats])
             for gid, label, reg, pats in GROUPS]

GROUP_LABELS = {gid: label for gid, label, _, _ in GROUPS}
GROUP_LABELS[SUPPORT_LABEL[0]] = SUPPORT_LABEL[1]


# Outside a health department, a post counts only if its title names a clear
# health profession. Ambiguous words (registrar, laboratory, head of
# department, occupational health, social work, manager) do not qualify there.
STRICT_OUTSIDE_HEALTH = re.compile(
    r"\bnurs|midwi|medical officer|medical specialist|medical practitioner|\bdoctor|dentist|dental therap|"
    r"clinical associate|oral hygien|pharmacist|physiotherap|occupational therapist|speech therap|audiolog|dietit|dietic|"
    r"psycholog|radiograph|sonograph|emergency care practitioner|paramedic|environmental health practitioner|"
    r"forensic patholog|medical technolog|clinical technolog|optometr|biokinetic|podiatr|orthotist|prosthetist|"
    r"medical scientist|epidemiolog|patholog|clinical associate",
    re.I)
EXCLUDE = re.compile(r"veterinar|animal health|\bdeeds\b", re.I)


def classify(title: str, department: str = "", centre: str = "") -> tuple[str | None, str]:
    """Return (group_id, label) for a post, or (None, "") if not health related.

    A post counts as health related when its title matches a profession group,
    or when it sits in a health department (then it is support and
    administration unless a profession matches).
    """
    text = " ".join(title.split())
    if EXCLUDE.search(text):
        return None, ""
    if not is_health_department(department) and not STRICT_OUTSIDE_HEALTH.search(text):
        return None, ""
    for gid, label, _reg, pats in _COMPILED:
        if any(p.search(text) for p in pats):
            # "Lecturer" or "Director" outside health is not ours.
            if gid == "management" and not is_health_department(department):
                continue
            return gid, label
    if is_health_department(department) or re.search(r"hospital|clinic|health", centre, re.I):
        if is_health_department(department):
            # College lecturers in health departments are nursing educators.
            if re.search(r"lecturer|tutor", text, re.I) and re.search(r"nurs|college", centre + " " + text, re.I):
                return "nursing", GROUP_LABELS["nursing"]
            return SUPPORT_LABEL[0], SUPPORT_LABEL[1]
    return None, ""


def is_health_department(department: str) -> bool:
    return bool(re.search(r"\bhealth\b", department or "", re.I))


# Health agencies, councils and universities: a post counts only if its title
# names a health profession or its requirements ask for a health professional
# qualification or registration (MD decision, 14 Dec 2026).
HEALTH_REQUIREMENT = re.compile(
    r"registration (?:as a [\w ]{3,40} )?with (?:the )?(?:HPCSA|SANC|SAPC|SADTC|SACSSP|Health Profession|South African Nursing|South African Pharmacy|Pharmacy Council|Nursing Council|Dental Technician)"
    r"|(?:HPCSA|SANC|SAPC|SADTC)\b[^.]{0,40}regist|registered (?:with|as) (?:the )?(?:HPCSA|SANC|SAPC|a (?:pharmacist|nurse|medical|professional nurse))"
    r"|\bMBCh?B\b|\bMMed\b|FC ?Path|Bachelor of Pharmacy|\bB ?Pharm\b|nursing (?:degree|diploma)|degree in nursing|professional nurse"
    r"|(?:degree|diploma)[^.]{0,30}(?:health sciences?|medical technology|biomedical technology|radiography|physiotherapy|occupational therapy|dietetics|dentistry|optometry)"
    r"|medical (?:practitioner|scientist|technologist)|pharmacist", re.I)

# Where the title names no profession, a requirement may still point to one.
_REQ_GROUPS = [
    ("pharmacy", re.compile(r"pharmac|SAPC", re.I)),
    ("nursing", re.compile(r"\bnurs|SANC|midwi", re.I)),
    ("diagnostics", re.compile(r"medical technolog|medical scientist|biomedical|laborator|FC ?Path|patholog", re.I)),
    ("medical", re.compile(r"MBCh?B|medical (?:officer|practitioner)|\bMMed\b", re.I)),
    ("public_health", re.compile(r"epidemiolog|public health", re.I)),
]


def classify_strict(title: str, requirements: str = "") -> tuple[str | None, str]:
    """Classify a post from an agency, council or university.

    Kept when the title names a health profession, or when the requirements ask
    for a health professional qualification or registration. Otherwise dropped.
    """
    text = " ".join((title or "").split())
    req = " ".join((requirements or "").split())
    if EXCLUDE.search(text):
        return None, ""
    if STRICT_OUTSIDE_HEALTH.search(text):
        for gid, label, _reg, pats in _COMPILED:
            if gid not in ("management", "regulation") and any(p.search(text) for p in pats):
                return gid, label
    if not HEALTH_REQUIREMENT.search(req):
        return None, ""
    for gid, rx in _REQ_GROUPS:
        if rx.search(req):
            return gid, GROUP_LABELS[gid]
    return "regulation", GROUP_LABELS["regulation"]
