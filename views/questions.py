import streamlit as st
from components import logic as L
from database import db


def render():
    st.title("Вопросы")
    view = st.segmented_control("Раздел", ["Все вопросы", "Расхождения в источниках"], default="Все вопросы",
                                key="q_view", label_visibility="collapsed") or "Все вопросы"
    if view == "Расхождения в источниках":
        return conflicts()
    stats = db.get_qstats(st.session_state.profile)
    c1, c2 = st.columns([3, 2])
    text = c1.text_input("Поиск", placeholder="Поиск по вопросам и ответам", label_visibility="collapsed").lower().strip()
    flt = c2.selectbox("Статус", ["Все", *L.STATUS_LABEL.values()], label_visibility="collapsed")
    for q in L.questions():
        stt = L.status(stats, q["id"])
        if flt != "Все" and L.STATUS_LABEL[stt] != flt:
            continue
        if text and text not in (q["title"] + q["full"]).lower():
            continue
        with st.expander(f"{q['id']}. {q['title']}"):
            fmt = st.segmented_control("Формат", ["Краткий", "Полный"], key=f"qf{q['id']}", label_visibility="collapsed")
            if fmt == "Краткий":
                st.markdown("\n".join("- " + s for s in q["short"]))
            else:
                st.markdown(q["full"])
                if q["source_note"]:
                    st.caption(q["source_note"])
            if q["conflicts"]:
                st.warning("Варианты ответов расходятся: " + ", ".join(q["conflicts"]) + " (см. «Расхождения в источниках»).")
            st.caption(f"Статус: {L.STATUS_LABEL[stt]}")
            with st.expander("Исходный текст варианта 1"):
                st.markdown(q["variant1"])


def conflicts():
    st.markdown("Здесь собрано то, где два файла с ответами противоречат друг другу или где источник сам просит проверить данные. Ничего не исправлено молча: решите, какому варианту верить, или уточните у преподавателя.")
    for c in L.load("conflicts"):
        kind = "Противоречие" if c["type"] == "conflict" else "Требует проверки"
        with st.expander(f"[{c['id']}] Вопрос {c['qid']}: {c['topic']} — {kind}"):
            st.markdown(f"**Вариант 1:** {c['v1']}")
            st.markdown(f"**Вариант 2:** {c['v2']}")
            st.info(c["note"])
