from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

from nutrition_logic import calculate_targets
from storage import add_measurement, get_day_diary, get_day_water, save_data
from ui_components import render_stat_tiles

def _compute_targets_from_profile(profile: dict) -> dict:
    res = calculate_targets(profile)
    return {
        "kcal": int(res["kcal"]),
        "protein": int(res["protein"]),
        "fat": int(res["fat"]),
        "carbs": int(res["carbs"]),
    }

def show_profile_screen(data: dict, go_to):
    profile = data.get("profile", {})
    targets = data.get("targets", {})
    curr_weight = float(profile.get("weight", 60.0) or 60.0)

    render_stat_tiles([
        ("Текущий вес", f"{curr_weight:.1f} кг", ""),
        ("Норма калорий", f"{targets.get('kcal', 0)} ккал", ""),
        ("Б / Ж / У", f"{targets.get('protein', 0)} / {targets.get('fat', 0)} / {targets.get('carbs', 0)} г", ""),
        ("Цель", str(profile.get("goal", "—")), ""),
    ])

    if st.button("Пересчитать КБЖУ заново (изменить цель / активность)", use_container_width=True):
        go_to("calc")

    recalc_targets = _compute_targets_from_profile(profile)
    kcal_diff = recalc_targets["kcal"] - int(targets.get("kcal", 0))
    if abs(kcal_diff) >= 15:
        with st.container(border=True):
            st.info(
                f"Под ваш текущий вес (**{curr_weight:.1f} кг**) расчетная норма составляет "
                f"**{recalc_targets['kcal']} ккал** (Б: {recalc_targets['protein']} г · "
                f"Ж: {recalc_targets['fat']} г · У: {recalc_targets['carbs']} г) "
                f"вместо текущих **{targets.get('kcal', 0)} ккал**."
            )
            if st.button("Обновить норму КБЖУ под текущий вес", type="primary", use_container_width=True):
                data["targets"] = recalc_targets
                data["targets_changed"] = True
                save_data(data)
                st.success("Суточная норма КБЖУ обновлена под текущий вес!")
                st.rerun()

    tab_meas, tab_stats = st.tabs([
        "Замеры тела и вес",
        "Статистика питания (14 дней)",
    ])

    with tab_meas:
        with st.form("add_measurement_form"):
            st.write("Записать новые параметры:")
            m_col1, m_col2 = st.columns(2)
            w_val = m_col1.number_input("Вес (кг)", min_value=30.0, max_value=250.0, value=curr_weight, step=0.1)
            waist_val = m_col2.number_input("Талия (см)", min_value=0.0, max_value=200.0, value=None, step=0.5, placeholder="0")
            hips_val = m_col1.number_input("Бедра (см)", min_value=0.0, max_value=200.0, value=None, step=0.5, placeholder="0")
            chest_val = m_col2.number_input("Грудь (см)", min_value=0.0, max_value=200.0, value=None, step=0.5, placeholder="0")

            auto_update_kcal = st.checkbox(
                "Сразу пересчитать норму КБЖУ под новый вес",
                value=True,
            )

            if st.form_submit_button("Сохранить замер", type="primary", use_container_width=True):
                record = {"weight": round(float(w_val), 1)}
                if waist_val and waist_val > 0:
                    record["waist"] = round(float(waist_val), 1)
                if hips_val and hips_val > 0:
                    record["hips"] = round(float(hips_val), 1)
                if chest_val and chest_val > 0:
                    record["chest"] = round(float(chest_val), 1)

                updated_data = add_measurement(record, data)
                if auto_update_kcal:
                    new_t = _compute_targets_from_profile(updated_data["profile"])
                    if new_t != updated_data.get("targets"):
                        updated_data["targets"] = new_t
                        updated_data["targets_changed"] = True
                        save_data(updated_data)

                data.clear()
                data.update(updated_data)
                st.success("Замер сохранен!")
                st.rerun()
        measurements = data.get("measurements", [])
        if measurements:
            df_m = pd.DataFrame(measurements)
            if "weight" in df_m.columns and len(df_m) >= 1:
                fig_w = px.line(
                    df_m,
                    x="date",
                    y="weight",
                    markers=True,
                    title="Динамика веса (кг)",
                )
                fig_w.update_traces(line_color="#2A8574", marker_size=8)
                fig_w.update_layout(
                    plot_bgcolor="rgba(255,255,255,0.45)",
                    paper_bgcolor="rgba(255,255,255,0)",
                    xaxis_title="Дата",
                    yaxis_title="Вес (кг)",
                )
                st.plotly_chart(fig_w, use_container_width=True)

            rename_map = {
                "date": "Дата",
                "weight": "Вес (кг)",
                "waist": "Талия (см)",
                "hips": "Бедра (см)",
                "chest": "Грудь (см)",
            }
            cols_present = [c for c in rename_map if c in df_m.columns]
            st.dataframe(
                df_m[cols_present].iloc[::-1].rename(columns=rename_map),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("Пока нет сохраненных замеров. Добавьте первый замер выше.")

    with tab_stats:
        today = (datetime.now(timezone.utc) + timedelta(hours=5)).date()
        rows_14 = []
        for offset in range(13, -1, -1):
            d_obj = today - timedelta(days=offset)
            d_s = d_obj.strftime("%Y-%m-%d")
            entries = get_day_diary(d_s, data)
            water_ml = get_day_water(d_s, data)
            rows_14.append({
                "Дата": d_obj.strftime("%d.%m"),
                "Полная дата": d_s,
                "Калории": sum(x["kcal"] for x in entries),
                "Белки (г)": round(sum(x["protein"] for x in entries), 1),
                "Жиры (г)": round(sum(x["fat"] for x in entries), 1),
                "Углеводы (г)": round(sum(x["carbs"] for x in entries), 1),
                "Вода (мл)": water_ml,
            })

        df_14 = pd.DataFrame(rows_14)
        active_days = df_14[df_14["Калории"] > 0]
        water_days = df_14[df_14["Вода (мл)"] > 0]
        avg_14 = round(active_days["Калории"].mean()) if not active_days.empty else 0
        avg_water = round(water_days["Вода (мл)"].mean()) if not water_days.empty else 0
        target_k = int(targets.get("kcal", 2000))

        render_stat_tiles([
            ("Среднее (активные дни)", f"{avg_14} ккал", f"цель: {target_k} ккал"),
            ("Дней с записями", f"{len(active_days)} из 14", "за 2 недели"),
            ("Вода в среднем", f"{avg_water} мл/день", "по активным дням"),
        ])

        fig_14 = px.bar(
            df_14,
            x="Дата",
            y="Калории",
            text="Калории",
            title="Калорийность за последние 14 дней",
        )
        fig_14.update_traces(marker_color="#2A8574", textposition="outside")
        fig_14.add_hline(
            y=target_k,
            line_dash="dash",
            line_color="#16211F",
            annotation_text=f"Цель: {target_k} ккал",
        )
        fig_14.update_layout(
            plot_bgcolor="rgba(255,255,255,0.45)",
            paper_bgcolor="rgba(255,255,255,0)",
            yaxis_range=[0, max(df_14["Калории"].max(), target_k) * 1.22],
        )
        st.plotly_chart(fig_14, use_container_width=True)

        st.dataframe(
            df_14.drop(columns=["Полная дата"]).iloc[::-1],
            use_container_width=True,
            hide_index=True,
        )
    curr_u = st.session_state.get("current_user", "")
    auth_token = st.session_state.get("auth_token", "")
    if not auth_token and curr_u:
        from auth import load_users, save_users
        import secrets
        u_dict = load_users()
        if curr_u in u_dict:
            auth_token = u_dict[curr_u].get("token") or secrets.token_urlsafe(24)
            u_dict[curr_u]["token"] = auth_token
            save_users(u_dict)
            st.session_state["auth_token"] = auth_token

    if auth_token:
        with st.expander("Быстрый вход без пароля (ссылка для телефона)"):
            st.caption("Скопируйте эту ссылку, откройте её в браузере телефона и добавьте на главный экран — вход будет срабатывать автоматически:")
            site_host = "macrocalc-c546zgesqhi8rqsistk3me" + ".streamlit.app"
            personal_url = f"https://{site_host}/?token={auth_token}"
            st.code(personal_url, language=None)
