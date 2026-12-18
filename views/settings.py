import json
import streamlit as st
from components.ui import PROFILE_NAME
from database import db


def switch(profile):
    db.set_profile(profile)
    st.session_state.clear()
    st.session_state.profile = profile


def render():
    st.title("Настройки")
    p = st.session_state.profile
    st.subheader("Режим")
    st.markdown(f"Сейчас: **{PROFILE_NAME[p]}**. Тестовый и основной режимы хранят данные раздельно и не смешиваются.")
    other = "main" if p == "test" else "test"
    if st.button(f"Переключиться: {PROFILE_NAME[other].lower()}", use_container_width=True):
        switch(other)
        st.rerun()

    st.subheader("Резервная копия прогресса")
    st.caption("В копию входит только прогресс (оба режима); вопросы и ответы лежат в папке data/ и не затрагиваются. На Streamlit Community Cloud база может пропасть при пересоздании окружения, поэтому скачивайте копию после занятий.")
    st.download_button("Скачать резервную копию (JSON)", json.dumps(db.export_backup(), ensure_ascii=False, indent=1),
                       file_name="bzhd-progress-backup.json", mime="application/json", use_container_width=True)
    up = st.file_uploader("Восстановить из резервной копии", type="json")
    if up is not None:
        st.info("Восстановление только добавляет данные: существующая статистика не удаляется, строки заменяются лишь более новыми из файла. Данные каждого режима попадают в тот же режим.")
        if st.button("Восстановить", type="primary"):
            try:
                added = db.import_backup(json.loads(up.getvalue().decode("utf8")))
                st.success(f"Готово. Обновлено строк: вопросы — {added['qstats']}, задачи — {added['pstats']}, новых результатов — {added['results']}.")
            except (ValueError, KeyError, TypeError) as e:
                st.error(f"Не удалось восстановить: {e}")
