from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from storage import (
    get_day_diary,
    get_day_water,
    save_data,
    save_day_diary,
    save_day_water,
)
from ui_components import render_macro_ring_card

def show_ration_screen(data: dict, go_to):
    if "ration_date" not in st.session_state:
        st.session_state.ration_date = date.today()

    selected_date = st.date_input(
        "Выберите дату рациона",
        value=st.session_state.ration_date,
        key="ration_date_input",
    )
    st.session_state.ration_date = selected_date
    date_str = selected_date.strftime("%Y-%m-%d")

    if data.get("targets_changed"):
        with st.container(border=True):
            st.warning("Целевое КБЖУ изменилось. Хотите пересобрать рацион под новую норму?")
            if st.button("Пересобрать", type="primary", use_container_width=True):
                data["targets_changed"] = False
                save_data(data)
                st.session_state.builder_date = date_str
                go_to("builder")
            if st.button("Не сейчас"):
                data["targets_changed"] = False
                save_data(data)
                st.rerun()

    targets = data["targets"]
    day_entries = list(get_day_diary(date_str, data))

    eaten_kcal = sum(item["kcal"] for item in day_entries)
    eaten_p = round(sum(item["protein"] for item in day_entries), 1)
    eaten_f = round(sum(item["fat"] for item in day_entries), 1)
    eaten_c = round(sum(item["carbs"] for item in day_entries), 1)

    st.subheader(f"Норма на {date_str}")
    target_kcal = max(int(targets.get("kcal", 0)), 1)
    render_macro_ring_card(
        eaten_kcal=eaten_kcal,
        target_kcal=target_kcal,
        protein_g=eaten_p,
        target_protein_g=targets.get("protein", 0),
        fat_g=eaten_f,
        target_fat_g=targets.get("fat", 0),
        carbs_g=eaten_c,
        target_carbs_g=targets.get("carbs", 0),
    )

    # Трекер воды
    weight_kg = float(data.get("profile", {}).get("weight", 60.0) or 60.0)
    water_target = max(int(round(weight_kg * 30 / 50) * 50), 1200)
    water_eaten = get_day_water(date_str, data)
    water_pct = min(water_eaten / max(water_target, 1), 1.0)

    with st.container(border=True):
        st.markdown(f"**Водный баланс:** {water_eaten} / {water_target} мл ({round(water_pct * 100)}%)")
        st.progress(water_pct)

        w_c1, w_c2, w_c3 = st.columns([1, 1, 1])
        with w_c1:
            if st.button("+ 250 мл", key=f"w_250_{date_str}", use_container_width=True):
                save_day_water(date_str, water_eaten + 250, data)
                st.rerun()
        with w_c2:
            if st.button("+ 500 мл", key=f"w_500_{date_str}", use_container_width=True):
                save_day_water(date_str, water_eaten + 500, data)
                st.rerun()
        with w_c3:
            if st.button("Сбросить", key=f"w_reset_{date_str}", use_container_width=True):
                save_day_water(date_str, 0, data)
                st.rerun()

        wc_in, wc_btn = st.columns([2, 1], vertical_alignment="bottom")
        custom_ml = wc_in.number_input(
            "Свой объем (мл)",
            min_value=10,
            max_value=5000,
            value=None,
            step=50,
            placeholder="Например: 330",
            key=f"w_custom_in_{date_str}",
        )
        with wc_btn:
            if st.button("Добавить мл", key=f"w_custom_btn_{date_str}", use_container_width=True):
                if custom_ml and custom_ml > 0:
                    save_day_water(date_str, water_eaten + int(custom_ml), data)
                    st.rerun()
    st.subheader("Ваш рацион на этот день")

    yesterday_str = (selected_date - timedelta(days=1)).strftime("%Y-%m-%d")
    yesterday_entries = get_day_diary(yesterday_str, data)
    if yesterday_entries:
        if st.button(
            f"Скопировать рацион со вчера ({yesterday_str})",
            key=f"copy_yest_{date_str}",
            use_container_width=True,
        ):
            copied = [item.copy() for item in yesterday_entries]
            save_day_diary(date_str, day_entries + copied, data)
            st.success("Вчерашний рацион добавлен в сегодняшний день")
            st.rerun()

    if day_entries:
        for idx, entry in enumerate(day_entries):
            with st.container(border=True):
                st.markdown(
                    f"**{entry['meal']}**: {entry['name']} — **{entry['grams']} г**  \n"
                    f"{entry['kcal']} ккал | Белки: {entry['protein']} г | Жиры: {entry['fat']} г | Углеводы: {entry['carbs']} г"
                )

                act_col1, act_col2, act_col3 = st.columns([1.4, 1.1, 1.2], vertical_alignment="bottom")
                new_grams = act_col1.number_input(
                    "Вес (г)",
                    min_value=5,
                    max_value=3000,
                    value=int(entry["grams"]),
                    step=5,
                    key=f"edit_g_{date_str}_{idx}",
                    label_visibility="collapsed",
                )
                with act_col2:
                    if st.button("Изменить вес", key=f"upd_g_{date_str}_{idx}", use_container_width=True):
                        old_g = max(float(entry["grams"] or 100), 1.0)
                        ratio = float(new_grams) / old_g
                        entry["grams"] = int(new_grams)
                        entry["kcal"] = round(float(entry["kcal"]) * ratio)
                        entry["protein"] = round(float(entry["protein"]) * ratio, 1)
                        entry["fat"] = round(float(entry["fat"]) * ratio, 1)
                        entry["carbs"] = round(float(entry["carbs"]) * ratio, 1)
                        save_day_diary(date_str, day_entries, data)
                        st.rerun()
                with act_col3:
                    if st.button("Удалить", key=f"del_{date_str}_{idx}", use_container_width=True):
                        day_entries.pop(idx)
                        save_day_diary(date_str, day_entries, data)
                        st.rerun()

        with st.expander("Скопировать весь день или отдельное блюдо на другую дату"):
            copy_mode = st.radio(
                "Что скопировать?",
                ["Весь рацион дня", "Одно выбранное блюдо"],
                horizontal=True,
            )
            dish_to_copy = None
            if copy_mode == "Одно выбранное блюдо":
                sel_idx = st.selectbox(
                    "Выберите блюдо:",
                    list(range(len(day_entries))),
                    format_func=lambda i: f"{day_entries[i]['meal']}: {day_entries[i]['name']} ({day_entries[i]['grams']} г)",
                )
                dish_to_copy = day_entries[sel_idx].copy()

            target_copy_date = st.date_input(
                "На какую дату скопировать?",
                value=selected_date + timedelta(days=1),
                key=f"copy_date_{date_str}",
            )
            target_date_str = target_copy_date.strftime("%Y-%m-%d")

            if st.button("Скопировать на выбранную дату", type="primary", use_container_width=True):
                existing_target = list(get_day_diary(target_date_str, data))
                if copy_mode == "Весь рацион дня":
                    copied_items = [item.copy() for item in day_entries]
                    save_day_diary(target_date_str, existing_target + copied_items, data)
                    st.success(f"Весь рацион скопирован на {target_date_str}")
                elif dish_to_copy is not None:
                    existing_target.append(dish_to_copy)
                    save_day_diary(target_date_str, existing_target, data)
                    st.success(f"Блюдо «{dish_to_copy['name']}» скопировано на {target_date_str}")
                st.rerun()
    else:
        st.info("На эту дату пока нет добавленных блюд.")

    st.write("")
    if st.button("Пересобрать / Добавить готовое блюдо", type="primary", use_container_width=True):
        st.session_state.builder_date = date_str
        go_to("builder")

    if "open_shop_list" not in st.session_state:
        st.session_state.open_shop_list = False
    if "open_week_dash" not in st.session_state:
        st.session_state.open_week_dash = False

    st.write("")
    col_shop, col_dash = st.columns(2)
    with col_shop:
        if st.button("Автоматический список продуктов", use_container_width=True):
            st.session_state.open_shop_list = not st.session_state.open_shop_list
            st.session_state.open_week_dash = False
    with col_dash:
        if st.button("Недельный дашборд выполнения", use_container_width=True):
            st.session_state.open_week_dash = not st.session_state.open_week_dash
            st.session_state.open_shop_list = False

    if st.session_state.open_shop_list:
        with st.container(border=True):
            st.caption("Выберите диапазон дат — сайт суммирует все блюда из вашего рациона на эти дни.")
            c_d1, c_d2 = st.columns(2)
            shop_start = c_d1.date_input("С даты", value=selected_date, key="shop_start")
            shop_end = c_d2.date_input("По дату", value=selected_date + timedelta(days=2), key="shop_end")

            if shop_end < shop_start:
                st.error("Конечная дата не может быть раньше начальной")
            else:
                totals_by_item = {}
                curr_d = shop_start
                while curr_d <= shop_end:
                    d_entries = get_day_diary(curr_d.strftime("%Y-%m-%d"), data)
                    for item in d_entries:
                        name = item["name"]
                        totals_by_item[name] = totals_by_item.get(name, 0) + item["grams"]
                    curr_d += timedelta(days=1)

                if not totals_by_item:
                    st.info("На выбранные даты в рационе пока нет блюд.")
                else:
                    st.markdown("**Чек-лист покупок / заготовок:**")
                    text_lines = []
                    for idx, (b_name, total_g) in enumerate(sorted(totals_by_item.items())):
                        label = f"{b_name} — {round(total_g)} г"
                        st.checkbox(label, key=f"shop_chk_{shop_start}_{shop_end}_{idx}")
                        text_lines.append(f"- {label}")

                    st.text_area(
                        "Текст списка (можно скопировать в заметки):",
                        value="\n".join(text_lines),
                        height=130,
                    )

    if st.session_state.open_week_dash:
        with st.container(border=True):
            week_rows = []
            for offset in range(6, -1, -1):
                d_obj = selected_date - timedelta(days=offset)
                d_s = d_obj.strftime("%Y-%m-%d")
                entries = get_day_diary(d_s, data)
                week_rows.append({
                    "Дата": d_obj.strftime("%d.%m"),
                    "Калории": sum(x["kcal"] for x in entries),
                    "Белки": round(sum(x["protein"] for x in entries), 1),
                    "Жиры": round(sum(x["fat"] for x in entries), 1),
                    "Углеводы": round(sum(x["carbs"] for x in entries), 1),
                })
            df_week = pd.DataFrame(week_rows)

            avg_kcal = round(df_week["Калории"].mean())
            st.caption(f"Средняя калорийность за 7 дней: {avg_kcal} ккал (цель: {targets['kcal']} ккал)")

            fig = px.bar(
                df_week,
                x="Дата",
                y="Калории",
                text="Калории",
                title="Калорийность за последние 7 дней",
            )
            fig.update_traces(marker_color="#2A8574", textposition="outside")
            fig.add_hline(
                y=targets["kcal"],
                line_dash="dash",
                line_color="#16211F",
                annotation_text=f"Цель: {targets['kcal']} ккал",
            )
            fig.update_layout(
                plot_bgcolor="rgba(255,255,255,0.45)",
                paper_bgcolor="rgba(255,255,255,0)",
                yaxis_range=[0, max(df_week["Калории"].max(), targets["kcal"]) * 1.2],
            )
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(df_week, use_container_width=True, hide_index=True)
