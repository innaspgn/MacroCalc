import hashlib
import json
import os
import secrets
import streamlit as st
import streamlit.components.v1 as components
from storage import get_gsheet_client

USERS_FILE = "users.json"

def _hash_password(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()

def _get_users_worksheet():
    sh = get_gsheet_client()
    if sh is None:
        return None
    try:
        return sh.worksheet("users")
    except Exception:
        return sh.add_worksheet(title="users", rows=100, cols=5)

def load_users() -> dict:
    ws = _get_users_worksheet()
    if ws is not None:
        try:
            raw = ws.acell("A1").value
            if raw:
                return json.loads(raw)
        except Exception as e:
            st.error(f"Ошибка чтения списка пользователей: {e}")
        return {}

    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users: dict):
    ws = _get_users_worksheet()
    if ws is not None:
        try:
            ws.update("A1", [[json.dumps(users, ensure_ascii=False)]])
        except Exception as e:
            st.error(f"Ошибка записи пользователей: {e}")
        return

    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=4)

def _read_cookie_token() -> str:
    try:
        cookies = getattr(st, "context", None)
        if cookies and hasattr(cookies, "cookies"):
            val = cookies.cookies.get("macrocalc_token", "")
            if val:
                return str(val)
    except Exception:
        pass
    return ""

def sync_browser_token(token_to_save: str | None = None, clear: bool = False):
    if clear:
        js = """
        <script>
        (function() {
            const targets = [window];
            try { if (window.parent && window.parent !== window) targets.push(window.parent); } catch(e) {}
            targets.forEach(w => {
                try { w.localStorage.removeItem('macrocalc_auth_token'); } catch(e) {}
                try { w.document.cookie = "macrocalc_token=; path=/; max-age=0; SameSite=None; Secure"; } catch(e) {}
                try {
                    const url = new URL(w.location.href);
                    url.searchParams.delete('token');
                    w.history.replaceState({}, '', url.toString());
                } catch(e) {}
            });
        })();
        </script>
        """
        components.html(js, height=0, width=0)
        return

    if token_to_save:
        safe_tok = json.dumps(token_to_save)
        js = f"""
        <script>
        (function() {{
            const tok = {safe_tok};
            const targets = [window];
            try {{ if (window.parent && window.parent !== window) targets.push(window.parent); }} catch(e) {{}}
            targets.forEach(w => {{
                try {{ w.localStorage.setItem('macrocalc_auth_token', tok); }} catch(e) {{}}
                try {{ w.document.cookie = "macrocalc_token=" + encodeURIComponent(tok) + "; path=/; max-age=31536000; SameSite=None; Secure"; }} catch(e) {{}}
                try {{
                    const url = new URL(w.location.href);
                    if (url.searchParams.get('token') !== tok) {{
                        url.searchParams.set('token', tok);
                        w.history.replaceState({{}}, '', url.toString());
                    }}
                }} catch(e) {{}}
            }});
        }})();
        </script>
        """
        components.html(js, height=0, width=0)
    else:
        js = """
        <script>
        (function() {
            function getCookie(w, name) {
                try {
                    const m = w.document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
                    return m ? decodeURIComponent(m[1]) : '';
                } catch(e) { return ''; }
            }
            let saved = '';
            const targets = [window];
            try { if (window.parent && window.parent !== window) targets.push(window.parent); } catch(e) {}
            for (const w of targets) {
                try { saved = w.localStorage.getItem('macrocalc_auth_token') || ''; } catch(e) {}
                if (!saved) saved = getCookie(w, 'macrocalc_token');
                if (saved) break;
            }
            if (saved) {
                for (const w of targets) {
                    try {
                        const url = new URL(w.location.href);
                        if (!url.searchParams.get('token')) {
                            url.searchParams.set('token', saved);
                            w.location.replace(url.toString());
                            break;
                        }
                    } catch(e) {}
                }
            }
        })();
        </script>
        """
        components.html(js, height=0, width=0)

