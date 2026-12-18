import random
import streamlit as st
from components import logic as L
from database import db

MODES = ["Изучить решение", "Решить самостоятельно", "Случайная задача"]


def show_task(t, solution):
    kind = "условие и числа из источника" if t["kind"] == "example" else "типовое условие, решение по правилам источника"
    st.markdown(f'<div class="card"><span class="tag">{t["topic"]}</span> <span class="muted">· {kind}</span>'
                f'<div class="card-q" style="margin-top:.4rem">{t["title"]}</div><p style="margin:.6rem 0 0">{t["statement"]}</p></div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.markdown("**Исходные данные**\n" + "\n".join(f"- {g}" for g in t["given"]))
    c2.markdown(f"**Найти:** {t['find']}")
    if not solution:
        return
    st.markdown("**Решение**")
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(t["steps"], 1)))
    if t["formulas"]:
        st.markdown("**Формулы**\n" + "\n".join(f"- {f}" for f in t["formulas"]))
    st.success(f"**Ответ:** {t['answer']}")
    st.caption(f"Обоснование: {t['justification']}")


def render():
    st.title("Практические задачи")
    p, ss = st.session_state.profile, st.session_state
    tasks = L.load("practice")
    mode = st.segmented_control("Режим", MODES, key="pr_mode", label_visibility="collapsed") or MODES[0]
    pstats = db.get_pstats(p)
    if mode == "Случайная задача":
        if "pr_rand" not in ss:
            ss.pr_rand = random.choice(tasks)["id"]
        t = L.task(ss.pr_rand)
    else:
        i = st.selectbox("Задача", range(len(tasks)), format_func=lambda k: tasks[k]["title"], key="pr_sel")
        t = tasks[i]
    key = f"{mode}-{t['id']}"
    if mode == "Изучить решение":
        show_task(t, True)
        if st.button("Отметить как изученную", type="primary", use_container_width=True):
            db.record_practice(p, t["id"], "studied")
            st.toast("Засчитано")
            st.rerun()
    else:
        shown = ss.get("pr_shown") == key
        show_task(t, shown)
        if not shown:
            if st.button("Показать решение", type="primary", use_container_width=True):
                db.record_practice(p, t["id"], "attempts")
                ss.pr_shown = key
                st.rerun()
        elif mode == "Случайная задача":
            if st.button("Другая задача", type="primary", use_container_width=True):
                ss.pr_rand = random.choice([x for x in tasks if x["id"] != t["id"]])["id"]
                ss.pr_shown = None
                st.rerun()
        if mode == "Случайная задача" and not shown:
            if st.button("Сменить задачу", use_container_width=True):
                ss.pr_rand = random.choice([x for x in tasks if x["id"] != t["id"]])["id"]
                st.rerun()
    r = pstats.get(t["id"])
    st.caption(f"Изучено раз: {r['studied'] if r else 0} · самостоятельных попыток: {r['attempts'] if r else 0}")
