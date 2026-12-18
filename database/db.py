"""SQLite-хранилище прогресса. Профили 'test' и 'main' разделены колонкой profile.
Намеренно нет ни одной функции удаления или сброса данных; восстановление из копии только объединяет данные."""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROFILES = ("test", "main")
RATINGS = ("know", "repeat", "dont")
FORMAT = "bzhd-progress"
_DEFAULT = Path(__file__).with_name("progress.sqlite3")

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS qstats(
  profile TEXT, qid INTEGER, views INTEGER DEFAULT 0,
  know_n INTEGER DEFAULT 0, repeat_n INTEGER DEFAULT 0, dont_n INTEGER DEFAULT 0,
  last_ts TEXT, last_rating TEXT, PRIMARY KEY(profile, qid));
CREATE TABLE IF NOT EXISTS pstats(
  profile TEXT, pid TEXT, studied INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0,
  last_ts TEXT, PRIMARY KEY(profile, pid));
CREATE TABLE IF NOT EXISTS results(
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile TEXT, kind TEXT, ts TEXT, score REAL, payload TEXT,
  UNIQUE(profile, kind, ts));
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _conn():
    path = Path(os.environ.get("BZHD_DB", _DEFAULT))
    c = sqlite3.connect(path, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def _check(profile):
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile!r}")


def _exec(sql, args=()):
    with closing(_conn()) as c, c:
        c.execute(sql, args)


def _all(sql, args=()):
    with closing(_conn()) as c:
        return [dict(r) for r in c.execute(sql, args)]


# --- профиль ---
def get_profile():
    r = _all("SELECT value FROM settings WHERE key='profile'")
    return r[0]["value"] if r and r[0]["value"] in PROFILES else None


def set_profile(profile):
    _check(profile)
    _exec("INSERT INTO settings VALUES('profile',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (profile,))


# --- вопросы ---
def _bump(profile, qid, col, rating=None):
    _check(profile)
    t = now()
    _exec(f"INSERT INTO qstats(profile,qid,{col},last_ts,last_rating) VALUES(?,?,1,?,?) "
          f"ON CONFLICT(profile,qid) DO UPDATE SET {col}={col}+1,last_ts=excluded.last_ts,"
          f"last_rating=COALESCE(excluded.last_rating,last_rating)", (profile, qid, t, rating))


def record_view(profile, qid):
    _bump(profile, qid, "views")


def rate_question(profile, qid, rating):
    if rating not in RATINGS:
        raise ValueError(rating)
    _bump(profile, qid, f"{rating}_n", rating)


def get_qstats(profile):
    _check(profile)
    return {r["qid"]: r for r in _all("SELECT * FROM qstats WHERE profile=?", (profile,))}


# --- практика ---
def record_practice(profile, pid, field):
    _check(profile)
    if field not in ("studied", "attempts"):
        raise ValueError(field)
    _exec(f"INSERT INTO pstats(profile,pid,{field},last_ts) VALUES(?,?,1,?) "
          f"ON CONFLICT(profile,pid) DO UPDATE SET {field}={field}+1,last_ts=excluded.last_ts", (profile, pid, now()))


def get_pstats(profile):
    _check(profile)
    return {r["pid"]: r for r in _all("SELECT * FROM pstats WHERE profile=?", (profile,))}


# --- результаты тестов и экзаменов ---
def save_result(profile, kind, score, payload):
    _check(profile)
    if kind not in ("test", "exam"):
        raise ValueError(kind)
    t = now()
    # одна и та же секунда: сдвигаем, чтобы не потерять запись
    while _all("SELECT 1 FROM results WHERE profile=? AND kind=? AND ts=?", (profile, kind, t)):
        t = (datetime.fromisoformat(t) + timedelta(seconds=1)).isoformat()
    _exec("INSERT INTO results(profile,kind,ts,score,payload) VALUES(?,?,?,?,?)",
          (profile, kind, t, score, json.dumps(payload, ensure_ascii=False)))


def get_results(profile, kind):
    _check(profile)
    rows = _all("SELECT * FROM results WHERE profile=? AND kind=? ORDER BY ts DESC", (profile, kind))
    for r in rows:
        r["payload"] = json.loads(r["payload"])
    return rows


# --- резервная копия ---
def export_backup():
    out = {"format": FORMAT, "version": 1, "exported": now(), "profiles": {}}
    for p in PROFILES:
        res = _all("SELECT kind,ts,score,payload FROM results WHERE profile=? ORDER BY ts", (p,))
        for r in res:
            r["payload"] = json.loads(r["payload"])
        out["profiles"][p] = {
            "qstats": _all("SELECT qid,views,know_n,repeat_n,dont_n,last_ts,last_rating FROM qstats WHERE profile=?", (p,)),
            "pstats": _all("SELECT pid,studied,attempts,last_ts FROM pstats WHERE profile=?", (p,)),
            "results": res}
    return out


def import_backup(data):
    """Объединяет копию с текущими данными: ничего не стирает.
    Строка статистики заменяется только если в копии она новее (last_ts). Результаты добавляются, если их ещё нет."""
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("profiles"), dict):
        raise ValueError("Это не файл резервной копии прогресса BZhD Exam Trainer.")
    added = {"qstats": 0, "pstats": 0, "results": 0}
    with closing(_conn()) as c, c:
        for p, body in data["profiles"].items():
            if p not in PROFILES:
                continue
            for r in body.get("qstats", []):
                cur = c.execute("SELECT last_ts FROM qstats WHERE profile=? AND qid=?", (p, int(r["qid"]))).fetchone()
                if cur is None or (r.get("last_ts") or "") > (cur["last_ts"] or ""):
                    c.execute("INSERT OR REPLACE INTO qstats VALUES(?,?,?,?,?,?,?,?)",
                              (p, int(r["qid"]), int(r["views"]), int(r["know_n"]), int(r["repeat_n"]), int(r["dont_n"]),
                               r.get("last_ts"), r.get("last_rating")))
                    added["qstats"] += 1
            for r in body.get("pstats", []):
                cur = c.execute("SELECT last_ts FROM pstats WHERE profile=? AND pid=?", (p, str(r["pid"]))).fetchone()
                if cur is None or (r.get("last_ts") or "") > (cur["last_ts"] or ""):
                    c.execute("INSERT OR REPLACE INTO pstats VALUES(?,?,?,?,?)",
                              (p, str(r["pid"]), int(r["studied"]), int(r["attempts"]), r.get("last_ts")))
                    added["pstats"] += 1
            for r in body.get("results", []):
                if r["kind"] not in ("test", "exam"):
                    continue
                cur = c.execute("INSERT OR IGNORE INTO results(profile,kind,ts,score,payload) VALUES(?,?,?,?,?)",
                                (p, r["kind"], r["ts"], r["score"], json.dumps(r["payload"], ensure_ascii=False)))
                added["results"] += cur.rowcount
    return added
