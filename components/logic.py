"""Чистая логика без Streamlit: загрузка данных, статусы, выбор вопросов, тесты, билеты."""
import json
import random
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime

DATA = Path(__file__).resolve().parent.parent / "data"
LOCAL_TZ = ZoneInfo("Asia/Yekaterinburg")
WEIGHTS = {None: 3, "know": 1, "repeat": 4, "dont": 6}  # чем хуже знаю, тем чаще показывать
STATUS_LABEL = {"new": "Не изучен", "know": "Знаю", "repeat": "Нужно повторить", "dont": "Не знаю"}


@lru_cache(maxsize=None)
def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf8"))


def questions():
    return load("questions")


def question(qid):
    return next(q for q in questions() if q["id"] == qid)


def task(pid):
    return next(t for t in load("practice") if t["id"] == pid)


def status(stats, qid):
    r = stats.get(qid)
    return (r["last_rating"] if r and r["last_rating"] else "new")


def summary(stats):
    total = len(questions())
    st = [status(stats, q["id"]) for q in questions()]
    known, repeat, dont = st.count("know"), st.count("repeat"), st.count("dont")
    return {"total": total, "known": known, "need_repeat": repeat + dont, "new": st.count("new"),
            "percent": round(100 * known / total) if total else 0}


def pick_weighted(stats, rng=random, exclude=None):
    ids = [q["id"] for q in questions() if q["id"] != exclude]
    w = [WEIGHTS[None if status(stats, i) == "new" else status(stats, i)] for i in ids]
    return rng.choices(ids, weights=w, k=1)[0]


def next_to_study(stats):
    """Первый вопрос, который ещё не оценён; иначе первый, требующий повторения; иначе первый."""
    qs = [q["id"] for q in questions()]
    for want in ("new", ("repeat", "dont")):
        for i, qid in enumerate(qs):
            s = status(stats, qid)
            if s == want or (isinstance(want, tuple) and s in want):
                return i
    return 0


def build_test(n, rng=random):
    pool = load("tests")
    items = rng.sample(pool, min(n, len(pool)))
    out = []
    for it in items:
        opts = [it["correct"], *it["wrong"]]
        rng.shuffle(opts)
        out.append({"id": it["id"], "qid": it["qid"], "question": it["question"], "options": opts,
                    "correct": it["correct"]})
    return out


def build_ticket(rng=random):
    a, b = rng.sample([q["id"] for q in questions()], 2)
    p = rng.choice(load("practice"))["id"]
    return {"ticket_id": f"{a}-{b}-{p}", "qids": [a, b], "pid": p}


def fmt_ts(iso):
    return datetime.fromisoformat(iso).astimezone(LOCAL_TZ).strftime("%d.%m.%Y %H:%M")
