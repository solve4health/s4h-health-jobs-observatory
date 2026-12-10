"""Site settings. Values can be overridden by environment variables in the
GitHub Actions workflow, so nothing here needs editing to deploy."""
import os

SITE_NAME = "S4H Health Jobs Observatory"
LAB_ID = "S4H-LAB-NAT-HJO-001"
ORG = "Solve 4 Health Consulting (Pty) Ltd"
# GITHUB_REPOSITORY is set automatically inside GitHub Actions (owner/name).
REPO = os.environ.get("HJO_REPO") or os.environ.get("GITHUB_REPOSITORY", "")
SITE_URL = (os.environ.get("HJO_SITE_URL") or "https://jobs.solve4health.co.za").rstrip("/")
# Optional custom domain, e.g. jobs.solve4health.co.za (needs a DNS CNAME first).
CNAME = os.environ.get("HJO_CNAME", "")
CONTACT_EMAIL = os.environ.get("HJO_CONTACT_EMAIL", "")
TIMEZONE_OFFSET_HOURS = 2  # SAST

# A source counts as stale when its last success is older than this (days).
STALE_AFTER_DAYS = {"psvc": 9, "gauteng": 5}
