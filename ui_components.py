import html
import streamlit as st
import streamlit.components.v1 as components

def inject_ui_transitions() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink-main: #182220;
            --ink-muted: #586965;
            --glass-bg: rgba(255, 255, 255, 0.56);
            --glass-strong: rgba(255, 255, 255, 0.78);
            --glass-border: rgba(255, 255, 255, 0.86);
            --glass-shadow: 0 18px 40px rgba(24, 38, 35, 0.07);
            --accent-dark: #16211F;
            --accent-dark-hover: #273835;
            --accent-warm: #2A8574;
            --protein: #257A60;
            --fat: #D18E45;
            --carbs: #47799E;
        }

        @keyframes screenFadeSlide {
            0% {
                opacity: 0;
                transform: translateY(8px);
            }
            100% {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .stApp,
        [data-testid="stAppViewContainer"] {
            background-color: #EDF3F1 !important;
            background-image:
                radial-gradient(circle at 14% 16%, rgba(192, 224, 214, 0.88) 0%, transparent 48%),
                radial-gradient(circle at 86% 22%, rgba(202, 226, 232, 0.80) 0%, transparent 48%),
                radial-gradient(circle at 76% 84%, rgba(207, 232, 221, 0.85) 0%, transparent 50%),
                radial-gradient(circle at 20% 82%, rgba(235, 243, 241, 0.95) 0%, transparent 46%) !important;
            background-attachment: fixed !important;
            color: var(--ink-main) !important;
        }

        /* Полное скрытие шапки, футера и нижних бейджей Streamlit Cloud на ПК и телефоне */
        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        [data-testid="stBottomBlockContainer"],
        [data-testid="manage-app-button"],
        [class*="viewerBadge"],
        [class*="profileContainer"],
        [class*="StatusWidget"],
        a[href*="streamlit.io"],
        #MainMenu,
        footer,
        .stAppDeployButton {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
            height: 0 !important;
            width: 0 !important;
        }

        section.main .block-container,
        [data-testid="stMainBlockContainer"] {
            animation: screenFadeSlide 0.25s cubic-bezier(0.22, 1, 0.36, 1);
            max-width: 780px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
        }

        /* Главная общая стеклянная карточка страницы для ВСЕХ вкладок */
        [data-testid="stMainBlockContainer"] > div > div[data-testid="stVerticalBlock"],
        section.main .block-container > div > div[data-testid="stVerticalBlock"],
        div[data-testid="stVerticalBlock"]:has(> div > div[data-testid="stHorizontalBlock"] h1) {
            border-radius: 28px !important;
            border: 1px solid var(--glass-border) !important;
            background: var(--glass-bg) !important;
            backdrop-filter: blur(18px) saturate(135%) !important;
            -webkit-backdrop-filter: blur(18px) saturate(135%) !important;
            box-shadow: var(--glass-shadow) !important;
            padding: 24px 26px 28px 26px !important;
        }

        /* Внутренние карточки и формы */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {
            border-radius: 24px !important;
            border: 1px solid var(--glass-border) !important;
            background: var(--glass-bg) !important;
            backdrop-filter: blur(16px) saturate(130%) !important;
            -webkit-backdrop-filter: blur(16px) saturate(130%) !important;
            box-shadow: 0 12px 30px rgba(24, 38, 35, 0.05) !important;
            padding: 18px 20px 22px 20px !important;
        }

        h1, h2, h3, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
            color: var(--ink-main) !important;
            font-weight: 700 !important;
            letter-spacing: -0.025em;
        }
        /* Вкладки (Tabs) */
        button[data-baseweb="tab"] {
            color: var(--ink-muted) !important;
            font-weight: 600 !important;
            border-radius: 999px !important;
            padding: 6px 14px !important;
            transition: all 0.18s ease !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #FFFFFF !important;
            background: var(--accent-dark) !important;
        }
        div[data-baseweb="tab-highlight"],
        div[data-baseweb="tab-border"] {
            display: none !important;
        }

        /* Поля ввода */
        div[data-baseweb="input"],
        div[data-baseweb="select"] > div,
        div[data-baseweb="textarea"] {
            border-radius: 16px !important;
            border: 1px solid var(--glass-border) !important;
            background: var(--glass-strong) !important;
            backdrop-filter: blur(10px) !important;
            color: var(--ink-main) !important;
            box-shadow: 0 4px 12px rgba(24, 38, 35, 0.03) !important;
        }
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="select"] > div:focus-within,
        div[data-baseweb="textarea"]:focus-within {
            border-color: var(--accent-dark) !important;
            background: rgba(255, 255, 255, 0.9) !important;
            box-shadow: 0 0 0 3px rgba(22, 33, 31, 0.1) !important;
        }
        input, textarea {
            color: var(--ink-main) !important;
        }

        div[role="radiogroup"] label,
        div[data-testid="stCheckbox"] label {
            color: var(--ink-main) !important;
        }

        /* Обычные стеклянные кнопки */
        div.stButton > button,
        div[data-testid="stDownloadButton"] > button {
            border-radius: 999px !important;
            border: 1px solid var(--glass-border) !important;
            background: var(--glass-strong) !important;
            backdrop-filter: blur(12px) !important;
            color: var(--ink-main) !important;
            font-weight: 600 !important;
            padding: 0.58rem 1.25rem !important;
            box-shadow: 0 6px 16px rgba(24, 38, 35, 0.06) !important;
            transition: transform 0.16s ease, box-shadow 0.2s ease, background 0.2s ease !important;
        }

        div.stButton > button:hover,
        div[data-testid="stDownloadButton"] > button:hover {
            transform: translateY(-2px) !important;
            background: rgba(255, 255, 255, 0.92) !important;
            box-shadow: 0 10px 22px rgba(24, 38, 35, 0.11) !important;
        }

        div.stButton > button:active,
        div[data-testid="stDownloadButton"] > button:active {
            transform: translateY(0) !important;
        }

        /* Главные темные кнопки-капсулы */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {
            border-radius: 999px !important;
            border: none !important;
            color: #FFFFFF !important;
            background: var(--accent-dark) !important;
            font-weight: 600 !important;
            padding: 0.65rem 1.4rem !important;
            box-shadow: 0 10px 24px rgba(22, 33, 31, 0.22) !important;
            transition: transform 0.16s ease, box-shadow 0.2s ease, background 0.2s ease !important;
        }

        div.stButton > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover {
            transform: translateY(-2px) !important;
            background: var(--accent-dark-hover) !important;
            box-shadow: 0 14px 28px rgba(22, 33, 31, 0.28) !important;
        }

        div[data-testid="stMetric"] {
            background: var(--glass-strong);
            backdrop-filter: blur(12px);
            border: 1px solid var(--glass-border);
            border-radius: 20px;
            padding: 12px 16px;
            box-shadow: 0 6px 16px rgba(24, 38, 35, 0.04);
        }

        div[data-testid="stExpander"],
        div[data-testid="stDataFrame"],
        div[data-testid="stTable"] {
            border-radius: 20px !important;
            overflow: hidden;
            border: 1px solid var(--glass-border) !important;
            background: var(--glass-bg) !important;
            backdrop-filter: blur(14px) !important;
        }

        /* Аккуратный ползунок (Slider) без заливки цифр */
        div[data-testid="stSlider"] div[role="slider"] {
            background-color: var(--accent-warm) !important;
            border-color: var(--accent-warm) !important;
            box-shadow: 0 2px 8px rgba(42, 133, 116, 0.35) !important;
        }
        div[data-testid="stSlider"] div[data-testid="stSliderThumbValue"] {
            color: var(--accent-warm) !important;
            background: transparent !important;
            font-weight: 700 !important;
        }
        div[data-testid="stSlider"] [data-testid="stTickBarMin"],
        div[data-testid="stSlider"] [data-testid="stTickBarMax"] {
            color: var(--ink-muted) !important;
            background: transparent !important;
        }
        /* Карточка кольца калорий и полосок БЖУ */
        .macro-summary-card {
            display: flex;
            align-items: center;
            gap: 24px;
            border-radius: 24px;
            border: 1px solid var(--glass-border);
            background: rgba(255, 255, 255, 0.45);
            box-shadow: 0 12px 30px rgba(24, 38, 35, 0.05);
            padding: 20px 24px 24px 20px;
            margin-bottom: 16px;
        }
        .ring-tile {
            width: 176px;
            height: 176px;
            flex: 0 0 176px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 24px;
            border: 1px solid rgba(255, 255, 255, 0.9);
            background: rgba(255, 255, 255, 0.65);
            box-shadow: 0 12px 28px rgba(24, 38, 35, 0.06);
        }
        .ring-wrap {
            position: relative;
            width: 136px;
            height: 136px;
        }
        .donut-svg {
            width: 100%;
            height: 100%;
            transform: rotate(-90deg);
        }
        .donut-track {
            fill: none;
            stroke: rgba(24, 34, 32, 0.08);
            stroke-width: 10.5;
        }
        .donut-fill {
            fill: none;
            stroke: var(--accent-warm);
            stroke-width: 10.5;
            stroke-linecap: round;
            transition: stroke-dashoffset 0.45s ease;
        }
        .ring-center {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            line-height: 1.15;
        }
        .ring-kcal {
            font-size: 24px;
            font-weight: 700;
            color: var(--ink-main);
            letter-spacing: -0.02em;
        }
        .ring-sub {
            font-size: 11px;
            color: var(--ink-muted);
            margin-top: 2px;
        }
        .ring-pct {
            font-size: 11px;
            font-weight: 700;
            color: var(--accent-warm);
            margin-top: 3px;
        }
        .macros-col {
            flex: 1 1 auto;
            min-width: 0;
        }
        .rem-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 12.5px;
            font-weight: 600;
            padding: 5px 14px;
            border-radius: 999px;
            margin-bottom: 14px;
        }
        .mini-item {
            margin-bottom: 12px;
        }
        .mini-item:last-child {
            margin-bottom: 0;
        }
        .mini-head {
            display: flex;
            justify-content: space-between;
            font-size: 13px;
            color: var(--ink-main);
            margin-bottom: 5px;
        }
        .mini-bar {
            height: 8px;
            background: rgba(24, 34, 32, 0.08);
            border-radius: 999px;
            overflow: hidden;
        }
        .mini-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.4s ease;
        }
        .p-fill { background: linear-gradient(90deg, var(--protein) 0%, #52A382 100%); }
        .f-fill { background: linear-gradient(90deg, var(--fat) 0%, #E8AA68 100%); }
        .c-fill { background: linear-gradient(90deg, var(--carbs) 0%, #789EC2 100%); }

        @media (max-width: 560px) {
            .macro-summary-card {
                flex-direction: column;
                align-items: stretch;
            }
            .ring-tile {
                margin: 0 auto;
            }
        }

        @media (prefers-reduced-motion: reduce) {
            section.main .block-container,
            [data-testid="stMainBlockContainer"],
            div.stButton > button,
            div[data-testid="stFormSubmitButton"] > button,
            .donut-fill,
            .mini-fill {
                animation: none !important;
                transition: none !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    components.html(
        """
        <script>
        (function() {
            function hideBadges() {
                try {
                    const doc = window.parent.document;
                    const selectors = [
                        '[data-testid="manage-app-button"]',
                        '[class*="viewerBadge"]',
                        '[class*="profileContainer"]',
                        'a[href*="streamlit.io"]',
                        'footer'
                    ];
                    selectors.forEach(sel => {
                        doc.querySelectorAll(sel).forEach(el => {
                            el.style.setProperty('display', 'none', 'important');
                        });
                    });
                } catch (e) {}
            }
            hideBadges();
            setInterval(hideBadges, 800);
        })();
        </script>
        """,
        height=0,
        width=0,
    )

def render_macro_ring_card(
    eaten_kcal: float,
    target_kcal: float,
    protein_g: float,
    target_protein_g: float,
    fat_g: float,
    target_fat_g: float,
    carbs_g: float,
    target_carbs_g: float,
) -> None:
    target_kcal = max(float(target_kcal or 0), 1.0)
    eaten_kcal_num = float(eaten_kcal or 0)
    pct = min(max((eaten_kcal_num / target_kcal) * 100.0, 0.0), 100.0)
    remaining = round(target_kcal - eaten_kcal_num)

    radius = 46
    circumference = 2 * 3.14159265 * radius
    dash_offset = circumference * (1.0 - pct / 100.0)

    def _pct(val: float, target: float) -> float:
        t = max(float(target or 0), 1.0)
        return min(max((float(val or 0) / t) * 100.0, 0.0), 100.0)

    p_val = float(protein_g or 0)
    tp_val = float(target_protein_g or 0)
    f_val = float(fat_g or 0)
    tf_val = float(target_fat_g or 0)
    c_val = float(carbs_g or 0)
    tc_val = float(target_carbs_g or 0)

    p_pct = _pct(p_val, tp_val)
    f_pct = _pct(f_val, tf_val)
    c_pct = _pct(c_val, tc_val)

    rem_text = f"Осталось: {remaining}" if remaining >= 0 else f"Перебор: {abs(remaining)}"
    rem_bg = "rgba(37, 122, 96, 0.14)" if remaining >= 0 else "rgba(196, 69, 54, 0.14)"
    rem_fg = "#1D5E4A" if remaining >= 0 else "#9E2A2B"
    rem_safe = html.escape(rem_text)

    bars_html = ""
    for label, cur, tgt, ratio, css_cls in (
        ("Белки", p_val, tp_val, p_pct, "p-fill"),
        ("Жиры", f_val, tf_val, f_pct, "f-fill"),
        ("Углеводы", c_val, tc_val, c_pct, "c-fill"),
    ):
        bars_html += (
            f'<div class="mini-item">'
            f'<div class="mini-head"><span>{label}</span><strong>{round(cur)} / {round(tgt)} г</strong></div>'
            f'<div class="mini-bar"><div class="mini-fill {css_cls}" style="width:{ratio:.1f}%;"></div></div>'
            f'</div>'
        )

    card_html = (
        f'<div class="macro-summary-card">'
        f'<div class="ring-tile">'
        f'<div class="ring-wrap">'
        f'<svg class="donut-svg" viewBox="0 0 120 120">'
        f'<circle cx="60" cy="60" r="{radius}" class="donut-track" />'
        f'<circle cx="60" cy="60" r="{radius}" class="donut-fill" '
        f'stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}" />'
        f'</svg>'
        f'<div class="ring-center">'
        f'<div class="ring-kcal">{round(eaten_kcal_num)}</div>'
        f'<div class="ring-sub">из {round(target_kcal)} ккал</div>'
        f'<div class="ring-pct">{round(pct)}%</div>'
        f'</div>'
        f'</div>'
        f'</div>'
        f'<div class="macros-col">'
        f'<div class="rem-badge" style="background:{rem_bg};color:{rem_fg};">{rem_safe}</div>'
        f'{bars_html}'
        f'</div>'
        f'</div>'
    )

    st.markdown(card_html, unsafe_allow_html=True)
