import streamlit as st
from components import logic as L
from components.ui import tile
from database import db


def render():
    st.title("Статистика")
    p = st.session_state.profile
    stats, ps = db.get_qstats(p), db.get_pstats(p)
    s = L.summary(stats)
    c = st.columns(4)
    tile(c[0], s["total"], "всего вопросов")
    tile(c[1], s["known"], "изучено")
    tile(c[2], s["need_repeat"], "нужно повторить")
    tile(c[3], s["new"], "не изучено")
    st.markdown(f"**Освоение теории: {s['percent']} %**")
    st.progress(s["percent"] / 100)

    tests, exams = db.get_results(p, "test"), db.get_results(p, "exam")
    st.subheader("Тесты и экзамены")
    a = st.columns(3)
    tile(a[0], len(tests), "тестов пройдено")
    tile(a[1], f"{round(sum(t['score'] for t in tests) / len(tests))} %" if tests else "—", "средний результат")
    tile(a[2], len(exams), "экзаменов пройдено")
    if exams:
        st.markdown("**Последние экзамены**")
        st.dataframe([{"Дата": L.fmt_ts(r["ts"]), "Билет": r["payload"]["ticket_id"], "Самооценка": r["payload"]["self"]} for r in exams[:5]],
                     hide_index=True, use_container_width=True)
    if tests:
        st.markdown("**Последние тесты**")
        st.dataframe([{"Дата": L.fmt_ts(r["ts"]), "Правильно": f"{r['payload']['correct']} из {r['payload']['total']}", "Результат": f"{round(r['score'])} %"} for r in tests[:5]],
                     hide_index=True, use_container_width=True)

    tasks = L.load("practice")
    done = sum(1 for t in tasks if ps.get(t["id"]) and (ps[t["id"]]["studied"] or ps[t["id"]]["attempts"]))
    st.subheader("Практические задачи")
    st.markdown(f"Проработано задач: **{done} из {len(tasks)}**")
    st.progress(done / len(tasks))
    with st.expander("По задачам"):
        st.dataframe([{"Задача": t["title"], "Изучено": ps[t["id"]]["studied"] if t["id"] in ps else 0,
                       "Попыток": ps[t["id"]]["attempts"] if t["id"] in ps else 0,
                       "Последний раз": L.fmt_ts(ps[t["id"]]["last_ts"]) if t["id"] in ps else "—"} for t in tasks], hide_index=True, use_container_width=True)
    with st.expander("По вопросам"):
        st.dataframe([{"№": q["id"], "Вопрос": q["title"][:80], "Статус": L.STATUS_LABEL[L.status(stats, q["id"])],
                       "Просмотры": stats[q["id"]]["views"] if q["id"] in stats else 0,
                       "Знаю": stats[q["id"]]["know_n"] if q["id"] in stats else 0,
                       "Повторить": stats[q["id"]]["repeat_n"] if q["id"] in stats else 0,
                       "Не знаю": stats[q["id"]]["dont_n"] if q["id"] in stats else 0,
                       "Последний раз": L.fmt_ts(stats[q["id"]]["last_ts"]) if q["id"] in stats else "—"} for q in L.questions()],
                     hide_index=True, use_container_width=True)
