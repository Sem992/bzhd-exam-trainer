from pathlib import Path
from streamlit.testing.v1 import AppTest
from database import db

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def fresh():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()


def test_first_run_chooser_then_home():
    at = fresh()
    assert not at.exception
    assert [b.label for b in at.button] == ["Протестировать сайт", "Начать подготовку"]
    click(at, "Начать подготовку")
    assert db.get_profile() == "main" and not at.exception
    assert any("БЖД — подготовка" in t.value for t in at.title)


def test_chooser_not_shown_again():
    db.set_profile("test")
    at = fresh()
    assert not at.exception and "Протестировать сайт" not in [b.label for b in at.button]
    assert any("Тестовый режим" in m.value for m in at.markdown)


def test_learn_flow_saves_rating():
    db.set_profile("main")
    at = fresh()
    click(at, "Начать обучение")
    assert not at.exception
    click(at, "Показать ответ")
    click(at, "Знаю")
    s = db.get_qstats("main")
    assert s[1]["know_n"] == 1 and s[1]["views"] == 1 and db.get_qstats("test") == {}
