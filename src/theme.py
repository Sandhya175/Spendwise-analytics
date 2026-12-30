"""
Shared Streamlit Theme, UI Components & Independent Profile Selector.

Injects the dark navy + violet visual styling across every page and ensures
strict multi-profile isolation through `render_sidebar()`.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

import config
from src import database, sample_data


def _ensure_db_ready() -> None:
    """Guarantee SQLite schema and synthetic demo profiles exist on first launch."""
    if not config.DB_PATH.exists():
        sample_data.seed_database_with_sample_data(db_path=config.DB_PATH)
    else:
        database.init_db(db_path=config.DB_PATH, seed_defaults=True)


def inject_theme() -> None:
    """Inject modern dark navy & violet CSS styling into the active Streamlit page."""
    st.markdown(
        f"""
        <style>
        /* Main app background */
        .stApp {{
            background: radial-gradient(circle at 12% 10%, rgba(124,58,237,0.12), transparent 38%),
                        radial-gradient(circle at 88% 15%, rgba(56,189,248,0.08), transparent 35%),
                        {config.THEME['bg_primary']};
            color: {config.THEME['text_primary']};
        }}

        /* Sidebar styling */
        section[data-testid="stSidebar"] {{
            background-color: {config.THEME['bg_secondary']};
            border-right: 1px solid {config.THEME['border']};
        }}

        /* Brand Header Card */
        .sw-brand {{
            background: linear-gradient(135deg, rgba(124,58,237,0.28), rgba(22,32,58,0.92));
            border: 1px solid rgba(167,139,250,0.35);
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 14px;
        }}
        .sw-brand-title {{
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: 0.4px;
            color: #F8FAFC;
            margin: 0;
        }}
        .sw-brand-sub {{
            font-size: 0.72rem;
            color: {config.THEME['accent_secondary']};
            margin: 2px 0 0 0;
        }}

        /* Page Hero Banner */
        .sw-hero {{
            background: linear-gradient(135deg, rgba(22,32,58,0.92), rgba(124,58,237,0.18));
            border: 1px solid {config.THEME['border']};
            border-left: 4px solid {config.THEME['accent_primary']};
            border-radius: 14px;
            padding: 18px 22px;
            margin-bottom: 20px;
        }}
        .sw-hero h1 {{
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
            color: {config.THEME['text_primary']};
        }}
        .sw-hero p {{
            margin: 6px 0 0 0;
            font-size: 0.92rem;
            color: {config.THEME['text_muted']};
        }}

        /* KPI Cards */
        .sw-kpi-card {{
            background: {config.THEME['bg_card']};
            border: 1px solid {config.THEME['border']};
            border-radius: 14px;
            padding: 16px 18px;
            transition: border-color 0.2s ease, transform 0.15s ease;
            height: 100%;
        }}
        .sw-kpi-card:hover {{
            border-color: {config.THEME['accent_secondary']};
            transform: translateY(-1px);
        }}
        .sw-kpi-label {{
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.7px;
            color: {config.THEME['text_muted']};
            margin-bottom: 6px;
        }}
        .sw-kpi-value {{
            font-size: 1.48rem;
            font-weight: 700;
            color: {config.THEME['text_primary']};
            line-height: 1.2;
        }}
        .sw-kpi-delta {{
            font-size: 0.76rem;
            margin-top: 6px;
            color: {config.THEME['text_muted']};
        }}

        /* Badges */
        .sw-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.3px;
            margin-right: 6px;
        }}
        .sw-badge-violet {{ background: rgba(124,58,237,0.22); color: #C4B5FD; border: 1px solid rgba(124,58,237,0.45); }}
        .sw-badge-green  {{ background: rgba(16,185,129,0.18); color: #6EE7B7; border: 1px solid rgba(16,185,129,0.40); }}
        .sw-badge-amber  {{ background: rgba(245,158,11,0.18); color: #FCD34D; border: 1px solid rgba(245,158,11,0.40); }}
        .sw-badge-red    {{ background: rgba(244,63,94,0.18); color: #FDA4AF; border: 1px solid rgba(244,63,94,0.40); }}
        .sw-badge-cyan   {{ background: rgba(56,189,248,0.18); color: #7DD3FC; border: 1px solid rgba(56,189,248,0.40); }}

        /* Insight Cards */
        .sw-insight {{
            background: {config.THEME['bg_card']};
            border: 1px solid {config.THEME['border']};
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }}
        .sw-insight-positive {{ border-left: 4px solid {config.THEME['income']}; }}
        .sw-insight-info     {{ border-left: 4px solid {config.THEME['accent_cyan']}; }}
        .sw-insight-warning  {{ border-left: 4px solid {config.THEME['warning']}; }}
        .sw-insight-alert    {{ border-left: 4px solid {config.THEME['expense']}; }}
        .sw-insight-title {{
            font-weight: 700;
            font-size: 0.94rem;
            color: {config.THEME['text_primary']};
            margin-bottom: 4px;
        }}
        .sw-insight-body {{
            font-size: 0.85rem;
            color: {config.THEME['text_muted']};
            line-height: 1.45;
        }}

        /* Subtle divider spacing */
        hr {{ border-color: {config.THEME['border']}; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str, profile_name: str | None = None, badges: list[str] | None = None) -> None:
    """Render a consistent top-of-page hero header."""
    badge_html = ""
    if profile_name:
        badge_html += f'<span class="sw-badge sw-badge-violet">Profile: {profile_name}</span>'
    for b in badges or []:
        badge_html += f'<span class="sw-badge sw-badge-cyan">{b}</span>'
    badge_block = f'<div style="margin-bottom:8px;">{badge_html}</div>' if badge_html else ""
    st.markdown(
        f"""
        <div class="sw-hero">
            {badge_block}
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, delta: str = "", accent_color: str | None = None) -> None:
    """Render a styled KPI metric card."""
    color_style = f"color: {accent_color};" if accent_color else ""
    delta_html = f'<div class="sw-kpi-delta">{delta}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="sw-kpi-card">
            <div class="sw-kpi-label">{label}</div>
            <div class="sw-kpi-value" style="{color_style}">{value}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(title: str, message: str, severity: str = "info", category: str = "") -> None:
    """Render a rule-based financial insight card."""
    sev = severity if severity in ("positive", "info", "warning", "alert") else "info"
    badge_map = {
        "positive": "sw-badge-green",
        "info": "sw-badge-cyan",
        "warning": "sw-badge-amber",
        "alert": "sw-badge-red",
    }
    badge = f'<span class="sw-badge {badge_map[sev]}">{category}</span>' if category else ""
    st.markdown(
        f"""
        <div class="sw-insight sw-insight-{sev}">
            <div class="sw-insight-title">{badge}{title}</div>
            <div class="sw-insight-body">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> dict[str, Any]:
    """
    Render the global sidebar with:
      - Brand header
      - Independent Financial Profile selector (strictly isolates all pages!)
      - Data source filter (All / Synthetic Sample Only / User-Entered Only)
      - Profile record counts badge
      - Quick profile creator expander
    Returns a context dictionary with `profile_id`, `profile_name`,
    `financial_stage`, `source_filter`, and `counts`.
    """
    _ensure_db_ready()
    inject_theme()

    with st.sidebar:
        st.markdown(
            f"""
            <div class="sw-brand">
                <p class="sw-brand-title">💜 {config.APP_NAME}</p>
                <p class="sw-brand-sub">{config.APP_TAGLINE}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        profiles_df = database.get_profiles()
        profile_options = {
            row["profile_name"]: int(row["profile_id"])
            for _, row in profiles_df.iterrows()
        }
        profile_names = list(profile_options.keys())

        # Persist selected profile across page switches
        if "active_profile_name" not in st.session_state or st.session_state["active_profile_name"] not in profile_names:
            st.session_state["active_profile_name"] = profile_names[0]

        selected_name = st.selectbox(
            "Active Financial Profile",
            options=profile_names,
            index=profile_names.index(st.session_state["active_profile_name"]),
            help="Student and Working Professional records are completely isolated. Switching profiles updates every dashboard, budget, query, and report.",
            key="sidebar_profile_selector",
        )
        st.session_state["active_profile_name"] = selected_name
        active_profile_id = profile_options[selected_name]
        active_profile = database.get_profile_by_id(active_profile_id)
        assert active_profile is not None

        # Data source scope filter
        source_labels = {
            "All Records": "all",
            "Synthetic Sample Only": "sample",
            "User-Entered / Imported": "user",
        }
        if "active_source_label" not in st.session_state:
            st.session_state["active_source_label"] = "All Records"

        selected_source_label = st.radio(
            "Data Scope",
            options=list(source_labels.keys()),
            index=list(source_labels.keys()).index(st.session_state["active_source_label"]),
            help="Separate synthetic demo transactions from your own manually entered or imported records.",
            key="sidebar_source_selector",
        )
        st.session_state["active_source_label"] = selected_source_label
        source_filter = source_labels[selected_source_label]

        # Live record count badge for active profile
        counts = database.get_profile_record_counts(active_profile_id)
        st.markdown(
            f"""
            <div style="background:{config.THEME['bg_card']};border:1px solid {config.THEME['border']};
                        border-radius:10px;padding:10px 12px;margin:10px 0 12px 0;font-size:0.78rem;">
                <div style="color:{config.THEME['text_muted']};margin-bottom:4px;"><b>{selected_name}</b> Records</div>
                <span class="sw-badge sw-badge-amber">Synthetic: {counts['sample']}</span>
                <span class="sw-badge sw-badge-green">User: {counts['user']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Allow extending the platform with additional independent profiles
        with st.expander("➕ Create New Profile"):
            with st.form("sidebar_new_profile_form", clear_on_submit=True):
                new_name = st.text_input("Profile Name", placeholder="e.g., Freelancer")
                new_stage = st.selectbox("Financial Stage", list(config.VALID_FINANCIAL_STAGES))
                new_desc = st.text_input("Short Description", placeholder="Optional notes")
                if st.form_submit_button("Add Profile", width="stretch"):
                    try:
                        database.create_profile(new_name, new_stage, new_desc)
                        st.session_state["active_profile_name"] = new_name.strip()
                        st.success(f"Created profile '{new_name.strip()}'.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

        st.caption("⚠️ Sample data is **100% synthetic** for learning & portfolio demonstration. Never enter real bank credentials.")

    return {
        "profile_id": active_profile_id,
        "profile_name": active_profile["profile_name"],
        "financial_stage": active_profile["financial_stage"],
        "description": active_profile["description"],
        "source_filter": source_filter,
        "source_label": selected_source_label,
        "counts": counts,
    }


def format_currency(amount: float) -> str:
    """Format a number with INR symbol and thousands separators."""
    sign = "-" if amount < 0 else ""
    return f"{sign}{config.CURRENCY_SYMBOL}{abs(amount):,.2f}"
