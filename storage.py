import copy
import hashlib
import json
import os
import re
from datetime import datetime

import gspread
import streamlit as st
from google.oauth2.service_account import Credentials

_G_DOMAIN = "www" + chr(46) + "googleapis" + chr(46) + "com"
SHEETS_SCOPES = [
    f"https://{_G_DOMAIN}/auth/spreadsheets",
    f"https://{_G_DOMAIN}/auth/drive",
]

DEFAULT_DATA = {
    "schema_version": 1,
    "onboarded": False,
    "targets_changed": False,
    "profile": {
        "gender": "Женский",
        "age": 30,
        "height": 175,
        "weight": 60.0,
        "activity": "Легкая активность (1–3 легкие тренировки в неделю или прогулки)",
        "goal": "Рекомпозиция",
        "hormones": "Нет особенностей",
        "takes_meds": False,
    },
    "targets": {
        "kcal": 2000,
        "protein": 100,
        "fat": 60,
        "carbs": 250,
    },
    "measurements": [],
    "dishes": [],
    "custom_products": [],
    "diary_by_date": {},
    "water_by_date": {},
    "workouts_by_date": {},
}

def _sanitize_username(username: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", (username or "default").strip().lower())
    return cleaned[:40] or "default"

def _sheet_title_for_user(username: str) -> str:
    safe = _sanitize_username(username)
    digest = hashlib.sha256(username.encode("utf-8")).hexdigest()[:6]
    prefix = f"d_{digest}_"
    return f"{prefix}{safe}"[:30]

@st.cache_resource(ttl=300)
def _cached_gsheet_spreadsheet(creds_json: str, sheet_url: str):
    creds_dict = json.loads(creds_json)
    creds = Credentials.from_service_account_info(creds_dict, scopes=SHEETS_SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_url(sheet_url)

def get_gsheet_client():
    try:
        if "gcp_service_account" not in st.secrets or "sheet_url" not in st.secrets:
            return None
        creds_dict = dict(st.secrets["gcp_service_account"])
        if "private_key" in creds_dict:
            creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
        return _cached_gsheet_spreadsheet(
            json.dumps(creds_dict, sort_keys=True),
            str(st.secrets["sheet_url"]),
        )
    except Exception as e:
        st.error(f"Нет связи с Google Таблицей (проверьте Secrets): {e}")
        return None

def _normalize_data(raw_data: dict | None) -> dict:
    data = copy.deepcopy(DEFAULT_DATA)
    if not isinstance(raw_data, dict):
        return data

    for key, default_val in DEFAULT_DATA.items():
        if key not in raw_data:
            continue
        if isinstance(default_val, dict) and isinstance(raw_data[key], dict):
            merged = copy.deepcopy(default_val)
            merged.update(raw_data[key])
            data[key] = merged
        else:
            data[key] = raw_data[key]

    data["schema_version"] = DEFAULT_DATA["schema_version"]
    return data

def _local_user_file(username: str) -> str:
    return f"user_data_{_sanitize_username(username)}.json"

def invalidate_data_cache(username: str | None = None):
    cache = st.session_state.get("_data_cache")
    if not isinstance(cache, dict):
        return
    if username is None:
        cache.clear()
    else:
        cache.pop(username, None)

def load_data(force_reload: bool = False) -> dict:
    user = st.session_state.get("current_user", "default")
    cache = st.session_state.setdefault("_data_cache", {})
    if not force_reload and user in cache:
        return cache[user]

    sh = get_gsheet_client()
    if sh is not None:
        ws_name = _sheet_title_for_user(user)
        try:
            ws = sh.worksheet(ws_name)
            raw = ws.acell("A1").value
            if raw:
                data = _normalize_data(json.loads(raw))
                cache[user] = data
                return data
        except gspread.WorksheetNotFound:
            fresh = _normalize_data(None)
            save_data(fresh, username=user)
            return fresh
        except Exception as e:
            st.warning(f"Не удалось прочитать лист пользователя из Google Таблицы: {e}")
            return _normalize_data(None)

        fresh = _normalize_data(None)
        save_data(fresh, username=user)
        return fresh

    file_path = _local_user_file(user)
    if not os.path.exists(file_path):
        fresh = _normalize_data(None)
        save_data(fresh, username=user)
        return fresh

    with open(file_path, "r", encoding="utf-8") as f:
        data = _normalize_data(json.load(f))
    cache[user] = data
    return data
def save_data(data: dict, username: str | None = None):
    user = username or st.session_state.get("current_user", "default")
    normalized = _normalize_data(data)

    cache = st.session_state.setdefault("_data_cache", {})
    cache[user] = normalized

    sh = get_gsheet_client()
    if sh is not None:
        ws_name = _sheet_title_for_user(user)
        try:
            try:
                ws = sh.worksheet(ws_name)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(title=ws_name, rows=10, cols=5)
            ws.update("A1", [[json.dumps(normalized, ensure_ascii=False)]])
        except Exception as e:
            st.error(f"Ошибка сохранения в Google Таблицу: {e}")
        return

    file_path = _local_user_file(user)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(normalized, f, ensure_ascii=False, indent=4)

def add_measurement(record: dict, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    entry = dict(record)
    entry["date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    current.setdefault("measurements", []).append(entry)
    current.setdefault("profile", {})["weight"] = entry["weight"]
    save_data(current)
    return current

def add_dish(dish: dict, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    current.setdefault("dishes", []).append(dict(dish))
    save_data(current)
    return current

def save_custom_product(
    name: str,
    kcal: float,
    p: float,
    f: float,
    c: float,
    data: dict | None = None,
    base_products: list | None = None,
) -> dict:
    current = data if data is not None else load_data()
    clean_name = (name or "").strip()
    if not clean_name:
        return current

    lower_name = clean_name.lower()
    if base_products and any(b["name"].strip().lower() == lower_name for b in base_products):
        return current

    custom_list = current.setdefault("custom_products", [])
    existing_idx = next(
        (i for i, item in enumerate(custom_list) if item["name"].strip().lower() == lower_name),
        None,
    )

    prod_obj = {
        "name": clean_name,
        "kcal": round(float(kcal or 0.0), 1),
        "p": round(float(p or 0.0), 1),
        "f": round(float(f or 0.0), 1),
        "c": round(float(c or 0.0), 1),
    }
    if existing_idx is not None:
        custom_list[existing_idx] = prod_obj
    else:
        custom_list.append(prod_obj)

    save_data(current)
    return current

def delete_custom_product(index: int, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    custom_list = current.get("custom_products", [])
    if 0 <= index < len(custom_list):
        custom_list.pop(index)
        save_data(current)
    return current

def get_day_diary(date_str: str, data: dict | None = None) -> list:
    current = data if data is not None else load_data()
    return current.setdefault("diary_by_date", {}).get(date_str, [])

def save_day_diary(date_str: str, entries: list, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    current.setdefault("diary_by_date", {})[date_str] = entries
    save_data(current)
    return current

def get_day_water(date_str: str, data: dict | None = None) -> int:
    current = data if data is not None else load_data()
    return int(current.get("water_by_date", {}).get(date_str, 0))

def save_day_water(date_str: str, ml: int, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    current.setdefault("water_by_date", {})[date_str] = max(0, int(ml))
    save_data(current)
    return current

def get_day_workouts(date_str: str, data: dict | None = None) -> list:
    current = data if data is not None else load_data()
    return current.get("workouts_by_date", {}).get(date_str, [])

def save_day_workouts(date_str: str, entries: list, data: dict | None = None) -> dict:
    current = data if data is not None else load_data()
    current.setdefault("workouts_by_date", {})[date_str] = entries
    save_data(current)
    return current

def delete_user_data(username: str):
    invalidate_data_cache(username)
    sh = get_gsheet_client()
    if sh is not None:
        ws_name = _sheet_title_for_user(username)
        try:
            ws = sh.worksheet(ws_name)
            sh.del_worksheet(ws)
        except Exception:
            pass
        return

    file_path = _local_user_file(username)
    if os.path.exists(file_path):
        os.remove(file_path)
