import random
from components import logic as L
from database import db


def test_data_integrity():
    qs = L.questions()
    assert [q["id"] for q in qs] == list(range(1, 31))
    assert all(q["full"] and q["short"] for q in qs)
    ids = {q["id"] for q in qs}
    for t in L.load("tests"):
        assert t["qid"] in ids and t["correct"] not in t["wrong"] and len(set(t["wrong"])) == 3
    for t in L.load("practice"):
        assert t["steps"] and t["answer"] and t["statement"]
    for c in L.load("conflicts"):
        assert c["qid"] in ids and c["id"] in L.question(c["qid"])["conflicts"]


def test_profiles_independent():
    db.rate_question("test", 1, "know")
    db.record_practice("test", "p01", "studied")
    db.save_result("test", "test", 80, {"x": 1})
    assert db.get_qstats("main") == {} and db.get_pstats("main") == {} and db.get_results("main", "test") == []
    db.rate_question("main", 2, "dont")
    assert list(db.get_qstats("test")) == [1] and L.summary(db.get_qstats("test"))["known"] == 1
    assert L.summary(db.get_qstats("main"))["known"] == 0


def test_rating_counters_and_status():
    for r in ("dont", "repeat", "know"):
        db.rate_question("main", 5, r)
    db.record_view("main", 5)
    s = db.get_qstats("main")[5]
    assert (s["views"], s["know_n"], s["repeat_n"], s["dont_n"], s["last_rating"]) == (1, 1, 1, 1, "know")
    assert L.status(db.get_qstats("main"), 5) == "know"


def test_profile_setting_persists():
    assert db.get_profile() is None
    db.set_profile("main")
    assert db.get_profile() == "main"


def test_backup_roundtrip_never_destroys(tmp_path, monkeypatch):
    db.rate_question("main", 1, "know")
    db.save_result("main", "exam", 50, {"ticket_id": "1-2-p01", "qids": [1, 2], "pid": "p01", "self": "Готов(а)"})
    old = db.export_backup()
    db.rate_question("main", 1, "dont")  # новее, чем копия
    db.import_backup(old)  # восстановление старой копии не должно откатить прогресс
    assert db.get_qstats("main")[1]["dont_n"] == 1
    assert len(db.get_results("main", "exam")) == 1
    monkeypatch.setenv("BZHD_DB", str(tmp_path / "other.sqlite3"))  # чистая база
    db.import_backup(old)
    assert db.get_qstats("main")[1]["know_n"] == 1 and len(db.get_results("main", "exam")) == 1
    assert db.get_qstats("test") == {}
    try:
        db.import_backup({"format": "bad"})
        assert False
    except ValueError:
        pass


def test_no_destructive_api():
    names = [n.lower() for n in dir(db)]
    assert not any(k in n for n in names for k in ("delete", "reset", "drop", "clear", "wipe"))


def test_ticket_has_two_distinct_questions_and_task():
    rng = random.Random(1)
    for _ in range(200):
        t = L.build_ticket(rng)
        assert len(set(t["qids"])) == 2 and L.task(t["pid"])


def test_build_test_options_shuffled_and_valid():
    rng = random.Random(2)
    items = L.build_test(30, rng)
    assert len({i["id"] for i in items}) == 30
    for i in items:
        assert i["correct"] in i["options"] and len(i["options"]) == 4
    firsts = {tuple(L.build_test(5, random.Random(s))[0]["options"]) for s in range(10)}
    assert len(firsts) > 1


def test_weak_questions_picked_more_often():
    db.rate_question("main", 1, "dont")
    for q in range(2, 31):
        db.rate_question("main", q, "know")
    stats = db.get_qstats("main")
    rng = random.Random(3)
    picks = [L.pick_weighted(stats, rng) for _ in range(3000)]
    assert picks.count(1) > 6 * (3000 - picks.count(1)) / 29 / 1.5
    assert L.pick_weighted(stats, rng, exclude=1) != 1


def test_next_to_study():
    assert L.next_to_study({}) == 0
    db.rate_question("main", 1, "know")
    db.rate_question("main", 2, "dont")
    assert L.next_to_study(db.get_qstats("main")) == 2
