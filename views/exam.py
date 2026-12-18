import streamlit as st
from components import logic as L
from database import db

SELF = {"Готов(а)": 100, "Нужно повторить": 50, "Не готов(а)": 0}


def render():
    st.title("Экзамен")
    p, ss = st.session_state.profile, st.session_state
    if "ticket" not in ss:
        st.markdown("Билет: два разных теоретических вопроса и одна практическая задача. Сначала ответьте сами, потом откройте эталон.")
        if st.button("Взять билет", type="primary", use_container_width=True):
            ss.ticket, ss.exam_open, ss.exam_saved = L.build_ticket(), False, False
            st.rerun()
        history(p)
        return
    t = ss.ticket
    st.markdown(f"**Билет {t['ticket_id']}**")
    qs = [L.question(i) for i in t["qids"]]
    task = L.task(t["pid"])
    for n, q in enumerate(qs, 1):
        st.markdown(f'<div class="card"><span class="muted">Теоретический вопрос {n}</span><div class="card-q">{q["title"]}</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="card"><span class="muted">Практическая задача</span><div class="card-q">{task["title"]}</div><p style="margin:.5rem 0 0">{task["statement"]}</p></div>', unsafe_allow_html=True)
    if not ss.exam_open:
        if st.button("Показать эталонные ответы", type="primary", use_container_width=True):
            ss.exam_open = True
            st.rerun()
        return
    for q in qs:
        with st.expander(f"Ответ: {q['title'][:80]}", expanded=False):
            st.markdown(q["full"])
    with st.expander("Решение задачи", expanded=False):
        st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(task["steps"], 1)))
        st.success(task["answer"])
    if not ss.exam_saved:
        st.markdown("**Оцените свою подготовку**")
        c = st.columns(3)
        for col, (label, score) in zip(c, SELF.items()):
            if col.button(label, key=f"self{score}", use_container_width=True):
                db.save_result(p, "exam", score, {"ticket_id": t["ticket_id"], "qids": t["qids"], "pid": t["pid"], "self": label})
                ss.exam_saved = True
                st.rerun()
    else:
        st.success("Результат сохранён.")
        if st.button("Новый билет", type="primary", use_container_width=True):
            del ss["ticket"]
            st.rerun()


def history(p):
    rows = db.get_results(p, "exam")[:10]
    if rows:
        st.subheader("История экзаменов")
        st.dataframe([{"Дата": L.fmt_ts(r["ts"]), "Билет": r["payload"]["ticket_id"], "Вопросы": ", ".join(map(str, r["payload"]["qids"])),
                       "Задача": r["payload"]["pid"], "Самооценка": r["payload"]["self"]} for r in rows], hide_index=True, use_container_width=True)
