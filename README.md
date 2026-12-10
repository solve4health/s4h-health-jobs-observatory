# S4H Health Jobs Observatory

**Solutions Lab ID:** S4H-LAB-NAT-HJO-001 · **Owner:** Solve 4 Health Consulting (Pty) Ltd · **Status:** Pilot

A free public service that lists **publicly advertised** public sector vacancies across health professions in South Africa, gathered regularly from the official government recruitment sources it monitors. It shows what is published in those sources; some vacant posts may not be advertised publicly or may appear in sources not yet covered. Each listing links to the official advertisement.

It runs entirely on GitHub, with no server, database or AI service:

```
GitHub Actions (every day, 06:00 SAST)
  └─ python -m observatory pull      history from S4H OneDrive (private; never stored on GitHub)
  └─ python -m observatory collect   read official sources → working data on the runner only (never committed)
  └─ python -m observatory push      history + dated snapshot back to OneDrive
  └─ python -m observatory build     data → static site in site/
  └─ deploy to GitHub Pages          public website
  └─ python -m observatory status    opens a GitHub issue if a source fails
```

## Sources

| Source | Coverage | Adapter |
|---|---|---|
| DPSA Public Service Vacancy Circular (gov.za, weekly PDFs) | National departments and all nine provinces | `observatory/sources/psvc.py` |
| Gauteng Professional Job Centre | Gauteng departments, including Health (continuous) | `observatory/sources/gauteng.py` |

Planned: National Department of Health, Free State, Limpopo, Eastern Cape, Western Cape and KwaZulu-Natal portals (`observatory/sources/__init__.py`).

## Professions covered

Dental and oral health · Pharmacy · Emergency medical services · Forensic pathology · Medical specialists and registrars · Medical officers and clinical managers · Nursing and midwifery · Rehabilitation professionals · Psychology, counselling and social work · Diagnostics and clinical technology · Public and environmental health · Health management · Health support and administration (posts in health departments). The rules live in `observatory/taxonomy.py`.

## What is stored

For each advertisement: title, profession group, department, province, centre, number of posts, salary range, employment type, reference, closing date, requirements summary, and links to the official advert and application portal. Data is shared on request only (enquiries@solve4health.co.za); insight reports are published separately by S4H. Every advert keeps a stable ID (`HJO-YYYY-NNNNN`) and is kept after it closes so trends can be analysed.

**Not stored:** names, telephone numbers or e-mail addresses of contact people. The site sets no cookies and runs no tracking.

## Run it locally

```bash
pip install -r requirements.txt
python -m pytest -q              # tests use saved fixtures, no network
python -m observatory run        # collect + build (needs internet)
open site/index.html
```

## Settings (repository variables, optional)

| Variable | Purpose |
|---|---|
| `HJO_SITE_URL` | Public URL, used in the RSS feed |
| `HJO_CNAME` | Custom domain, e.g. `jobs.solve4health.co.za` (add the DNS CNAME first) |
| `HJO_CONTACT_EMAIL` | Contact address shown in the footer |

## Adding a source

1. Write `observatory/sources/<name>.py` with `SOURCE_ID` and `collect(session) -> (records, meta)`; records use the same keys as `psvc.to_records`.
2. Add it to `REGISTRY` in `observatory/sources/__init__.py` and a stale threshold in `config.py`.
3. Save a small fixture in `tests/fixtures/` and add a test.

## Disclaimer

Information only. Solve 4 Health is not the recruiting employer. Always check the official advertisement and apply only through the channel it names. No payment is ever required to apply for a public service post.
