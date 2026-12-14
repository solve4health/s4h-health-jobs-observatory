"""Source adapters. Each exposes SOURCE_ID and collect(session) -> (records, meta).

To add a source: write an adapter returning records with the same keys as
psvc.to_records, add it to REGISTRY, and add a fixture test.
"""
from . import gauteng, hpcsa, nhls, ohsc, psvc, sahpra, samrc, sapc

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
    sahpra.SOURCE_ID: {"module": sahpra, "name": "SAHPRA careers portal", "url": sahpra.BASE,
                       "coverage": "Health products regulator (health-professional posts only)", "allow_empty": True},
    hpcsa.SOURCE_ID: {"module": hpcsa, "name": "HPCSA careers", "url": "https://www.hpcsa.co.za/careers",
                      "coverage": "Health Professions Council (health-professional posts only)", "allow_empty": True},
    nhls.SOURCE_ID: {"module": nhls, "name": "NHLS and NICD careers bulletins", "url": nhls.LIST_URL,
                     "coverage": "National Health Laboratory Service, including NICD (health-professional posts only)", "allow_empty": True},
    samrc.SOURCE_ID: {"module": samrc, "name": "SAMRC careers", "url": "https://www.samrc.ac.za/job-opportunities",
                      "coverage": "Medical Research Council (health-professional posts only)", "allow_empty": True},
    ohsc.SOURCE_ID: {"module": ohsc, "name": "OHSC vacancies", "url": ohsc.LIST_URL,
                     "coverage": "Office of Health Standards Compliance (health-professional posts only)", "allow_empty": True},
    sapc.SOURCE_ID: {"module": sapc, "name": "SAPC vacancies", "url": sapc.LIST_URL,
                     "coverage": "Pharmacy Council (health-professional posts only)", "allow_empty": True},
}

# Sources reviewed but not yet automated; shown on the methodology page.
PLANNED = [
    ("National Department of Health vacancies", "https://www.health.gov.za/vacancies"),
    ("Free State Department of Health e-Recruitment", "https://ihealth.fshealth.gov.za/e-Recruitment"),
    ("Limpopo e-Recruitment", "https://erecruitment.limpopo.gov.za"),
    ("Eastern Cape e-Recruitment", "https://erecruitment.ecotp.gov.za"),
    ("Western Cape Health and Wellness jobs", "https://www.westerncape.gov.za/health-jobs"),
    ("KwaZulu-Natal Department of Health vacancies", "https://www.kznhealth.gov.za/vacancies.htm"),
    ("South African Nursing Council vacancies (site blocks automated access)", "https://www.sanc.co.za/?p=19978"),
    ("Council for Medical Schemes vacancies", "https://www.medicalschemes.co.za/careers/"),
    ("South African Dental Technicians Council", "https://www.sadtc.org.za"),
]
