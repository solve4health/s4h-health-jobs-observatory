"""Private history store in S4H's OneDrive (Microsoft Graph, app-only).

The GitHub run downloads the history before collecting and uploads it after,
so nothing but the public website is kept on GitHub. Settings come from
GitHub Actions secrets; when they are missing the run still builds the site
from today's adverts and `status` reports the store as not connected.

Secrets: HJO_TENANT_ID, HJO_CLIENT_ID, HJO_CLIENT_SECRET, HJO_ONEDRIVE_USER
Optional: HJO_ONEDRIVE_FOLDER (default "S4H Observatory Data/HJO")
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from urllib.parse import quote

import requests

from . import store

GRAPH = "https://graph.microsoft.com/v1.0"
FILES = ("jobs.json", "source_health.json", "runs.jsonl")


def settings() -> dict | None:
    keys = ("HJO_TENANT_ID", "HJO_CLIENT_ID", "HJO_CLIENT_SECRET", "HJO_ONEDRIVE_USER")
    vals = {k: os.environ.get(k, "").strip() for k in keys}
    if not all(vals.values()):
        return None
    vals["folder"] = os.environ.get("HJO_ONEDRIVE_FOLDER", "S4H Observatory Data/HJO").strip("/")
    return vals


class OneDrive:
    def __init__(self, cfg: dict, session: requests.Session | None = None):
        self.cfg, self.s = cfg, session or requests.Session()
        r = self.s.post(f"https://login.microsoftonline.com/{cfg['HJO_TENANT_ID']}/oauth2/v2.0/token", data={
            "client_id": cfg["HJO_CLIENT_ID"], "client_secret": cfg["HJO_CLIENT_SECRET"],
            "scope": "https://graph.microsoft.com/.default", "grant_type": "client_credentials"}, timeout=60)
        r.raise_for_status()
        self.s.headers["Authorization"] = "Bearer " + r.json()["access_token"]

    def _url(self, name: str) -> str:
        path = quote(f"{self.cfg['folder']}/{name}")
        return f"{GRAPH}/users/{quote(self.cfg['HJO_ONEDRIVE_USER'])}/drive/root:/{path}"

    def download(self, name: str) -> bytes | None:
        r = self.s.get(self._url(name) + ":/content", timeout=120)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.content

    def upload(self, name: str, data: bytes) -> None:
        if len(data) < 4_000_000:
            r = self.s.put(self._url(name) + ":/content", data=data, timeout=180)
            r.raise_for_status()
            return
        r = self.s.post(self._url(name) + ":/createUploadSession", json={"item": {"@microsoft.graph.conflictBehavior": "replace"}}, timeout=60)
        r.raise_for_status()
        up, chunk = r.json()["uploadUrl"], 5 * 1024 * 1024
        for i in range(0, len(data), chunk):
            part = data[i:i + chunk]
            h = {"Content-Range": f"bytes {i}-{i + len(part) - 1}/{len(data)}"}
            requests.put(up, data=part, headers=h, timeout=300).raise_for_status()


def pull(od: OneDrive | None = None) -> str:
    cfg = settings()
    if not cfg and od is None:
        return "history store not connected (secrets missing): building from today's adverts only"
    od = od or OneDrive(cfg)
    got = []
    for name in FILES:
        data = od.download(name)
        if data is not None:
            (store.DATA / name).parent.mkdir(parents=True, exist_ok=True)
            (store.DATA / name).write_bytes(data)
            got.append(name)
    (store.DATA).mkdir(parents=True, exist_ok=True)
    (store.DATA / ".pulled_ok").write_text(",".join(got))
    return "pulled " + (", ".join(got) or "nothing (first run)")


def push(od: OneDrive | None = None, today: dt.date | None = None) -> str:
    cfg = settings()
    if not cfg and od is None:
        return "history store not connected: nothing saved"
    if not (store.DATA / ".pulled_ok").exists():
        # Never overwrite the stored history with a run that could not read it first.
        raise RuntimeError("history was not pulled successfully this run; refusing to overwrite it")
    od = od or OneDrive(cfg)
    today = today or dt.date.today()
    sent = []
    for name in FILES:
        p: Path = store.DATA / name
        if p.exists():
            od.upload(name, p.read_bytes())
            sent.append(name)
    # A dated copy each run, for audit and for rebuilding the history if needed.
    if (store.DATA / "jobs.json").exists():
        od.upload(f"snapshots/{today.isoformat()}_jobs.json", (store.DATA / "jobs.json").read_bytes())
        sent.append("snapshot")
    return "pushed " + ", ".join(sent)
