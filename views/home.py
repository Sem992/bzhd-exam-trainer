import streamlit as st
from components import logic as L, nav
from components.ui import tile, PROFILE_NAME
from database import db


def render():
    p = st.session_state.profile
    stats = db.get_qstats(p)
    s = L.summary(stats)
    st.title("БЖД — подготовка к экзамену")
    st.markdown(f"Личный тренажёр по 30 экзаменационным вопросам и практическим задачам. Сейчас открыт: **{PROFILE_NAME[p].lower()}**.")
    c = st.columns(3)
    tile(c[0], f"{s['percent']} %", "освоение теории")
    tile(c[1], f"{s['known']} из {s['total']}", "вопросов изучено")
    tile(c[2], s["need_repeat"], "нужно повторить")
    st.progress(s["percent"] / 100)
    a, b = st.columns(2)
    if a.button("Начать обучение", type="primary", use_container_width=True):
        st.session_state.learn_idx = 0
        st.session_state.learn_show = False
        st.session_state.train_mode = "Обучение"
        st.switch_page(nav.PAGES["train"])
    if b.button("Продолжить подготовку", use_container_width=True):
        st.session_state.learn_idx = L.next_to_study(stats)
        st.session_state.learn_show = False
        st.session_state.train_mode = "Обучение"
        st.switch_page(nav.PAGES["train"])
    st.caption("«Продолжить» открывает первый вопрос, который ещё не оценён, а когда такие закончатся — первый из тех, что нужно повторить.")
