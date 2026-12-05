"""Fetching layer: ScrapeOps geo-targeted proxy, Wayback, plain JSON APIs.

Every response is gzipped under data/raw/<source>/<YYYY-MM-DD>/ and logged to
fetch_log. Fetches are resumable: an existing raw file is reused, not refetched.
The API key is read from SCRAPEOPS_API_KEY and is never logged or written.
"""
from __future__ import annotations

import gzip
import hashlib
import os

from dotenv import load_dotenv

load_dotenv()  # optional .env file with SCRAPEOPS_API_KEY=... (never committed)
import threading
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
SCRAPEOPS_ENDPOINT = "https://proxy.scrapeops.io/v1/"

_domain_lock = threading.Lock()
_domain_last: dict[str, float] = {}
_session = requests.Session()
_session.headers["User-Agent"] = "streamflation-research/1.0 (price study)"


def _throttle(key: str, min_interval: float) -> None:
    while True:
        with _domain_lock:
            now = time.monotonic()
            last = _domain_last.get(key, 0.0)
            if now - last >= min_interval:
                _domain_last[key] = now
                return
            wait = min_interval - (now - last)
        time.sleep(wait)


def raw_path(source: str, url: str, country: str | None, day: str | None = None) -> Path:
    day = day or date.today().isoformat()
    h = hashlib.sha1(f"{url}|{country or ''}".encode()).hexdigest()[:16]
    host = urlparse(url).netloc.replace(":", "_") or "x"
    return RAW / source / day / f"{host}_{country or 'xx'}_{h}.html.gz"


def _redact(text: str) -> str:
    key = os.environ.get("SCRAPEOPS_API_KEY", "")
    return text.replace(key, "***") if key else text


def _log(db, url, country, status, nbytes, ms, error):
    if db is None:
        return
    db.execute(
        "INSERT INTO fetch_log(url,country,status,bytes,ms,error,ts) VALUES (?,?,?,?,?,?,?)",
        (url, country, status, nbytes, ms, _redact(error or "")[:500],
         datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )
    db.commit()


def _get(url, params=None, timeout=90, retries=3, backoff=5.0, throttle_key=None, interval=2.0):
    last_exc = None
    for attempt in range(retries):
        if throttle_key:
            _throttle(throttle_key, interval)
        try:
            r = _session.get(url, params=params, timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(backoff * (2 ** attempt))
                continue
            return r
        except requests.RequestException as e:
            last_exc = e
            time.sleep(backoff * (2 ** attempt))
    raise RuntimeError(_redact(str(last_exc)))


def fetch_geo(url: str, country: str, db=None, source="live", day=None,
              force=False, extra: dict | None = None) -> tuple[int, str, Path]:
    """Fetch `url` through ScrapeOps from `country` (ISO2, lower-case).

    Only the `country` option is used (1 credit per successful request).
    `extra` must be explicitly passed for paid options (render_js etc.).
    """
    p = raw_path(source, url, country, day)
    if p.exists() and not force:
        return 200, gzip.decompress(p.read_bytes()).decode("utf-8", "replace"), p
    key = os.environ["SCRAPEOPS_API_KEY"]
    params = {"api_key": key, "url": url, "country": country.lower()}
    if extra:
        params.update(extra)
    t0 = time.monotonic()
    err = None
    try:
        r = _get(SCRAPEOPS_ENDPOINT, params=params, throttle_key=urlparse(url).netloc, interval=2.0)
        status, body = r.status_code, r.text
    except RuntimeError as e:
        status, body, err = 0, "", str(e)
    ms = int((time.monotonic() - t0) * 1000)
    if status == 200:
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():  # keep every attempt for traceability
            p.rename(p.with_name(p.name.replace(".html.gz", f".prev{int(time.time())}.html.gz")))
        p.write_bytes(gzip.compress(body.encode("utf-8")))
    else:
        err = err or body[:300]
    _log(db, url, country, status, len(body), ms, err)
    return status, body, p


WAYBACK_INTERVAL = 1.05


def wayback_cdx(url: str, start="2023", end="2025", db=None) -> list[dict]:
    params = {"url": url, "from": start, "to": end, "output": "json",
              "fl": "timestamp,original,statuscode,digest,mimetype",
              "filter": "statuscode:200", "collapse": "digest"}
    t0 = time.monotonic()
    r = _get("https://web.archive.org/cdx/search/cdx", params=params,
             throttle_key="archive.org", interval=WAYBACK_INTERVAL, retries=5, backoff=10)
    _log(db, f"CDX:{url}", None, r.status_code, len(r.content), int((time.monotonic() - t0) * 1000), None)
    if r.status_code != 200 or not r.text.strip():
        return []
    rows = r.json()
    if not rows:
        return []
    head = rows[0]
    return [dict(zip(head, row)) for row in rows[1:]]


def fetch_wayback(timestamp: str, original: str, db=None) -> tuple[int, str, Path]:
    url = f"https://web.archive.org/web/{timestamp}id_/{original}"
    p = raw_path("wayback", url, None, day=timestamp[:8])
    if p.exists():
        return 200, gzip.decompress(p.read_bytes()).decode("utf-8", "replace"), p
    t0 = time.monotonic()
    err = None
    try:
        r = _get(url, throttle_key="archive.org", interval=WAYBACK_INTERVAL, retries=5, backoff=10, timeout=60)
        status, body = r.status_code, r.text
    except RuntimeError as e:
        status, body, err = 0, "", str(e)
    if status == 200:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(gzip.compress(body.encode("utf-8")))
    _log(db, url, None, status, len(body), int((time.monotonic() - t0) * 1000), err)
    return status, body, p


def fetch_json(url: str, params=None, source="api", db=None):
    t0 = time.monotonic()
    r = _get(url, params=params, throttle_key=urlparse(url).netloc, interval=0.5)
    _log(db, url, None, r.status_code, len(r.content), int((time.monotonic() - t0) * 1000), None)
    p = raw_path(source, r.url, None)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.compress(r.content))
    r.raise_for_status()
    return r.json()
