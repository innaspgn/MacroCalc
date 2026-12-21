from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

from storage import get_day_workouts, save_day_workouts
from ui_components import render_stat_tiles

WORKOUT_TYPES = ["Силовая", "Кардио", "Ходьба / Шаги", "Растяжка / Йога", "Другое"]

POPULAR_EXERCISES = [
    "— Ввести свое упражнение —",
    "Приседания со штангой",
    "Жим ногами в тренажере",
    "Румынская тяга",
    "Ягодичный мостик",
    "Жим гантелей лежа",
    "Тяга верхнего блока",
    "Тяга гантели в наклоне",
    "Жим гантелей сидя",
    "Сгибания на бицепс",
    "Разгибания на трицепс",
    "Планка / Пресс",
]

MET_BY_TYPE = {
    "Силовая": 5.0,
    "Кардио": 7.5,
    "Ходьба / Шаги": 3.8,
    "Растяжка / Йога": 2.8,
    "Другое": 4.5,
}

def _estimate_burned_kcal(w_type: str, minutes: float, weight_kg: float, rpe: int | None = None) -> int:
    met = MET_BY_TYPE.get(w_type, 4.5)
    if w_type == "Силовая" and rpe is not None:
        met = 3.2 + (int(rpe) * 0.33)
    hours = max(float(minutes or 0), 0.0) / 60.0
    return round(met * max(weight_kg, 40.0) * hours)

