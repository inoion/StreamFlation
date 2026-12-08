import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "streamflation.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS services(service_id TEXT PRIMARY KEY, name TEXT, category TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS countries(iso2 TEXT PRIMARY KEY, name TEXT, currency TEXT, region TEXT, income_group TEXT);
CREATE TABLE IF NOT EXISTS plans(plan_id TEXT PRIMARY KEY, service_id TEXT, plan_name TEXT, tier_rank INTEGER,
  has_ads INTEGER, billing_period TEXT);
CREATE TABLE IF NOT EXISTS prices(price_id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id TEXT, iso2 TEXT,
  observed_date TEXT, source TEXT, source_url TEXT, snapshot_timestamp TEXT, amount_local REAL, currency TEXT,
  tax_included TEXT, promo_flag INTEGER DEFAULT 0, raw_path TEXT, parse_confidence REAL, notes TEXT,
  plan_label_raw TEXT,
  UNIQUE(plan_id, iso2, observed_date, source));
CREATE TABLE IF NOT EXISTS not_shown(service_id TEXT, iso2 TEXT, observed_date TEXT, source TEXT, source_url TEXT,
  reason TEXT, raw_path TEXT, UNIQUE(service_id, iso2, observed_date, source, source_url));
CREATE TABLE IF NOT EXISTS fx_rates(date TEXT, currency TEXT, rate_to_usd REAL, source TEXT, PRIMARY KEY(date, currency));
CREATE TABLE IF NOT EXISTS cpi(iso2 TEXT, period TEXT, value REAL, source TEXT, PRIMARY KEY(iso2, period, source));
CREATE TABLE IF NOT EXISTS ppp(iso2 TEXT, year INTEGER, factor REAL, source TEXT, PRIMARY KEY(iso2, year, source));
CREATE TABLE IF NOT EXISTS fetch_log(id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT, country TEXT, status INTEGER,
  bytes INTEGER, ms INTEGER, error TEXT, ts TEXT);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=120)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con