def try_auto_login() -> bool:
    if st.session_state.get("current_user"):
        tok = st.session_state.get("auth_token")
        if tok:
            if st.query_params.get("token") != tok:
                st.query_params["token"] = tok
            sync_browser_token(token_to_save=tok)
        return True

    token = st.query_params.get("token", "") or _read_cookie_token()
    if not token:
        sync_browser_token()
        return False

    users = load_users()
    for uname, info in users.items():
        if info.get("token") and secrets.compare_digest(str(info["token"]), str(token)):
            st.session_state.current_user = uname
            st.session_state.display_name = info.get("name", uname)
            st.session_state.auth_token = str(token)
            st.query_params["token"] = str(token)
            sync_browser_token(token_to_save=str(token))
            return True
    return False

def logout_user():
    uname = st.session_state.get("current_user")
    if uname:
        users = load_users()
        if uname in users and "token" in users[uname]:
            del users[uname]["token"]
            save_users(users)
    st.query_params.clear()
    st.session_state.current_user = None
    st.session_state.pop("display_name", None)
    st.session_state.pop("auth_token", None)
    st.session_state.pop("screen", None)
    sync_browser_token(clear=True)
def render_auth_screen():
    st.subheader("Вход в личный кабинет")
    tab_login, tab_reg = st.tabs(["Войти", "Регистрация"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Логин или имя пользователя")
            password = st.text_input("Пароль", type="password")
            remember_me = st.checkbox("Запомнить меня навсегда на этом устройстве", value=True)
            if st.form_submit_button("Войти", type="primary", use_container_width=True):
                uname = username.strip().lower()
                users = load_users()
                if uname in users and users[uname]["password"] == _hash_password(password):
                    st.session_state.current_user = uname
                    st.session_state.display_name = users[uname].get("name", username.strip())
                    if remember_me:
                        token = users[uname].get("token") or secrets.token_urlsafe(24)
                        users[uname]["token"] = token
                        save_users(users)
                        st.session_state.auth_token = token
                        st.query_params["token"] = token
                    else:
                        st.query_params.clear()
                    st.rerun()
                else:
                    st.error("Неверный логин или пароль")

    with tab_reg:
        with st.form("register_form"):
            new_name = st.text_input("Ваше имя")
            new_username = st.text_input("Придумайте логин (латиницей или цифрами)")
            new_password = st.text_input("Придумайте пароль", type="password")
            confirm_password = st.text_input("Повторите пароль", type="password")
            if st.form_submit_button("Создать аккаунт", type="primary", use_container_width=True):
                uname = new_username.strip().lower()
                if not new_name.strip() or not uname or not new_password:
                    st.error("Заполните все поля")
                elif new_password != confirm_password:
                    st.error("Пароли не совпадают")
                elif len(new_password) < 4:
                    st.error("Пароль должен содержать минимум 4 символа")
                else:
                    users = load_users()
                    if uname in users:
                        st.error("Этот логин уже занят, выберите другой")
                    else:
                        token = secrets.token_urlsafe(24)
                        users[uname] = {
                            "name": new_name.strip(),
                            "password": _hash_password(new_password),
                            "token": token,
                        }
                        save_users(users)
                        st.session_state.current_user = uname
                        st.session_state.display_name = new_name.strip()
                        st.session_state.auth_token = token
                        st.query_params["token"] = token
                        st.success("Аккаунт создан")
                        st.rerun()

def update_user_credentials(username: str, new_display_name: str, new_password: str = "") -> tuple[bool, str]:
    users = load_users()
    if username not in users:
        return False, "Пользователь не найден"
    if new_display_name.strip():
        users[username]["name"] = new_display_name.strip()
        st.session_state.display_name = new_display_name.strip()
    if new_password:
        if len(new_password) < 4:
            return False, "Новый пароль должен содержать минимум 4 символа"
        users[username]["password"] = _hash_password(new_password)
    save_users(users)
    return True, "Данные аккаунта обновлены"

def delete_user_account(username: str):
    users = load_users()
    if username in users:
        del users[username]
        save_users(users)
