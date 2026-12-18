import random
import streamlit as st
from components import logic as L
from components.ui import question_card, answer_box, fmt_toggle, rating_buttons, chip
from database import db

MODES = ["Обучение", "Карточки", "Тест", "Вспоминание"]


def render():
    st.session_state.setdefault("train_mode", "Обучение")
    mode = st.segmented_control("Режим", MODES, key="train_mode", label_visibility="collapsed") or "Обучение"
    {"Обучение": learn, "Карточки": cards, "Тест": test, "Вспоминание": recall}[mode]()


def _rate(qid, rating):
    db.rate_question(st.session_state.profile, qid, rating)


# ---------- Обучение ----------
def learn():
    p = st.session_state.profile
    qs = L.questions()
    ss = st.session_state
    ss.setdefault("learn_idx", 0)
    ss.setdefault("learn_show", False)
    i = ss.learn_idx % len(qs)
    q = qs[i]
    stats = db.get_qstats(p)

    a, b, c = st.columns([1, 1, 2])
    if a.button("← Назад", use_container_width=True, disabled=i == 0):
        ss.learn_idx, ss.learn_show = i - 1, False
        st.rerun()
    if b.button("Вперёд →", use_container_width=True, disabled=i == len(qs) - 1):
        ss.learn_idx, ss.learn_show = i + 1, False
        st.rerun()
    pick = c.selectbox("Перейти к вопросу", range(len(qs)), index=i, format_func=lambda k: f"{qs[k]['id']}. {qs[k]['title'][:60]}", label_visibility="collapsed")
    if pick != i:
        ss.learn_idx, ss.learn_show = pick, False
        st.rerun()
    question_card(q, i, len(qs), L.status(stats, q["id"]))
    if not ss.learn_show:
        if st.button("Показать ответ", type="primary", use_container_width=True):
            db.record_view(p, q["id"])
            ss.learn_show = True
            st.rerun()
        return
    fmt = fmt_toggle("learn_fmt")
    answer_box(q, fmt, 240)
    r = rating_buttons(f"learn{q['id']}")
    if r:
        _rate(q["id"], r)
        ss.learn_idx, ss.learn_show = (i + 1) % len(qs), False
        st.rerun()


# ---------- Карточки ----------
def cards():
    p, ss = st.session_state.profile, st.session_state
    stats = db.get_qstats(p)
    if "card_qid" not in ss:
        ss.card_qid, ss.card_flip = L.pick_weighted(stats), False
    q = L.question(ss.card_qid)
    st.caption("Вопросы, которые вы знаете хуже, выпадают чаще.")
    if not ss.card_flip:
        question_card(q)
        if st.button("Перевернуть карточку", type="primary", use_container_width=True):
            db.record_view(p, q["id"])
            ss.card_flip = True
            st.rerun()
        return
    st.markdown(f'<div class="card"><span class="muted">Ответ · вопрос {q["id"]}</span><div class="card-q">{q["title"]}</div></div>', unsafe_allow_html=True)
    answer_box(q, fmt_toggle("card_fmt"), 340)
    r = rating_buttons(f"card{q['id']}")
    if r:
        _rate(q["id"], r)
        ss.card_qid, ss.card_flip = L.pick_weighted(db.get_qstats(p), exclude=q["id"]), False
        st.rerun()


# ---------- Вспоминание ----------
def recall():
    p, ss = st.session_state.profile, st.session_state
    if "rec_qid" not in ss:
        ss.rec_qid, ss.rec_show, ss.rec_n = L.pick_weighted(db.get_qstats(p)), False, 0
    q = L.question(ss.rec_qid)
    question_card(q)
    text = st.text_area("Ваш ответ", key=f"rec_text_{ss.rec_n}", height=150, placeholder="Сформулируйте ответ своими словами")
    if not ss.rec_show:
        if st.button("Показать правильный ответ", type="primary", use_container_width=True):
            db.record_view(p, q["id"])
            ss.rec_show = True
            st.rerun()
        return
    answer_box(q, fmt_toggle("rec_fmt"), 340)
    st.caption("Сравните со своим ответом и оцените себя сами.")
    r = rating_buttons(f"rec{q['id']}")
    if r:
        _rate(q["id"], r)
        ss.rec_qid, ss.rec_show, ss.rec_n = L.pick_weighted(db.get_qstats(p), exclude=q["id"]), False, ss.rec_n + 1
        st.rerun()


# ---------- Тест ----------
def test():
    p, ss = st.session_state.profile, st.session_state
    if "test" not in ss:
        total = len(L.load("tests"))
        st.markdown("Вопросы выбираются случайно из заранее подготовленной базы, варианты ответов перемешиваются.")
        n = st.slider("Количество вопросов", 5, min(30, total), 10)
        if st.button("Начать тест", type="primary", use_container_width=True):
            ss.test = {"items": L.build_test(n), "i": 0, "answers": [], "chosen": None, "saved": False}
            st.rerun()
        return
    t = ss.test
    items = t["items"]
    if t["i"] >= len(items):
        return test_result(t)
    it = items[t["i"]]
    st.progress(t["i"] / len(items), text=f"Вопрос {t['i'] + 1} из {len(items)}")
    st.markdown(f'<div class="card"><span class="muted">Тема: {L.question(it["qid"])["title"][:90]}</span><div class="card-q">{it["question"]}</div></div>', unsafe_allow_html=True)
    if t["chosen"] is None:
        for k, opt in enumerate(it["options"]):
            if st.button(opt, key=f"opt{t['i']}_{k}", use_container_width=True):
                t["chosen"] = opt
                t["answers"].append({"id": it["id"], "qid": it["qid"], "chosen": opt, "correct": it["correct"], "ok": opt == it["correct"]})
                st.rerun()
        return
    if t["chosen"] == it["correct"]:
        st.success("Верно.")
    else:
        st.error(f"Неверно. Вы выбрали: {t['chosen']}")
        st.info(f"Правильный ответ: {it['correct']}")
    if st.button("Дальше" if t["i"] + 1 < len(items) else "Показать результат", type="primary", use_container_width=True):
        t["i"], t["chosen"] = t["i"] + 1, None
        st.rerun()


def test_result(t):
    ok = sum(a["ok"] for a in t["answers"])
    n = len(t["answers"])
    pct = round(100 * ok / n)
    if not t["saved"]:
        db.save_result(st.session_state.profile, "test", pct, {"correct": ok, "total": n, "answers": t["answers"]})
        t["saved"] = True
    st.subheader("Результат теста")
    c = st.columns(3)
    c[0].metric("Правильно", ok)
    c[1].metric("Неправильно", n - ok)
    c[2].metric("Процент", f"{pct} %")
    wrong = [a for a in t["answers"] if not a["ok"]]
    if wrong:
        with st.expander("Разбор ошибок", expanded=True):
            for a in wrong:
                it = next(x for x in t["items"] if x["id"] == a["id"])
                st.markdown(f"**{it['question']}**  \nВаш ответ: {a['chosen']}  \nВерно: {a['correct']}")
    if st.button("Новый тест", type="primary", use_container_width=True):
        del st.session_state["test"]
        st.rerun()
