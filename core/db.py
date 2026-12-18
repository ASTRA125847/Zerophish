import json
import os
import sqlite3
import threading
import time

from .catalog import SITES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "phishgui.db")

_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS sites (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    slug        TEXT UNIQUE NOT NULL,
    name        TEXT NOT NULL,
    url         TEXT NOT NULL,
    category    TEXT DEFAULT 'custom',
    color       TEXT DEFAULT '#2563eb',
    domain      TEXT DEFAULT '',
    enabled     INTEGER DEFAULT 1,
    views       INTEGER DEFAULT 0,
    hits        INTEGER DEFAULT 0,
    snapshot_at INTEGER DEFAULT 0,
    final_url   TEXT DEFAULT '',
    created_at  INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS visits (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    sid       TEXT NOT NULL,
    site_id   INTEGER NOT NULL,
    ip        TEXT DEFAULT '',
    ua        TEXT DEFAULT '',
    referer   TEXT DEFAULT '',
    page      TEXT DEFAULT '',
    status    TEXT DEFAULT 'active',
    started   INTEGER DEFAULT 0,
    last_seen INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS creds (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id    INTEGER NOT NULL,
    sid        TEXT DEFAULT '',
    username   TEXT DEFAULT '',
    password   TEXT DEFAULT '',
    extra      TEXT DEFAULT '{}',
    page       TEXT DEFAULT '',
    ip         TEXT DEFAULT '',
    ua         TEXT DEFAULT '',
    created    INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_visits_site ON visits(site_id, last_seen);
CREATE INDEX IF NOT EXISTS ix_creds_site  ON creds(site_id, created);
"""


def conn():
    if not hasattr(_local, "c"):
        c = sqlite3.connect(DB_PATH, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        _local.c = c
    return _local.c


def init():
    c = conn()
    c.executescript(SCHEMA)
    now = int(time.time())
    for slug, name, url, cat, color, domain in SITES:
        c.execute(
            "INSERT OR IGNORE INTO sites (slug,name,url,category,color,domain,enabled,created_at)"
            " VALUES (?,?,?,?,?,?,1,?)",
            (slug, name, url, cat, color, domain, now),
        )
    c.commit()


# ---------- sites ----------
def all_sites(only_enabled=False):
    q = "SELECT * FROM sites"
    if only_enabled:
        q += " WHERE enabled=1"
    q += " ORDER BY category, name"
    return conn().execute(q).fetchall()


def site_by_slug(slug):
    return conn().execute("SELECT * FROM sites WHERE slug=?", (slug,)).fetchone()


def site_by_id(sid):
    return conn().execute("SELECT * FROM sites WHERE id=?", (sid,)).fetchone()


def add_site(slug, name, url, category="custom", color="#2563eb", domain=""):
    conn().execute(
        "INSERT INTO sites (slug,name,url,category,color,domain,enabled,created_at) VALUES (?,?,?,?,?,?,1,?)",
        (slug, name, url, category, color, domain, int(time.time())),
    )
    conn().commit()


def delete_site(sid):
    c = conn()
    c.execute("DELETE FROM creds WHERE site_id=?", (sid,))
    c.execute("DELETE FROM visits WHERE site_id=?", (sid,))
    c.execute("DELETE FROM sites WHERE id=?", (sid,))
    c.commit()


def toggle_site(sid):
    c = conn()
    c.execute("UPDATE sites SET enabled = 1 - enabled WHERE id=?", (sid,))
    c.commit()


def mark_snapshot(sid, final_url):
    c = conn()
    c.execute("UPDATE sites SET snapshot_at=?, final_url=? WHERE id=?", (int(time.time()), final_url, sid))
    c.commit()


def bump_views(sid):
    c = conn()
    c.execute("UPDATE sites SET views = views + 1 WHERE id=?", (sid,))
    c.commit()


# ---------- visits ----------
def touch_visit(sid, ip, ua, referer, page):
    c = conn()
    now = int(time.time())
    row = c.execute(
        "SELECT id FROM visits WHERE sid=? AND site_id=? ORDER BY id DESC LIMIT 1", (sid, sid and page and 0 or 0)
    ).fetchone()
    c.execute(
        "INSERT INTO visits (sid,site_id,ip,ua,referer,page,status,started,last_seen)"
        " VALUES (?,?,?,?,?,?, 'active', ?, ?)",
        (sid, sid, ip, ua, referer, page, now, now),
    )
    c.commit()


def active_visits(window):
    cutoff = int(time.time()) - window
    return conn().execute(
        "SELECT v.*, s.name, s.slug FROM visits v JOIN sites s ON s.id=v.site_id"
        " WHERE v.last_seen > ? ORDER BY v.last_seen DESC LIMIT 300",
        (cutoff,),
    ).fetchall()


def active_counts(window):
    cutoff = int(time.time()) - window
    rows = conn().execute(
        "SELECT site_id, COUNT(*) n FROM visits WHERE last_seen > ? GROUP BY site_id", (cutoff,)
    ).fetchall()
    return {r["site_id"]: r["n"] for r in rows}


def mark_captured(sid, site_id):
    c = conn()
    c.execute("UPDATE visits SET status='captured' WHERE sid=? AND site_id=?", (sid, site_id))
    c.commit()


# ---------- creds ----------
def add_cred(site_id, sid, username, password, extra, page, ip, ua):
    c = conn()
    c.execute(
        "INSERT INTO creds (site_id,sid,username,password,extra,page,ip,ua,created)"
        " VALUES (?,?,?,?,?,?,?,?,?)",
        (site_id, sid, username, password, json.dumps(extra), page, ip, ua, int(time.time())),
    )
    c.execute("UPDATE sites SET hits = hits + 1 WHERE id=?", (site_id,))
    c.commit()
    return c.execute("SELECT last_insert_rowid() AS i").fetchone()["i"]


def recent_dupe(site_id, username, password, seconds=6):
    cutoff = int(time.time()) - seconds
    return conn().execute(
        "SELECT id FROM creds WHERE site_id=? AND username=? AND password=? AND created>? LIMIT 1",
        (site_id, username, password, cutoff),
    ).fetchone()


def creds(limit=200, site_id=None, q=None):
    sql = ("SELECT c.*, s.name, s.slug FROM creds c JOIN sites s ON s.id=c.site_id")
    args, where = [], []
    if site_id:
        where.append("c.site_id=?")
        args.append(site_id)
    if q:
        where.append("(c.username LIKE ? OR c.password LIKE ? OR c.ip LIKE ?)")
        args += [f"%{q}%"] * 3
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY c.id DESC LIMIT ?"
    args.append(limit)
    return conn().execute(sql, args).fetchall()


def totals():
    c = conn()
    return {
        "sites": c.execute("SELECT COUNT(*) n FROM sites WHERE enabled=1").fetchone()["n"],
        "creds": c.execute("SELECT COUNT(*) n FROM creds").fetchone()["n"],
        "views": c.execute("SELECT COALESCE(SUM(views),0) n FROM sites").fetchone()["n"],
        "ips": c.execute("SELECT COUNT(DISTINCT ip) n FROM visits").fetchone()["n"],
    }