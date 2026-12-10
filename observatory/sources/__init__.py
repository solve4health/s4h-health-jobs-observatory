"""Source adapters. Each exposes SOURCE_ID and collect(session) -> (records, meta).

To add a source: write an adapter returning records with the same keys as
psvc.to_records, add it to REGISTRY, and add a fixture test.
"""
from . import gauteng, psvc

REGISTRY = {
    psvc.SOURCE_ID: {
        "module": psvc,
        "name": "DPSA Public Service Vacancy Circular",
        "url": "https://www.gov.za/government-jobs-week",
        "coverage": "National departments and all nine provincial administrations (weekly, except December)",
    },
    gauteng.SOURCE_ID: {
        "module": gauteng,
        "name": "Gauteng Professional Job Centre",
        "url": "https://jobs.gauteng.gov.za/Public/Jobs.aspx",
        "coverage": "Gauteng Department of Health and other Gauteng departments (continuous)",
    },
}

# Sources reviewed but not yet automated; shown on the methodology page.
PLANNED = [
    ("National Department of Health vacancies", "https://www.health.gov.za/vacancies"),
    ("Free State Department of Health e-Recruitment", "https://ihealth.fshealth.gov.za/e-Recruitment"),
    ("Limpopo e-Recruitment", "https://erecruitment.limpopo.gov.za"),
    ("Eastern Cape e-Recruitment", "https://erecruitment.ecotp.gov.za"),
    ("Western Cape Health and Wellness jobs", "https://www.westerncape.gov.za/health-jobs"),
    ("KwaZulu-Natal Department of Health vacancies", "https://www.kznhealth.gov.za/vacancies.htm"),
]
