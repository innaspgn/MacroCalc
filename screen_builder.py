from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from base_products import BASE_PRODUCTS
from menu_logic import build_ration_plan
from recipe_calculator import render_recipe_calculator
from storage import (
    add_dish,
    delete_custom_product,
    get_day_diary,
    save_custom_product,
    save_data,
    save_day_diary,
)

CATEGORIES = ["Завтрак", "Обед", "Ужин", "Перекус", "Десерт"]
COOK_TIMES = [10, 15, 20, 30, 40, 60]
SUB_TYPES = ["Не применимо", "Соленые", "Сладкие", "С выпечкой", "Шоколадные", "С охлаждением"]
PROTEIN_TYPES = ["Любой", "Мясо и птица", "Рыба и морепродукты", "Без мяса/рыбы"]

def show_builder_screen(data: dict, go_to):
    default_date_str = (datetime.now(timezone.utc) + timedelta(hours=5)).strftime("%Y-%m-%d")
    date_str = st.session_state.get("builder_date", default_date_str)

    if st.button("Назад к рациону"):
        go_to("ration")

    st.subheader(f"Конструктор меню на {date_str}")

    tab_gen, tab_manual, tab_db, tab_calc = st.tabs([
        "Пересобрать день",
        "Добавить в день",
        "Книга блюд",
        "Калькулятор рецепта",
    ])

    with tab_gen:
        mode_choice = st.radio("Режим сборки:", ["Всё заново", "Добавить недостающие"], horizontal=True)
        mode_code = "all" if mode_choice == "Всё заново" else "missing"

        cook_time = st.selectbox(
            "Готовка не дольше:",
            ["Не важно", "10", "15", "20", "30", "40"],
            format_func=lambda x: f"{x} минут" if x != "Не важно" else "Не важно",
        )
        breakfast_type = st.radio("Завтраки:", ["Оба", "Соленые", "Сладкие"], horizontal=True)
        protein_type = st.radio("Белок (обед/ужин):", ["Любой", "Мясо и птица", "Рыба и морепродукты"], horizontal=True)
        dessert_type = st.selectbox("Десерты:", ["Любые", "С выпечкой", "Шоколадные", "С охлаждением"])
        allow_store_snacks = st.toggle("Готовые продукты из магазина в перекусах", value=True)
        cook_two_days = st.checkbox("Готовить на 2 дня (сохранить обед и ужин также на следующий день)", value=False)

        if len(data["dishes"]) == 0:
            st.warning("Ваша книга блюд пока пуста. Сначала добавьте блюда во вкладке «Книга блюд».")
        else:
            if st.button("Пересобрать день", type="primary", use_container_width=True):
                filters = {
                    "max_time": cook_time,
                    "breakfast_type": breakfast_type,
                    "protein_type": protein_type,
                    "dessert_type": dessert_type,
                    "allow_store_snacks": allow_store_snacks,
                }
                existing = list(get_day_diary(date_str, data))
                new_plan = build_ration_plan(data["dishes"], data["targets"], existing, mode_code, filters)
                updated_data = save_day_diary(date_str, new_plan, data)

                if cook_two_days:
                    next_date_obj = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=1)
                    next_date_str = next_date_obj.strftime("%Y-%m-%d")
                    next_day_entries = [
                        e for e in get_day_diary(next_date_str, updated_data) if e["meal"] not in ["Обед", "Ужин"]
                    ]
                    lunch_dinner = [e.copy() for e in new_plan if e["meal"] in ["Обед", "Ужин"]]
                    updated_data = save_day_diary(next_date_str, next_day_entries + lunch_dinner, updated_data)

                data.clear()
                data.update(updated_data)
                st.success("Рацион успешно пересобран")
                go_to("ration")
    with tab_manual:
        add_source = st.radio(
            "Что добавляем в рацион:",
            ["Из моей книги блюд", "Быстрый продукт (справочник / вручную)"],
            horizontal=True,
            key="manual_add_source",
        )

        if add_source == "Из моей книги блюд":
            if not data["dishes"]:
                st.info("Ваша книга блюд пока пуста. Переключитесь на «Быстрый продукт» выше или добавьте блюдо во вкладке «Книга блюд».")
            else:
                m_col1, m_col2 = st.columns([1.5, 1])
                m_search = m_col1.text_input(
                    "Быстрый поиск блюда",
                    placeholder="Начните вводить название...",
                    key="manual_dish_search",
                )
                m_cat_filter = m_col2.selectbox(
                    "Категория",
                    ["Все категории"] + CATEGORIES,
                    key="manual_dish_cat",
                )

                filtered_manual = [
                    (idx, d)
                    for idx, d in enumerate(data["dishes"])
                    if (m_cat_filter == "Все категории" or d.get("category") == m_cat_filter)
                    and (not m_search.strip() or m_search.strip().lower() in d["name"].lower())
                ]

                if not filtered_manual:
                    st.warning("По вашему запросу блюд не найдено.")
                else:
                    sel_pair = st.selectbox(
                        "Выберите готовое блюдо",
                        filtered_manual,
                        format_func=lambda pair: f"{pair[1]['name']} ({pair[1]['kcal']} ккал)",
                    )
                    _, dish_obj = sel_pair

                    meal_slot = st.selectbox(
                        "Прием пищи",
                        CATEGORIES,
                        index=CATEGORIES.index(dish_obj["category"]) if dish_obj["category"] in CATEGORIES else 0,
                        key="book_meal_slot",
                    )
                    grams = st.number_input("Вес порции (г)", min_value=5, max_value=2000, value=200, step=10, key="book_grams")

                    factor = grams / 100.0
                    k = round(float(dish_obj["kcal"]) * factor)
                    p = round(float(dish_obj["protein"]) * factor, 1)
                    f = round(float(dish_obj["fat"]) * factor, 1)
                    c = round(float(dish_obj["carbs"]) * factor, 1)

                    st.caption(f"КБЖУ порции: **{k} ккал** | Белки: **{p} г** | Жиры: **{f} г** | Углеводы: **{c} г**")

                    if st.button("Добавить в рацион дня", type="primary", use_container_width=True, key="btn_add_from_book"):
                        current_entries = list(get_day_diary(date_str, data))
                        current_entries.append({
                            "meal": meal_slot,
                            "name": dish_obj["name"],
                            "grams": grams,
                            "kcal": k,
                            "protein": p,
                            "fat": f,
                            "carbs": c,
                        })
                        updated_data = save_day_diary(date_str, current_entries, data)
                        data.clear()
                        data.update(updated_data)
                        st.success("Блюдо добавлено в рацион")
                        go_to("ration")
        else:
            st.caption("Новые продукты, введенные вручную, автоматически запоминаются в ваш личный справочник с пометкой [Мой].")
            custom_prods = data.get("custom_products", [])
            combined_quick = [dict(p, _is_custom=True, _custom_idx=i) for i, p in enumerate(custom_prods)] + [
                dict(p, _is_custom=False, _custom_idx=-1) for p in BASE_PRODUCTS
            ]

            quick_options = ["— Ввести вручную —"] + [
                f"{'[Мой] ' if item['_is_custom'] else ''}{item['name']} ({item['kcal']} ккал | Б:{item['p']} Ж:{item['f']} У:{item['c']})"
                for item in combined_quick
            ]
            selected_quick = st.selectbox(
                "Выберите продукт из справочника (начните печатать название):",
                quick_options,
                key="quick_prod_select",
            )

            q_def_name = ""
            q_def_kcal = None
            q_def_p = None
            q_def_f = None
            q_def_c = None
            selected_custom_idx = -1

            if selected_quick != "— Ввести вручную —":
                q_idx = quick_options.index(selected_quick) - 1
                q_item = combined_quick[q_idx]
                q_def_name = q_item["name"]
                q_def_kcal = float(q_item["kcal"])
                q_def_p = float(q_item["p"])
                q_def_f = float(q_item["f"])
                q_def_c = float(q_item["c"])
                if q_item["_is_custom"]:
                    selected_custom_idx = q_item["_custom_idx"]

            if selected_custom_idx >= 0:
                if st.button("Удалить этот продукт из моего справочника", key=f"del_inline_custom_{selected_custom_idx}"):
                    updated = delete_custom_product(selected_custom_idx, data)
                    data.clear()
                    data.update(updated)
                    st.success("Продукт удален из справочника")
                    st.rerun()

            q_col1, q_col2 = st.columns(2)
            q_meal = q_col1.selectbox("Прием пищи", CATEGORIES, index=3, key=f"q_meal_{selected_quick}")
            q_grams = q_col2.number_input("Вес порции (г)", min_value=1, max_value=2000, value=100, step=5, key=f"q_grams_{selected_quick}")

            q_name = st.text_input(
                "Название продукта",
                value=q_def_name,
                placeholder="Например: Банан / Капучино на кокосовом",
                key=f"q_name_{selected_quick}",
            )

            qm1, qm2 = st.columns(2)
            q_kcal = qm1.number_input("Ккал на 100 г", min_value=0.0, value=q_def_kcal, step=1.0, placeholder="0", key=f"q_kcal_{selected_quick}")
            q_p = qm2.number_input("Белки на 100 г (г)", min_value=0.0, value=q_def_p, step=0.1, placeholder="0", key=f"q_p_{selected_quick}")
            q_f = qm1.number_input("Жиры на 100 г (г)", min_value=0.0, value=q_def_f, step=0.1, placeholder="0", key=f"q_f_{selected_quick}")
            q_c = qm2.number_input("Углеводы на 100 г (г)", min_value=0.0, value=q_def_c, step=0.1, placeholder="0", key=f"q_c_{selected_quick}")

            q_factor = float(q_grams) / 100.0
            res_k = round(float(q_kcal or 0.0) * q_factor)
            res_p = round(float(q_p or 0.0) * q_factor, 1)
            res_f = round(float(q_f or 0.0) * q_factor, 1)
            res_c = round(float(q_c or 0.0) * q_factor, 1)

            st.caption(f"На {q_grams} г получится: **{res_k} ккал** | Белки: **{res_p} г** | Жиры: **{res_f} г** | Углеводы: **{res_c} г**")

            if st.button("Добавить продукт в рацион", type="primary", use_container_width=True, key="btn_add_quick_prod"):
                if not q_name.strip():
                    st.error("Введите название продукта")
                elif q_kcal is None:
                    st.error("Укажите калорийность на 100 г")
                else:
                    if selected_quick == "— Ввести вручную —":
                        updated_custom = save_custom_product(
                            q_name.strip(),
                            float(q_kcal or 0.0),
                            float(q_p or 0.0),
                            float(q_f or 0.0),
                            float(q_c or 0.0),
                            data=data,
                            base_products=BASE_PRODUCTS,
                        )
                        data.clear()
                        data.update(updated_custom)

                    current_entries = list(get_day_diary(date_str, data))
                    current_entries.append({
                        "meal": q_meal,
                        "name": q_name.strip(),
                        "grams": int(q_grams),
                        "kcal": res_k,
                        "protein": res_p,
                        "fat": res_f,
                        "carbs": res_c,
                    })
                    updated_data = save_day_diary(date_str, current_entries, data)
                    data.clear()
                    data.update(updated_data)
                    st.success(f"Продукт «{q_name.strip()}» добавлен в рацион!")
                    go_to("ration")
    with tab_db:
        if "dish_form_key" not in st.session_state:
            st.session_state.dish_form_key = 0

        st.write("Внесите новое готовое блюдо (указывайте КБЖУ на 100 г готового блюда):")
        with st.form(f"add_dish_form_{st.session_state.dish_form_key}"):
            d_name = st.text_input("Название блюда", value="")
            d_cat = st.selectbox("Категория", CATEGORIES, index=0)
            d_time = st.selectbox("Время готовки (мин)", COOK_TIMES, index=2)
            d_store = st.checkbox("Это готовый продукт из магазина (для перекусов)", value=False)
            d_sub = st.selectbox("Тип (для завтраков и десертов)", SUB_TYPES, index=0)
            d_prot_type = st.selectbox("Основной белок (для обеда/ужина)", PROTEIN_TYPES, index=0)
            d_kcal = st.number_input("Ккал на 100 г", min_value=0.0, value=None, step=1.0, placeholder="0")
            d_p = st.number_input("Белки на 100 г (г)", min_value=0.0, value=None, step=0.1, placeholder="0")
            d_f = st.number_input("Жиры на 100 г (г)", min_value=0.0, value=None, step=0.1, placeholder="0")
            d_c = st.number_input("Углеводы на 100 г (г)", min_value=0.0, value=None, step=0.1, placeholder="0")

            if st.form_submit_button("Сохранить блюдо в мою книгу", use_container_width=True):
                if not d_name.strip():
                    st.error("Введите название блюда")
                elif d_kcal is None:
                    st.error("Укажите калорийность на 100 г")
                else:
                    updated_data = add_dish(
                        {
                            "name": d_name.strip(),
                            "category": d_cat,
                            "cook_time": d_time,
                            "is_store_bought": d_store,
                            "sub_type": d_sub,
                            "protein_type": d_prot_type,
                            "kcal": float(d_kcal or 0.0),
                            "protein": float(d_p or 0.0),
                            "fat": float(d_f or 0.0),
                            "carbs": float(d_c or 0.0),
                        },
                        data,
                    )
                    data.clear()
                    data.update(updated_data)
                    st.session_state.dish_form_key += 1
                    st.success(f"Блюдо «{d_name.strip()}» добавлено")
                    st.rerun()

        my_products = data.get("custom_products", [])
        with st.expander(f"Мой справочник отдельных продуктов ({len(my_products)}) — просмотр и удаление"):
            if not my_products:
                st.info("Личный справочник пока пуст. Когда вы введете новый продукт вручную во вкладке «Добавить в день» или в «Калькуляторе рецепта», он появится здесь.")
            else:
                df_my_prod = pd.DataFrame(my_products).rename(columns={
                    "name": "Продукт",
                    "kcal": "Ккал",
                    "p": "Белки",
                    "f": "Жиры",
                    "c": "Углеводы",
                })
                st.dataframe(df_my_prod, use_container_width=True, hide_index=True)

                del_p_col1, del_p_col2 = st.columns([2.2, 1], vertical_alignment="bottom")
                del_p_idx = del_p_col1.selectbox(
                    "Выберите продукт для удаления из справочника:",
                    list(range(len(my_products))),
                    format_func=lambda i: f"{my_products[i]['name']} ({my_products[i]['kcal']} ккал)",
                    key="del_custom_prod_sel",
                )
                with del_p_col2:
                    if st.button("Удалить продукт", key="btn_del_custom_prod", use_container_width=True):
                        updated = delete_custom_product(del_p_idx, data)
                        data.clear()
                        data.update(updated)
                        st.success("Продукт удален из личного справочника")
                        st.rerun()
        if data["dishes"]:
            st.subheader("Сохраненные блюда")

            f_col1, f_col2 = st.columns([1.5, 1])
            search_query = f_col1.text_input("Быстрый поиск по названию", placeholder="Введите слово...")
            cat_filter = f_col2.selectbox("Фильтр по категории", ["Все категории"] + CATEGORIES)

            filtered_dishes = [
                d
                for d in data["dishes"]
                if (cat_filter == "Все категории" or d.get("category") == cat_filter)
                and (not search_query.strip() or search_query.strip().lower() in d["name"].lower())
            ]

            if filtered_dishes:
                display_rows = []
                for d in filtered_dishes:
                    display_rows.append({
                        "Название": d.get("name", ""),
                        "Категория": d.get("category", ""),
                        "Время (мин)": d.get("cook_time", 20),
                        "Из магазина": d.get("is_store_bought", False),
                        "Подтип": d.get("sub_type", "Не применимо"),
                        "Белок": d.get("protein_type", "Любой"),
                        "Ккал": d.get("kcal", 0),
                        "Белки": d.get("protein", 0),
                        "Жиры": d.get("fat", 0),
                        "Углеводы": d.get("carbs", 0),
                    })
                st.dataframe(pd.DataFrame(display_rows), use_container_width=True, hide_index=True)

                dishes_with_recipes = [d for d in filtered_dishes if d.get("ingredients")]
                if dishes_with_recipes:
                    with st.expander("Посмотреть состав сохраненных рецептов"):
                        sel_rec_dish = st.selectbox(
                            "Выберите рецепт:",
                            dishes_with_recipes,
                            format_func=lambda d: f"{d['name']} (выход готового: {d.get('cooked_weight', '—')} г)",
                            key="view_recipe_ingredients_sel",
                        )
                        if sel_rec_dish:
                            ing_df = pd.DataFrame(sel_rec_dish["ingredients"]).rename(columns={
                                "name": "Ингредиент",
                                "grams": "Вес сырого (г)",
                                "kcal": "Ккал",
                                "protein": "Белки (г)",
                                "fat": "Жиры (г)",
                                "carbs": "Углеводы (г)",
                            })
                            st.dataframe(ing_df, use_container_width=True, hide_index=True)
            else:
                st.info("По вашему запросу блюд не найдено.")

            st.subheader("Редактировать или удалить блюдо")
            dishes_list = data["dishes"]
            edit_idx = st.selectbox(
                "Выберите блюдо для изменения:",
                list(range(len(dishes_list))),
                format_func=lambda i: f"{dishes_list[i]['name']} ({dishes_list[i]['category']} — {dishes_list[i]['kcal']} ккал)",
            )
            target_dish = dishes_list[edit_idx]

            with st.form("edit_dish_form"):
                e_name = st.text_input("Название блюда", value=target_dish["name"])
                e_cat = st.selectbox(
                    "Категория",
                    CATEGORIES,
                    index=CATEGORIES.index(target_dish["category"]) if target_dish["category"] in CATEGORIES else 0,
                )
                e_time = st.selectbox(
                    "Время готовки (мин)",
                    COOK_TIMES,
                    index=COOK_TIMES.index(target_dish.get("cook_time", 20))
                    if target_dish.get("cook_time", 20) in COOK_TIMES
                    else 2,
                )
                e_store = st.checkbox("Готовый продукт из магазина", value=target_dish.get("is_store_bought", False))
                e_sub = st.selectbox(
                    "Тип (завтраки и десерты)",
                    SUB_TYPES,
                    index=SUB_TYPES.index(target_dish.get("sub_type", "Не применимо"))
                    if target_dish.get("sub_type", "Не применимо") in SUB_TYPES
                    else 0,
                )
                e_prot = st.selectbox(
                    "Основной белок",
                    PROTEIN_TYPES,
                    index=PROTEIN_TYPES.index(target_dish.get("protein_type", "Любой"))
                    if target_dish.get("protein_type", "Любой") in PROTEIN_TYPES
                    else 0,
                )
                e_kcal = st.number_input("Ккал на 100 г", min_value=0.0, value=float(target_dish["kcal"]), step=1.0)
                e_p = st.number_input("Белки на 100 г (г)", min_value=0.0, value=float(target_dish["protein"]), step=0.1)
                e_f = st.number_input("Жиры на 100 г (г)", min_value=0.0, value=float(target_dish["fat"]), step=0.1)
                e_c = st.number_input("Углеводы на 100 г (г)", min_value=0.0, value=float(target_dish["carbs"]), step=0.1)

                if st.form_submit_button("Сохранить изменения", use_container_width=True):
                    if e_name.strip():
                        updated_entry = dict(target_dish)
                        updated_entry.update({
                            "name": e_name.strip(),
                            "category": e_cat,
                            "cook_time": e_time,
                            "is_store_bought": e_store,
                            "sub_type": e_sub,
                            "protein_type": e_prot,
                            "kcal": e_kcal,
                            "protein": e_p,
                            "fat": e_f,
                            "carbs": e_c,
                        })
                        data["dishes"][edit_idx] = updated_entry
                        save_data(data)
                        st.success("Изменения сохранены")
                        st.rerun()

            if st.button("Удалить выбранное блюдо из книги"):
                data["dishes"].pop(edit_idx)
                save_data(data)
                st.success("Блюдо удалено")
                st.rerun()

    with tab_calc:
        render_recipe_calculator(data, date_str=date_str)