def show_workouts_screen(data: dict, go_to):
    if "workout_date" not in st.session_state:
        st.session_state.workout_date = (datetime.now(timezone.utc) + timedelta(hours=5)).date()
    if "wo_form_key" not in st.session_state:
        st.session_state.wo_form_key = 0

    selected_date = st.date_input(
        "Дата тренировки",
        value=st.session_state.workout_date,
        key="workout_date_input",
    )
    st.session_state.workout_date = selected_date
    date_str = selected_date.strftime("%Y-%m-%d")

    weight_kg = float(data.get("profile", {}).get("weight", 60.0) or 60.0)
    day_workouts = list(get_day_workouts(date_str, data))

    total_burned = sum(int(item.get("burned_kcal", 0)) for item in day_workouts)
    total_sets = sum(int(item.get("sets", 0)) for item in day_workouts if item.get("type") == "Силовая")
    total_tonnage = round(
        sum(
            float(item.get("weight", 0)) * int(item.get("sets", 0)) * int(item.get("reps", 0))
            for item in day_workouts
            if item.get("type") == "Силовая"
        )
    )

    render_stat_tiles([
        ("Расход за день", f"~{total_burned} ккал", "с учетом веса и RPE"),
        ("Силовых подходов", f"{total_sets}", "за выбранный день"),
        ("Тоннаж", f"{total_tonnage} кг", "суммарный вес"),
    ])

    tab_day, tab_add, tab_progress = st.tabs([
        "Тренировка дня",
        "Добавить упражнение",
        "Прогресс весов",
    ])

    with tab_day:
        if day_workouts:
            for idx, item in enumerate(day_workouts):
                with st.container(border=True):
                    w_type = item.get("type", "Силовая")
                    name = item.get("name", "Упражнение")
                    burned = int(item.get("burned_kcal", 0))
                    rpe = item.get("rpe", 7)
                    note = item.get("note", "")

                    if w_type == "Силовая":
                        w_kg = item.get("weight", 0)
                        sets = item.get("sets", 0)
                        reps = item.get("reps", 0)
                        details = f"**{w_kg} кг** × **{sets} подх.** × **{reps} повт.** · ~{burned} ккал · RPE {rpe}/10"
                    else:
                        mins = item.get("minutes", 0)
                        dist = item.get("distance_km", 0)
                        steps = item.get("steps", 0)
                        extra = []
                        if mins:
                            extra.append(f"**{mins} мин**")
                        if dist:
                            extra.append(f"{dist} км")
                        if steps:
                            extra.append(f"{steps} шагов")
                        extra.append(f"~{burned} ккал")
                        details = " · ".join(extra)

                    c_info, c_del = st.columns([4, 1], vertical_alignment="center")
                    with c_info:
                        st.markdown(f"**{w_type}**: {name}  \n{details}")
                        if note:
                            st.caption(f"Заметка: {note}")
                    with c_del:
                        if st.button("Удалить", key=f"del_wo_{date_str}_{idx}", use_container_width=True):
                            day_workouts.pop(idx)
                            save_day_workouts(date_str, day_workouts, data)
                            st.rerun()
        else:
            st.info("На эту дату пока нет записанных тренировок.")

        recent_dates_with_wo = [
            d_str
            for d_str, items in sorted(data.get("workouts_by_date", {}).items(), reverse=True)
            if items and d_str != date_str
        ][:10]

        if recent_dates_with_wo:
            with st.expander("Повторить тренировку с другого дня"):
                src_date = st.selectbox(
                    "Выберите дату прошлой тренировки:",
                    recent_dates_with_wo,
                    format_func=lambda d: f"{d} ({len(data['workouts_by_date'][d])} упр.)",
                )
                if st.button("Скопировать тренировку на эту дату", use_container_width=True):
                    copied = [x.copy() for x in data["workouts_by_date"][src_date]]
                    save_day_workouts(date_str, day_workouts + copied, data)
                    st.success("Тренировка скопирована!")
                    st.rerun()
    with tab_add:
        fk = st.session_state.wo_form_key
        w_type = st.radio(
            "Тип активности:",
            WORKOUT_TYPES,
            horizontal=True,
            key="wo_type_radio",
        )

        if w_type == "Силовая":
            ex_choice = st.selectbox(
                "Выберите упражнение или введите свое:",
                POPULAR_EXERCISES,
                key=f"wo_ex_choice_{fk}",
            )
            custom_ex = ""
            if ex_choice == "— Ввести свое упражнение —":
                custom_ex = st.text_input(
                    "Название упражнения",
                    placeholder="Например: Выпады с гантелями",
                    key=f"wo_custom_ex_{fk}",
                )
            ex_name = custom_ex.strip() if ex_choice == "— Ввести свое упражнение —" else ex_choice

            c1, c2, c3 = st.columns(3)
            ex_weight = c1.number_input("Вес (кг)", min_value=0.0, max_value=500.0, value=None, step=1.25, placeholder="0", key=f"wo_w_{fk}")
            ex_sets = c2.number_input("Подходы", min_value=1, max_value=30, value=3, step=1, key=f"wo_s_{fk}")
            ex_reps = c3.number_input("Повторения", min_value=1, max_value=100, value=12, step=1, key=f"wo_r_{fk}")

            c4, c5 = st.columns(2)
            ex_mins = c4.number_input("Время на упражнение (мин)", min_value=1, max_value=180, value=12, step=1, key=f"wo_m_{fk}")
            ex_rpe = c5.slider("Тяжесть нагрузки (RPE)", min_value=1, max_value=10, value=7, key=f"wo_rpe_{fk}")

            rpe_hints = {
                1: "Очень легко — разминочный вес, в запасе 9+ повт.",
                2: "Очень легко — почти без усилий, в запасе 8+ повт.",
                3: "Легко — комфортный темп, в запасе 7+ повт.",
                4: "Умеренно легко — разогрев, в запасе ~6 повт.",
                5: "Средне — умеренное усилие, в запасе ~5 повт.",
                6: "Уверенно — рабочий темп, в запасе ~4 повт.",
                7: "Ощутимо тяжело — рабочий вес, в запасе ~3 повт.",
                8: "Тяжело — с усилием, в запасе ~2 повт.",
                9: "Очень тяжело — на грани отказа, в запасе 1 повт.",
                10: "Максимум (отказ) — 0 повторений в запасе",
            }
            c5.caption(rpe_hints.get(ex_rpe, ""))

            ex_note = st.text_input("Заметка (необязательно)", placeholder="Например: можно добавить +2.5 кг в следующий раз", key=f"wo_note_{fk}")

            est_kcal = _estimate_burned_kcal("Силовая", ex_mins, weight_kg, rpe=ex_rpe)
            st.caption(f"Примерный расход (с учетом веса и RPE): **~{est_kcal} ккал**")

            if st.button("Добавить в тренировку", type="primary", use_container_width=True, key=f"wo_add_btn_{fk}"):
                if not ex_name:
                    st.error("Укажите название упражнения")
                else:
                    day_workouts.append({
                        "type": "Силовая",
                        "name": ex_name,
                        "weight": float(ex_weight or 0.0),
                        "sets": int(ex_sets),
                        "reps": int(ex_reps),
                        "minutes": int(ex_mins),
                        "rpe": int(ex_rpe),
                        "burned_kcal": est_kcal,
                        "note": ex_note.strip(),
                    })
                    save_day_workouts(date_str, day_workouts, data)
                    st.session_state.wo_form_key += 1
                    st.toast(f"Упражнение «{ex_name}» добавлено!")
                    st.rerun()

        elif w_type == "Кардио":
            act_name = st.text_input(
                "Вид кардио",
                value="Бег / Дорожка",
                placeholder="Например: Бег, велосипед, эллипс, плавание",
                key=f"wo_cardio_name_{fk}",
            )
            c1, c2 = st.columns(2)
            act_mins = c1.number_input("Длительность (мин)", min_value=1, max_value=600, value=30, step=5, key=f"wo_cardio_m_{fk}")
            act_dist = c2.number_input("Дистанция (км)", min_value=0.0, max_value=200.0, value=None, step=0.5, placeholder="0", key=f"wo_cardio_d_{fk}")

            act_note = st.text_input("Заметка (необязательно)", placeholder="Пульс, темп или самочувствие", key=f"wo_cardio_note_{fk}")
            est_kcal = _estimate_burned_kcal(w_type, act_mins, weight_kg)
            st.caption(f"Примерный расход с учетом вашего веса ({weight_kg:.1f} кг): **~{est_kcal} ккал**")

            if st.button("Записать активность", type="primary", use_container_width=True, key=f"wo_cardio_btn_{fk}"):
                if not act_name.strip():
                    st.error("Укажите название активности")
                else:
                    day_workouts.append({
                        "type": w_type,
                        "name": act_name.strip(),
                        "minutes": int(act_mins),
                        "distance_km": float(act_dist or 0.0),
                        "steps": 0,
                        "burned_kcal": est_kcal,
                        "note": act_note.strip(),
                    })
                    save_day_workouts(date_str, day_workouts, data)
                    st.session_state.wo_form_key += 1
                    st.toast("Кардио-тренировка записана!")
                    st.rerun()
        elif w_type == "Ходьба / Шаги":
            act_name = st.text_input(
                "Название",
                value="Прогулка",
                placeholder="Например: Утренняя прогулка / Шаги за день",
                key=f"wo_walk_name_{fk}",
            )
            c1, c2, c3 = st.columns(3)
            act_steps = c1.number_input("Шаги", min_value=0, max_value=100000, value=None, step=500, placeholder="8000", key=f"wo_walk_s_{fk}")
            act_mins = c2.number_input("Длительность (мин)", min_value=1, max_value=600, value=45, step=5, key=f"wo_walk_m_{fk}")
            act_dist = c3.number_input("Дистанция (км)", min_value=0.0, max_value=200.0, value=None, step=0.5, placeholder="0", key=f"wo_walk_d_{fk}")

            act_note = st.text_input("Заметка (необязательно)", placeholder="Темп или маршрут", key=f"wo_walk_note_{fk}")
            est_kcal = _estimate_burned_kcal(w_type, act_mins, weight_kg)
            st.caption(f"Примерный расход с учетом вашего веса ({weight_kg:.1f} кг): **~{est_kcal} ккал**")

            if st.button("Записать ходьбу", type="primary", use_container_width=True, key=f"wo_walk_btn_{fk}"):
                if not act_name.strip():
                    st.error("Укажите название")
                else:
                    day_workouts.append({
                        "type": w_type,
                        "name": act_name.strip(),
                        "minutes": int(act_mins),
                        "distance_km": float(act_dist or 0.0),
                        "steps": int(act_steps or 0),
                        "burned_kcal": est_kcal,
                        "note": act_note.strip(),
                    })
                    save_day_workouts(date_str, day_workouts, data)
                    st.session_state.wo_form_key += 1
                    st.toast("Активность записана!")
                    st.rerun()

        else:
            default_placeholder = (
                "Например: Хатха-йога / Стретчинг после силовой"
                if w_type == "Растяжка / Йога"
                else "Например: Танцы, функциональная тренировка"
            )
            act_name = st.text_input(
                "Название занятия",
                value=w_type,
                placeholder=default_placeholder,
                key=f"wo_other_name_{fk}",
            )
            act_mins = st.number_input("Длительность (мин)", min_value=1, max_value=600, value=30, step=5, key=f"wo_other_m_{fk}")
            act_note = st.text_input("Заметка (необязательно)", placeholder="Ощущения, гибкость или самочувствие", key=f"wo_other_note_{fk}")

            est_kcal = _estimate_burned_kcal(w_type, act_mins, weight_kg)
            st.caption(f"Примерный расход с учетом вашего веса ({weight_kg:.1f} кг): **~{est_kcal} ккал**")

            if st.button("Записать занятие", type="primary", use_container_width=True, key=f"wo_other_btn_{fk}"):
                if not act_name.strip():
                    st.error("Укажите название занятия")
                else:
                    day_workouts.append({
                        "type": w_type,
                        "name": act_name.strip(),
                        "minutes": int(act_mins),
                        "distance_km": 0.0,
                        "steps": 0,
                        "burned_kcal": est_kcal,
                        "note": act_note.strip(),
                    })
                    save_day_workouts(date_str, day_workouts, data)
                    st.session_state.wo_form_key += 1
                    st.toast("Занятие записано!")
                    st.rerun()

    with tab_progress:
        all_strength = []
        for d_str, items in sorted(data.get("workouts_by_date", {}).items()):
            for it in items:
                if it.get("type") == "Силовая" and float(it.get("weight", 0)) > 0:
                    all_strength.append({
                        "Дата": d_str,
                        "Упражнение": it["name"],
                        "Вес (кг)": float(it["weight"]),
                        "Подходы": int(it.get("sets", 0)),
                        "Повторения": int(it.get("reps", 0)),
                    })

        if not all_strength:
            st.info("Запишите хотя бы одну силовую тренировку с рабочим весом, чтобы увидеть график прогресса.")
        else:
            df_st = pd.DataFrame(all_strength)
            ex_list = sorted(df_st["Упражнение"].unique().tolist())
            sel_ex = st.selectbox("Выберите упражнение для анализа:", ex_list)

            df_ex = df_st[df_st["Упражнение"] == sel_ex].groupby("Дата", as_index=False).agg({
                "Вес (кг)": "max",
                "Подходы": "sum",
                "Повторения": "max",
            })

            fig_p = px.line(
                df_ex,
                x="Дата",
                y="Вес (кг)",
                markers=True,
                title=f"Прогресс рабочего веса: {sel_ex}",
            )
            fig_p.update_traces(line_color="#2A8574", marker_size=9)
            fig_p.update_layout(
                plot_bgcolor="rgba(255,255,255,0.45)",
                paper_bgcolor="rgba(255,255,255,0)",
                xaxis_title="Дата",
                yaxis_title="Макс. рабочий вес (кг)",
            )
            st.plotly_chart(fig_p, use_container_width=True)
            st.dataframe(df_ex.iloc[::-1], use_container_width=True, hide_index=True)
