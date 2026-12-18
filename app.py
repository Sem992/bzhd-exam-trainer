import streamlit as st

st.set_page_config(page_title="БЖД — подготовка к экзамену", page_icon="📘", layout="wide", initial_sidebar_state="collapsed")

from components import nav
from components.ui import load_css, PROFILE_NAME
from database import db
from views import home, questions, train, practice, exam, stats, settings

load_css()
if "profile" not in st.session_state:
    st.session_state.profile = db.get_profile()

if st.session_state.profile is None:
    st.title("БЖД — подготовка к экзамену")
    st.markdown("Выберите, как начать. Режим можно будет сменить в настройках: данные режимов хранятся раздельно.")
    a, b = st.columns(2)
    for col, (label, prof, kind, hint) in zip((a, b), [
            ("Протестировать сайт", "test", "secondary", "Проверить все функции. Результаты не попадут в основной прогресс."),
            ("Начать подготовку", "main", "primary", "Чистый основной режим для настоящей подготовки.")]):
        col.caption(hint)
        if col.button(label, type=kind, use_container_width=True):
            db.set_profile(prof)
            st.session_state.profile = prof
            st.rerun()
    st.stop()

nav.PAGES.update({
    "home": st.Page(home.render, title="Главная", url_path="home", default=True),
    "questions": st.Page(questions.render, title="Вопросы", url_path="questions"),
    "train": st.Page(train.render, title="Тренировка", url_path="train"),
    "practice": st.Page(practice.render, title="Практика", url_path="practice"),
    "exam": st.Page(exam.render, title="Экзамен", url_path="exam"),
    "stats": st.Page(stats.render, title="Статистика", url_path="stats"),
    "settings": st.Page(settings.render, title="Настройки", url_path="settings"),
})
p = st.session_state.profile
page = st.navigation(list(nav.PAGES.values()), position="hidden")
# своё меню: верхнее меню Streamlit на телефоне прячется в боковую панель
c1, c2 = st.columns([6.3, 1.5], vertical_alignment="center")
if st.session_state.get("_nav_page") != page.title:  # не затирать клик пользователя
    st.session_state["nav"], st.session_state["_nav_page"] = page.title, page.title
choice = c1.pills("Разделы", [x.title for x in nav.PAGES.values()], key="nav", label_visibility="collapsed")
with c2.popover(PROFILE_NAME[p], use_container_width=True):
    other = "main" if p == "test" else "test"
    st.caption("Данные режимов хранятся раздельно.")
    if st.button(f"Переключиться: {PROFILE_NAME[other].lower()}", use_container_width=True):
        settings.switch(other)
        st.rerun()
if choice and choice != page.title:
    st.switch_page(next(x for x in nav.PAGES.values() if x.title == choice))
if p == "test":
    st.markdown('<div class="banner-test"><b>Тестовый режим.</b> Всё, что вы делаете здесь, хранится отдельно и не попадёт в основной прогресс.</div>', unsafe_allow_html=True)
page.run()
