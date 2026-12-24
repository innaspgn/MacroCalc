import streamlit as st

from auth import logout_user, render_auth_screen, try_auto_login
from screen_builder import show_builder_screen
from screen_onboarding import (
    show_calc_screen,
    show_measurements_screen,
    show_summary_screen,
)
from screen_profile import show_profile_screen
from screen_ration import show_ration_screen
from screen_workouts import show_workouts_screen
from storage import invalidate_data_cache, load_data
from ui_components import inject_ui_transitions

st.set_page_config(
    page_title="Дневник питания и тренировок",
    page_icon="🌿",
    layout="centered",
    initial_sidebar_state="collapsed",
)

inject_ui_transitions()

if "current_user" not in st.session_state:
    st.session_state.current_user = None

try_auto_login()
if st.session_state.get("auth_token") and st.query_params.get("token") != st.session_state["auth_token"]:
    st.query_params["token"] = st.session_state["auth_token"]


if not st.session_state.current_user:
    st.title("Калькулятор КБЖУ")
    render_auth_screen()
    st.stop()

data = load_data()

valid_screens = {"calc", "measurements", "summary", "ration", "builder", "workouts", "profile"}
if st.session_state.get("screen") not in valid_screens:
    st.session_state.screen = "ration" if data.get("onboarded") else "calc"

def go_to(screen_name: str):
    st.session_state.screen = screen_name
    st.rerun()

SCREEN_TITLES = {
    "calc": "Калькулятор КБЖУ",
    "measurements": "Калькулятор КБЖУ",
    "summary": "Калькулятор КБЖУ",
    "ration": "Калькулятор КБЖУ",
    "builder": "Конструктор меню",
    "workouts": "Дневник тренировок",
    "profile": "Мой профиль",
}

current_title = SCREEN_TITLES.get(st.session_state.screen, "Калькулятор КБЖУ")

top_left, top_right = st.columns([4, 1], vertical_alignment="center")
with top_left:
    st.title(current_title)
    display_name = st.session_state.get("display_name")
    if display_name:
        st.caption(f"Пользователь: {display_name}")
with top_right:
    if st.button("Выйти", use_container_width=True):
        invalidate_data_cache(st.session_state.current_user)
        logout_user()
        st.rerun()

wizard_screens = {"calc", "measurements", "summary"}
if data.get("onboarded") and st.session_state.screen not in wizard_screens:
    curr_screen = st.session_state.screen
    nav1, nav2, nav3 = st.columns(3)
    with nav1:
        if st.button(
            "Рацион",
            type="primary" if curr_screen in ("ration", "builder") else "secondary",
            use_container_width=True,
        ):
            go_to("ration")
    with nav2:
        if st.button(
            "Тренировки",
            type="primary" if curr_screen == "workouts" else "secondary",
            use_container_width=True,
        ):
            go_to("workouts")
    with nav3:
        if st.button(
            "Профиль",
            type="primary" if curr_screen == "profile" else "secondary",
            use_container_width=True,
        ):
            go_to("profile")
    st.write("")

if st.session_state.screen == "calc":
    show_calc_screen(data, go_to)
elif st.session_state.screen == "measurements":
    show_measurements_screen(data, go_to)
elif st.session_state.screen == "summary":
    show_summary_screen(data, go_to)
elif st.session_state.screen == "builder":
    show_builder_screen(data, go_to)
elif st.session_state.screen == "workouts":
    show_workouts_screen(data, go_to)
elif st.session_state.screen == "profile":
    show_profile_screen(data, go_to)
else:
    show_ration_screen(data, go_to)
