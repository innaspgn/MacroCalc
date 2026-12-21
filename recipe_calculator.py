from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from base_products import BASE_PRODUCTS
from storage import add_dish, get_day_diary, save_custom_product, save_day_diary

CATEGORIES = ["Завтрак", "Обед", "Ужин", "Перекус", "Десерт"]
COOK_TIMES = [10, 15, 20, 30, 40, 60]
SUB_TYPES = ["Не применимо", "Соленые", "Сладкие", "С выпечкой", "Шоколадные", "С охлаждением"]
PROTEIN_TYPES = ["Любой", "Мясо и птица", "Рыба и морепродукты", "Без мяса/рыбы"]

def render_recipe_calculator(data: dict | None = None, date_str: str | None = None):
    st.caption(
        "Соберите блюдо из сырых ингредиентов, укажите итоговый вес после готовки — "
        "и калькулятор сам посчитает точное КБЖУ на 100 г и сохранит состав."
    )

    if "recipe_ingredients" not in st.session_state:
        st.session_state.recipe_ingredients = []
    if "ing_form_key" not in st.session_state:
        st.session_state.ing_form_key = 0

    custom_prods = data.get("custom_products", []) if isinstance(data, dict) else []
    combined_products = [dict(p, _is_custom=True) for p in custom_prods] + [
        dict(p, _is_custom=False) for p in BASE_PRODUCTS
    ]

    with st.container(border=True):
        st.subheader("Добавить ингредиент в рецепт")

        template_options = ["— Ввести вручную —"] + [
            f"{'[Мой] ' if item['_is_custom'] else ''}{item['name']} ({item['kcal']} ккал | Б:{item['p']} Ж:{item['f']} У:{item['c']})"
            for item in combined_products
        ]
        selected_tpl = st.selectbox(
            "Быстрый выбор из справочника (начните вводить название):",
            template_options,
            key=f"tpl_select_{st.session_state.ing_form_key}",
        )

        default_name = ""
        default_kcal = None
        default_p = None
        default_f = None
        default_c = None

        if selected_tpl != "— Ввести вручную —":
            tpl_idx = template_options.index(selected_tpl) - 1
            chosen = combined_products[tpl_idx]
            default_name = chosen["name"]
            default_kcal = float(chosen["kcal"])
            default_p = float(chosen["p"])
            default_f = float(chosen["f"])
            default_c = float(chosen["c"])

        form_id = st.session_state.ing_form_key
        ing_weight = st.number_input(
            "Вес ингредиента (г)",
            min_value=1.0,
            value=100.0,
            step=5.0,
            placeholder="100",
            key=f"weight_{form_id}",
        )
        ing_name = st.text_input(
            "Название ингредиента",
            value=default_name,
            placeholder="Например: Куриное филе",
            key=f"name_{form_id}_{selected_tpl}",
        )
        c1, c2 = st.columns(2)
        ing_kcal = c1.number_input(
            "Ккал на 100 г продукта",
            min_value=0.0,
            value=default_kcal,
            step=1.0,
            placeholder="0",
            key=f"kcal_{form_id}_{selected_tpl}",
        )
        ing_p = c2.number_input(
            "Белки на 100 г (г)",
            min_value=0.0,
            value=default_p,
            step=0.1,
            placeholder="0",
            key=f"p_{form_id}_{selected_tpl}",
        )
        ing_f = c1.number_input(
            "Жиры на 100 г (г)",
            min_value=0.0,
            value=default_f,
            step=0.1,
            placeholder="0",
            key=f"f_{form_id}_{selected_tpl}",
        )
        ing_c = c2.number_input(
            "Углеводы на 100 г (г)",
            min_value=0.0,
            value=default_c,
            step=0.1,
            placeholder="0",
            key=f"c_{form_id}_{selected_tpl}",
        )

        w_val = float(ing_weight or 0.0)
        kcal_val = float(ing_kcal or 0.0)
        p_val = float(ing_p or 0.0)
        f_val = float(ing_f or 0.0)
        c_val = float(ing_c or 0.0)

        factor = w_val / 100.0
        st.caption(
            f"На {w_val:g} г получится: **{round(kcal_val * factor, 1)} ккал** | "
            f"Белки: **{round(p_val * factor, 1)} г** | "
            f"Жиры: **{round(f_val * factor, 1)} г** | "
            f"Углеводы: **{round(c_val * factor, 1)} г**"
        )

        if st.button("Добавить ингредиент в список", type="primary", use_container_width=True, key=f"btn_{form_id}"):
            if not ing_name.strip():
                st.error("Введите название ингредиента")
            elif w_val <= 0:
                st.error("Укажите вес ингредиента")
            else:
                if selected_tpl == "— Ввести вручную —" and data is not None:
                    updated = save_custom_product(
                        ing_name.strip(),
                        kcal_val,
                        p_val,
                        f_val,
                        c_val,
                        data=data,
                        base_products=BASE_PRODUCTS,
                    )
                    data.clear()
                    data.update(updated)

                st.session_state.recipe_ingredients.append({
                    "Ингредиент": ing_name.strip(),
                    "Вес (г)": w_val,
                    "Ккал": round(kcal_val * factor, 1),
                    "Белки": round(p_val * factor, 1),
                    "Жиры": round(f_val * factor, 1),
                    "Углеводы": round(c_val * factor, 1),
                })
                st.session_state.ing_form_key += 1
                st.rerun()
    if st.session_state.recipe_ingredients:
        st.subheader("Состав вашего рецепта")
        df_ing = pd.DataFrame(st.session_state.recipe_ingredients)
        st.dataframe(df_ing, use_container_width=True, hide_index=True)

        col_del_ing, col_clear_all = st.columns([2, 1])
        del_ing_idx = col_del_ing.selectbox(
            "Удалить ингредиент:",
            list(range(len(st.session_state.recipe_ingredients))),
            format_func=lambda i: (
                f"{st.session_state.recipe_ingredients[i]['Ингредиент']} "
                f"({st.session_state.recipe_ingredients[i]['Вес (г)']} г)"
            ),
        )
        if col_del_ing.button("Удалить выбранный"):
            st.session_state.recipe_ingredients.pop(del_ing_idx)
            st.rerun()
        if col_clear_all.button("Очистить весь рецепт"):
            st.session_state.recipe_ingredients = []
            st.rerun()

        raw_weight = sum(x["Вес (г)"] for x in st.session_state.recipe_ingredients)
        total_kcal = sum(x["Ккал"] for x in st.session_state.recipe_ingredients)
        total_p = sum(x["Белки"] for x in st.session_state.recipe_ingredients)
        total_f = sum(x["Жиры"] for x in st.session_state.recipe_ingredients)
        total_c = sum(x["Углеводы"] for x in st.session_state.recipe_ingredients)

        st.write(f"**Общий вес сырых продуктов:** {round(raw_weight)} г")
        cooked_weight = st.number_input(
            "Итоговый вес готового блюда после уварки/ужарки (г):",
            min_value=10.0,
            value=float(round(raw_weight)),
            step=10.0,
        )

        final_kcal = round((total_kcal / cooked_weight) * 100, 1)
        final_p = round((total_p / cooked_weight) * 100, 1)
        final_f = round((total_f / cooked_weight) * 100, 1)
        final_c = round((total_c / cooked_weight) * 100, 1)

        with st.container(border=True):
            st.markdown("**Итоговое КБЖУ на 100 г готового блюда:**")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Ккал", f"{final_kcal}")
            m2.metric("Белки", f"{final_p} г")
            m3.metric("Жиры", f"{final_f} г")
            m4.metric("Углеводы", f"{final_c} г")

        with st.form("save_calculated_recipe"):
            st.subheader("Сохранить готовое блюдо в мою книгу")
            r_name = st.text_input("Название готового блюда (например: Сырники домашние)")
            r_cat = st.selectbox("Категория", CATEGORIES)
            r_time = st.selectbox("Время готовки (мин)", COOK_TIMES, index=2)
            r_sub = st.selectbox("Тип (для завтраков и десертов)", SUB_TYPES)
            r_prot = st.selectbox("Основной белок (для обеда/ужина)", PROTEIN_TYPES)

            st.markdown("---")
            add_to_today = st.checkbox("Сразу добавить порцию этого блюда в рацион", value=False)
            portion_grams = st.number_input(
                "Вес съеденной порции (г)",
                min_value=10,
                max_value=2000,
                value=200,
                step=10,
            )

            if st.form_submit_button("Сохранить рецепт в книгу блюд", type="primary", use_container_width=True):
                if r_name.strip():
                    saved_ingredients = [
                        {
                            "name": item["Ингредиент"],
                            "grams": item["Вес (г)"],
                            "kcal": item["Ккал"],
                            "protein": item["Белки"],
                            "fat": item["Жиры"],
                            "carbs": item["Углеводы"],
                        }
                        for item in st.session_state.recipe_ingredients
                    ]
                    updated_data = add_dish(
                        {
                            "name": r_name.strip(),
                            "category": r_cat,
                            "cook_time": r_time,
                            "is_store_bought": False,
                            "sub_type": r_sub,
                            "protein_type": r_prot,
                            "kcal": final_kcal,
                            "protein": final_p,
                            "fat": final_f,
                            "carbs": final_c,
                            "cooked_weight": round(cooked_weight),
                            "ingredients": saved_ingredients,
                        },
                        data,
                    )

                    if add_to_today and updated_data is not None:
                        default_target = (datetime.now(timezone.utc) + timedelta(hours=5)).strftime("%Y-%m-%d")
                        target_date = date_str or st.session_state.get("builder_date", default_target)
                        p_factor = portion_grams / 100.0
                        current_entries = list(get_day_diary(target_date, updated_data))
                        current_entries.append({
                            "meal": r_cat,
                            "name": r_name.strip(),
                            "grams": int(portion_grams),
                            "kcal": round(final_kcal * p_factor),
                            "protein": round(final_p * p_factor, 1),
                            "fat": round(final_f * p_factor, 1),
                            "carbs": round(final_c * p_factor, 1),
                        })
                        updated_data = save_day_diary(target_date, current_entries, updated_data)

                    if data is not None:
                        data.clear()
                        data.update(updated_data)
                    st.session_state.recipe_ingredients = []
                    if add_to_today:
                        st.success(f"Блюдо «{r_name.strip()}» сохранено в книгу и добавлено в рацион ({portion_grams} г)!")
                    else:
                        st.success(f"Блюдо «{r_name.strip()}» успешно сохранено в вашу книгу блюд")
                    st.rerun()
                else:
                    st.error("Укажите название готового блюда")
