from pathlib import Path
import streamlit as st
from components import logic as L

CSS = Path(__file__).resolve().parent.parent / "styles" / "main.css"
PROFILE_NAME = {"test": "Тестовый режим", "main": "Основной режим"}


def load_css():
    st.markdown(f"<style>{CSS.read_text(encoding='utf8')}</style>", unsafe_allow_html=True)


def tile(col, value, label):
    col.markdown(f'<div class="tile"><b>{value}</b><span>{label}</span></div>', unsafe_allow_html=True)


def chip(status):
    st.markdown(f'<span class="chip chip-{status}">{L.STATUS_LABEL[status]}</span>', unsafe_allow_html=True)


def question_card(q, idx=None, total=None, status=None):
    head = f'<span class="muted">Вопрос {q["id"]}'
    if idx is not None:
        head += f" · {idx + 1} из {total}"
    head += "</span>"
    if status:
        head += f' <span class="chip chip-{status}">{L.STATUS_LABEL[status]}</span>'
    st.markdown(f'<div class="card">{head}<div class="card-q">{q["title"]}</div></div>', unsafe_allow_html=True)


def answer_box(q, fmt, height=380):
    """Ответ в прокручиваемом блоке, чтобы кнопки оценки оставались на экране."""
    with st.container(height=height, border=True):
        if fmt == "Краткий":
            st.markdown("\n".join("- " + s for s in q["short"]))
        else:
            st.markdown(q["full"])
            if q["source_note"]:
                st.caption(q["source_note"])
        if q["conflicts"]:
            st.warning("По этому вопросу варианты ответов расходятся — см. раздел «Вопросы → Расхождения».")


def fmt_toggle(key="fmt"):
    st.session_state.setdefault(key, "Полный")
    return st.segmented_control("Ответ", ["Краткий", "Полный"], key=key, label_visibility="collapsed") or "Полный"


def rating_buttons(prefix):
    """Возвращает 'know' / 'repeat' / 'dont' или None."""
    c = st.columns(3)
    for col, (key, label, kind) in zip(c, [("know", "Знаю", "primary"), ("repeat", "Нужно повторить", "secondary"), ("dont", "Не знаю", "secondary")]):
        if col.button(label, key=f"{prefix}_{key}", use_container_width=True, type=kind):
            return key
    return None
