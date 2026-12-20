import random


def filter_dishes(dishes: list, category: str, filters: dict) -> list:
    result = []
    max_time = filters.get("max_time", "Не важно")

    for d in dishes:
        if d.get("category") != category:
            continue

        if max_time != "Не важно":
            if d.get("cook_time", 15) > int(max_time):
                continue

        if category == "Завтрак":
            b_type = filters.get("breakfast_type", "Оба")
            if b_type != "Оба" and d.get("sub_type") != b_type:
                continue

        if category in ["Обед", "Ужин"]:
            p_type = filters.get("protein_type", "Любой")
            if p_type != "Любой" and d.get("protein_type") not in [p_type, "Без мяса/рыбы"]:
                continue

        if category == "Десерт":
            d_type = filters.get("dessert_type", "Любые")
            if d_type != "Любые" and d.get("sub_type") != d_type:
                continue

        if category == "Перекус":
            if not filters.get("allow_store_snacks", True) and d.get("is_store_bought", False):
                continue

        result.append(d)
    return result


def _pick_dish(candidates: list, used_names: set) -> dict:
    fresh = [d for d in candidates if d.get("name") not in used_names]
    pool = fresh if fresh else candidates
    chosen = random.choice(pool)
    used_names.add(chosen.get("name"))
    return chosen


def build_ration_plan(dishes: list, targets: dict, existing_entries: list, mode: str, filters: dict) -> list:
    """
    Собирает рацион либо с нуля ('all'), либо добавляя недостающие приемы ('missing').
    Автоматически подгоняет граммовку блюд под оставшиеся калории и избегает лишних повторов.
    """
    base_entries = [] if mode == "all" else [e.copy() for e in existing_entries]
    existing_meals = {e["meal"] for e in base_entries}
    used_names = {e["name"] for e in base_entries}

    target_kcal = max(float(targets.get("kcal", 0)), 0.0)
    used_kcal = sum(float(e.get("kcal", 0)) for e in base_entries)
    rem_kcal = max(target_kcal - used_kcal, 0.0)

    if rem_kcal < 80:
        return base_entries

    plan_slots = []
    if mode == "all" or "Завтрак" not in existing_meals:
        plan_slots.append(("Завтрак", 0.25))
    if mode == "all" or "Обед" not in existing_meals:
        plan_slots.append(("Обед", 0.35))
    if mode == "all" or "Ужин" not in existing_meals:
        plan_slots.append(("Ужин", 0.25))

    if mode == "all" or ("Перекус" not in existing_meals and "Десерт" not in existing_meals):
        has_desserts = len(filter_dishes(dishes, "Десерт", filters)) > 0
        slot_cat = "Десерт" if (has_desserts and random.choice([True, False])) else "Перекус"
        plan_slots.append((slot_cat, 0.15))

    if not plan_slots:
        return base_entries

    total_weight = sum(w for _, w in plan_slots)
    new_entries = []

    for cat, weight in plan_slots:
        candidates = filter_dishes(dishes, cat, filters)
        if not candidates:
            candidates = [d for d in dishes if d.get("category") == cat]
        if not candidates:
            continue

        chosen = _pick_dish(candidates, used_names)
        slot_kcal = rem_kcal * (weight / total_weight)

        kcal_per_100 = float(chosen.get("kcal", 0))
        if kcal_per_100 > 0:
            grams = max(round((slot_kcal / kcal_per_100) * 100 / 5) * 5, 30)
            factor = grams / 100.0
            new_entries.append({
                "meal": cat,
                "name": chosen["name"],
                "grams": grams,
                "kcal": round(kcal_per_100 * factor),
                "protein": round(float(chosen.get("protein", 0)) * factor, 1),
                "fat": round(float(chosen.get("fat", 0)) * factor, 1),
                "carbs": round(float(chosen.get("carbs", 0)) * factor, 1),
            })

    return base_entries + new_entries