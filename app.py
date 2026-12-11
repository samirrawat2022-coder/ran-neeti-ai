"""RAN-NEETI — Sports × Anime & Fictional Matchup Intelligence Dashboard."""

from __future__ import annotations

import base64
import html
import os
import re
import time
from typing import Any

import streamlit as st

from ran_neeti_core import (
    BATTLE_RULES,
    DEFAULT_GEMINI_MODEL,
    DRAW_CAPABLE_SPORTS,
    FICTION_PRESETS,
    FICTION_TYPES,
    SPORTS,
    SPORTS_PRESETS,
    SUPPORTED_GEMINI_MODELS,
    build_demo_report,
    build_prompt,
    fetch_image_bytes,
    format_report_html,
    format_report_markdown,
    grounded_analysis,
    parse_metrics_from_report,
    resolve_entity_candidates,
    resolve_gemini_config,
    resolve_move_visuals,
    test_gemini_connection,
)

st.set_page_config(
    page_title="RAN-NEETI | Sports × Anime Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def _load_b64_image(rel_path: str) -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, rel_path)
    if not os.path.exists(full_path):
        return ""
    with open(full_path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


@st.cache_data(ttl=1800, show_spinner=False)
def cached_candidates(name: str, mode: str, sport_hint: str = "") -> list[dict[str, str]]:
    return resolve_entity_candidates(name=name, mode=mode, sport_hint=sport_hint, limit=5)


@st.cache_data(ttl=600, show_spinner=False)
def cached_grounded_analysis(
    prompt: str,
    api_key: str,
    model: str,
    use_grounding: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    return grounded_analysis(prompt=prompt, api_key=api_key, model=model, use_grounding=use_grounding)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_image_bytes(url: str) -> bytes | None:
    return fetch_image_bytes(url)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_move_visuals(
    mode: str,
    domain: str,
    a_name: str,
    b_name: str,
    metrics_json: str,
    a_resolved: dict[str, str] | None,
    b_resolved: dict[str, str] | None,
) -> dict[str, list[dict[str, str]]]:
    import json as _json

    metrics_obj = _json.loads(metrics_json) if metrics_json else {}
    return resolve_move_visuals(
        mode=mode,
        domain=domain,
        a_name=a_name,
        b_name=b_name,
        metrics=metrics_obj,
        a_resolved=a_resolved,
        b_resolved=b_resolved,
    )


def inject_styles() -> None:
    bg1 = _load_b64_image(os.path.join("static", "neon_sports_anime_background.png"))
    bg2 = _load_b64_image(os.path.join("static", "dashboard_visual_reference.png"))

    slide1_css = (
        f"url('data:image/png;base64,{bg1}')"
        if bg1
        else "radial-gradient(circle at 20% 20%, rgba(53,217,255,.22), transparent 55%)"
    )
    slide2_css = (
        f"url('data:image/png;base64,{bg2}')"
        if bg2
        else "radial-gradient(circle at 80% 30%, rgba(167,139,250,.22), transparent 55%)"
    )

    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap');
:root {{
    --cyan: #35d9ff;
    --violet: #a78bfa;
    --rose: #fb7185;
    --panel: rgba(7, 18, 35, 0.88);
    --line: rgba(74, 170, 224, 0.28);
}}
.stApp {{
    background: #040914;
    color: #edf7ff;
    font-family: Inter, sans-serif;
}}
[data-testid="stAppViewContainer"] {{
    background:
        radial-gradient(ellipse at 12% 0%, rgba(0, 155, 255, 0.16), transparent 34%),
        radial-gradient(ellipse at 90% 10%, rgba(130, 57, 255, 0.14), transparent 30%),
        linear-gradient(180deg, #050b17, #071020 58%, #030812);
}}
[data-testid="stHeader"] {{
    background: rgba(3, 8, 18, 0.78);
}}
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #06101e, #08182a);
    border-right: 1px solid var(--line);
}}
.block-container {{
    padding-top: 1.1rem;
    padding-bottom: 3rem;
    max-width: 1480px;
}}
.hero {{
    position: relative;
    overflow: hidden;
    border: 1px solid rgba(53, 217, 255, 0.45);
    border-radius: 22px;
    min-height: 265px;
    padding: 30px 34px;
    margin-bottom: 22px;
    background: #06101f;
    box-shadow: 0 0 42px rgba(0, 180, 255, 0.09), inset 0 0 60px rgba(16, 112, 205, 0.12);
}}
.hero-slide {{
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center;
    opacity: 0;
    pointer-events: none;
}}
.hero-slide-a {{
    background-image: linear-gradient(90deg, rgba(3, 10, 22, 0.94), rgba(3, 10, 22, 0.70) 52%, rgba(6, 12, 30, 0.56)), {slide1_css};
    animation: heroFadeA 14s ease-in-out infinite;
}}
.hero-slide-b {{
    background-image: linear-gradient(90deg, rgba(3, 10, 22, 0.94), rgba(3, 10, 22, 0.72) 52%, rgba(6, 12, 30, 0.58)), {slide2_css};
    animation: heroFadeB 14s ease-in-out infinite;
}}
@keyframes heroFadeA {{
    0%, 44% {{ opacity: 1; transform: scale(1.0); }}
    50%, 94% {{ opacity: 0; transform: scale(1.03); }}
    100% {{ opacity: 1; transform: scale(1.0); }}
}}
@keyframes heroFadeB {{
    0%, 44% {{ opacity: 0; transform: scale(1.03); }}
    50%, 94% {{ opacity: 1; transform: scale(1.0); }}
    100% {{ opacity: 0; transform: scale(1.03); }}
}}
.hero-content {{
    position: relative;
    z-index: 2;
}}
.brand {{
    font: 800 clamp(36px, 5vw, 62px) 'Barlow Condensed', sans-serif;
    letter-spacing: 1px;
    line-height: 1;
    color: #f4fbff;
    text-shadow: 0 0 25px rgba(53, 217, 255, 0.55);
}}
.kicker {{
    color: #5be6ff;
    text-transform: uppercase;
    letter-spacing: 3px;
    font-weight: 800;
    font-size: 11px;
}}
.hero-sub {{
    color: #c8dbef;
    max-width: 740px;
    font-size: 14px;
    line-height: 1.7;
    margin-top: 10px;
}}
.pill {{
    display: inline-block;
    border: 1px solid rgba(53, 217, 255, 0.35);
    border-radius: 999px;
    padding: 6px 12px;
    margin: 10px 6px 0 0;
    background: rgba(8, 35, 58, 0.76);
    color: #bcefff;
    font-size: 11px;
}}
.section-title {{
    font: 700 24px 'Barlow Condensed', sans-serif;
    letter-spacing: 0.6px;
    color: #f0f8ff;
    margin: 10px 0 4px;
}}
.muted {{
    color: #8fa8c5;
    font-size: 12.5px;
}}
.panel {{
    background: linear-gradient(145deg, rgba(12, 29, 51, 0.93), rgba(5, 15, 29, 0.92));
    border: 1px solid var(--line);
    border-radius: 17px;
    padding: 18px 19px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.16);
    height: 100%;
}}
.panel:hover {{
    border-color: rgba(53, 217, 255, 0.52);
}}
.tile {{
    border: 1px solid rgba(72, 160, 218, 0.27);
    border-radius: 14px;
    padding: 15px;
    background: linear-gradient(135deg, rgba(13, 40, 67, 0.85), rgba(7, 20, 38, 0.9));
    min-height: 108px;
}}
.tile-icon {{ font-size: 25px; }}
.tile-title {{ font-weight: 700; color: #effaff; margin-top: 7px; }}
.tile-sub {{ font-size: 11.5px; color: #8eaac6; margin-top: 4px; }}
.vs-stage {{
    border: 1px solid rgba(91, 230, 255, 0.32);
    border-radius: 18px;
    padding: 16px 18px;
    margin: 14px 0;
    background: linear-gradient(135deg, rgba(8, 28, 52, 0.86), rgba(14, 17, 42, 0.86));
}}
.fighter-card-a {{
    border: 1px solid rgba(53, 217, 255, 0.48);
    border-radius: 15px;
    padding: 12px;
    background: linear-gradient(145deg, rgba(7, 34, 58, 0.92), rgba(5, 16, 30, 0.92));
}}
.fighter-card-b {{
    border: 1px solid rgba(167, 139, 250, 0.48);
    border-radius: 15px;
    padding: 12px;
    background: linear-gradient(145deg, rgba(35, 18, 60, 0.92), rgba(12, 12, 30, 0.92));
}}
.vs-badge {{
    font: 800 34px 'Barlow Condensed', sans-serif;
    color: #64eaff;
    text-align: center;
    padding: 58px 0 12px;
    text-shadow: 0 0 22px rgba(53, 217, 255, 0.55);
}}
.prob-wrap {{
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 14px 16px;
    background: rgba(8, 22, 42, 0.9);
    margin: 12px 0 16px;
}}
.prob-bar {{
    display: flex;
    height: 18px;
    border-radius: 999px;
    overflow: hidden;
    background: #0d1b2e;
    border: 1px solid rgba(255, 255, 255, 0.12);
    margin: 8px 0;
}}
.metric-card {{
    border: 1px solid var(--line);
    border-radius: 12px;
    background: rgba(7, 24, 42, 0.82);
    padding: 12px;
    text-align: center;
}}
.metric-label {{
    font-size: 10px;
    color: #8eaac6;
    text-transform: uppercase;
    letter-spacing: 1px;
}}
.metric-value {{
    font: 700 22px 'Barlow Condensed', sans-serif;
    color: #58e3ff;
    margin-top: 4px;
}}
div[data-testid="stButton"] > button {{
    border-radius: 10px;
    border: 1px solid rgba(53, 217, 255, 0.5);
    background: linear-gradient(110deg, #087db7, #0b4c85);
    color: white;
    font-weight: 700;
    min-height: 42px;
    transition: 0.2s;
}}
div[data-testid="stButton"] > button:hover {{
    border-color: #8cf1ff;
    box-shadow: 0 0 18px rgba(53, 217, 255, 0.22);
    transform: translateY(-1px);
}}
.stTextInput input, .stSelectbox div[data-baseweb="select"], .stTextArea textarea {{
    background: #08172a !important;
    border-color: #234a70 !important;
    border-radius: 10px !important;
    color: #edf7ff !important;
}}
hr {{ border-color: rgba(77, 150, 205, 0.18); }}
footer {{ visibility: hidden; }}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)


def render_candidate_card(
    name: str,
    mode: str,
    side_label: str,
    key_prefix: str,
    sport_hint: str = "",
) -> dict[str, str]:
    clean = (name or "").strip()
    card_cls = "fighter-card-a" if "A" in side_label else "fighter-card-b"
    if not clean:
        st.markdown(
            f"<div class='{card_cls}'><div class='kicker'>{html.escape(side_label)}</div>"
            "<div style='height:175px;display:flex;align-items:center;justify-content:center;color:#7fa0c4;font-size:13px'>"
            "Enter a name above to load live portrait & bio"
            "</div></div>",
            unsafe_allow_html=True,
        )
        return {"name": "", "title": "", "source": "", "url": "", "image_url": "", "description": ""}

    candidates = cached_candidates(clean, mode, sport_hint=sport_hint)
    selected: dict[str, str]
    if candidates:
        options = [f"{c['title']} ({c['source']})" for c in candidates]
        chosen_idx = 0
        if len(options) > 1:
            chosen_label = st.selectbox(
                f"{side_label} match",
                options,
                index=0,
                key=f"{key_prefix}_pick_{clean.lower()}",
                label_visibility="collapsed",
            )
            chosen_idx = options.index(chosen_label)
        selected = candidates[chosen_idx]
    else:
        selected = {
            "source": "Manual",
            "title": clean,
            "subtitle": "No external card match",
            "image_url": "",
            "url": "",
            "description": "",
        }

    st.markdown(f"<div class='{card_cls}'>", unsafe_allow_html=True)
    st.markdown(f"<div class='kicker'>{html.escape(side_label)}</div>", unsafe_allow_html=True)
    if selected.get("image_url"):
        st.image(selected["image_url"], width="stretch")
    else:
        icon = "🌌" if mode == "fiction" else "🏆"
        st.markdown(
            f"<div style='height:170px;border-radius:12px;border:1px dashed #2b577d;"
            f"background:linear-gradient(135deg,#102945,#090f1e);display:flex;align-items:center;"
            f"justify-content:center;font-size:48px'>{icon}</div>",
            unsafe_allow_html=True,
        )
    st.markdown(f"**{selected.get('title') or clean}**")
    src_note = selected.get("subtitle") or selected.get("source") or "Unverified"
    if selected.get("url"):
        st.caption(f"{src_note} · [Reference link]({selected['url']})")
    else:
        st.caption(f"{src_note} · Name will still be analysed")
    desc = selected.get("description") or ""
    if desc:
        st.caption(desc[:190] + ("…" if len(desc) > 190 else ""))
    st.markdown("</div>", unsafe_allow_html=True)
    return selected


def render_versus_stage(
    a_name: str,
    b_name: str,
    mode: str,
    key_prefix: str,
    sport_hint: str = "",
) -> tuple[dict[str, str], dict[str, str]]:
    st.markdown("<div class='vs-stage'>", unsafe_allow_html=True)
    col_a, col_vs, col_b = st.columns([5, 1.3, 5], gap="medium")
    with col_a:
        aa = render_candidate_card(a_name, mode, "SIDE A", f"{key_prefix}_a", sport_hint=sport_hint)
    with col_vs:
        st.markdown("<div class='vs-badge'>VS</div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='text-align:center;color:#8fa8c5;font-size:12px'>Live Arena Preview</div>",
            unsafe_allow_html=True,
        )
    with col_b:
        bb = render_candidate_card(b_name, mode, "SIDE B", f"{key_prefix}_b", sport_hint=sport_hint)
    st.markdown("</div>", unsafe_allow_html=True)
    return aa, bb


def _render_move_card(card: dict[str, str], corner_cls: str, side_tag: str) -> None:
    st.markdown(f"<div class='{corner_cls}'>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='kicker'>{html.escape(side_tag)} · {html.escape(card.get('actor', ''))}</div>",
        unsafe_allow_html=True,
    )
    img_url = card.get("image_url") or ""
    img_data = cached_image_bytes(img_url) if img_url else None
    if img_data:
        st.image(img_data, width="stretch")
    elif img_url:
        st.image(img_url, width="stretch")
    else:
        st.markdown(
            "<div style='height:140px;border-radius:10px;border:1px dashed #2b577d;"
            "background:linear-gradient(135deg,#102945,#090f1e);display:flex;align-items:center;"
            "justify-content:center;font-size:36px'>⚡</div>",
            unsafe_allow_html=True,
        )
    st.markdown(f"**{card.get('move_name', 'Key Move')}**")
    if card.get("caption"):
        st.caption(card["caption"])
    if card.get("source_url"):
        st.caption(f"Visual source: [{card.get('source_label') or 'Link'}]({card['source_url']})")
    st.markdown("</div>", unsafe_allow_html=True)


def render_analysis_output(
    result: dict[str, Any],
    a_name: str,
    b_name: str,
    supports_draw: bool,
    download_key: str,
    arena_label: str,
    domain_label: str,
    mode: str = "sports",
    a_resolved: dict[str, str] | None = None,
    b_resolved: dict[str, str] | None = None,
) -> None:
    if result.get("grounding_note"):
        st.info(result["grounding_note"])

    metrics = result.get("metrics")
    clean_text = result.get("text", "")
    if not metrics:
        metrics, clean_text = parse_metrics_from_report(clean_text, a_name, b_name, supports_draw=supports_draw)

    if metrics:
        a_p = metrics["side_a_prob"]
        d_p = metrics["draw_prob"]
        b_p = metrics["side_b_prob"]

        draw_segment = (
            f"<div style='width:{d_p}%;background:#64748b' title='Draw {d_p}%'></div>" if d_p > 0 else ""
        )
        draw_label = f"<span>Draw: {d_p:.1f}%</span>" if d_p > 0 else ""
        prob_html = (
            f"<div class='prob-wrap'>"
            f"<div style='display:flex;justify-content:space-between;font-size:13px;font-weight:700'>"
            f"<span style='color:#5be6ff'>{html.escape(a_name)}: {a_p:.1f}%</span>"
            f"{draw_label}"
            f"<span style='color:#c4b5fd'>{html.escape(b_name)}: {b_p:.1f}%</span>"
            f"</div>"
            f"<div class='prob-bar'>"
            f"<div style='width:{a_p}%;background:linear-gradient(90deg,#0ea5e9,#35d9ff)'></div>"
            f"{draw_segment}"
            f"<div style='width:{b_p}%;background:linear-gradient(90deg,#8b5cf6,#a78bfa)'></div>"
            f"</div>"
            f"<div class='muted'>Basis: {html.escape(metrics.get('basis_label', 'Qualitative AI Estimate'))}</div>"
            f"</div>"
        )
        st.markdown(prob_html, unsafe_allow_html=True)

        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown(
                f"<div class='metric-card'><div class='metric-label'>Favored Side</div>"
                f"<div class='metric-value'>{html.escape(metrics.get('favored_side', a_name))}</div></div>",
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f"<div class='metric-card'><div class='metric-label'>Confidence</div>"
                f"<div class='metric-value'>{html.escape(metrics.get('confidence', 'Medium'))}</div></div>",
                unsafe_allow_html=True,
            )
        with m3:
            src_count = len(result.get("sources") or [])
            st.markdown(
                f"<div class='metric-card'><div class='metric-label'>Grounded Sources</div>"
                f"<div class='metric-value'>{src_count}</div></div>",
                unsafe_allow_html=True,
            )

        edges = metrics.get("key_edges") or []
        if edges:
            st.markdown(" ".join(f"<span class='pill'>⚡ {html.escape(e)}</span>" for e in edges), unsafe_allow_html=True)

    # Visual Matchup & Decisive Moves Gallery (free public APIs: AniList/Fandom/Wikipedia/Commons)
    import json as _json

    with st.spinner("Loading move & matchup visuals..."):
        visuals = cached_move_visuals(
            mode=mode,
            domain=domain_label,
            a_name=a_name,
            b_name=b_name,
            metrics_json=_json.dumps(metrics or {}, sort_keys=True),
            a_resolved=a_resolved,
            b_resolved=b_resolved,
        )
    cards_a = visuals.get("side_a") or []
    cards_b = visuals.get("side_b") or []
    if cards_a or cards_b:
        st.markdown(
            "<div class='section-title'>🎬 Visual Matchup &amp; Signature Moves in Action</div>"
            "<div class='muted'>Retrieved automatically from public character, wiki, and sports photography sources (no paid Gemini image quota required).</div>",
            unsafe_allow_html=True,
        )
        col_va, col_vb = st.columns(2, gap="large")
        with col_va:
            for mv in cards_a:
                _render_move_card(mv, "fighter-card-a", "SIDE A MOVE")
        with col_vb:
            for mv in cards_b:
                _render_move_card(mv, "fighter-card-b", "SIDE B MOVE")

    st.markdown("<div class='section-title'>Full Intelligence Report</div>", unsafe_allow_html=True)
    st.markdown(clean_text)

    sources = result.get("sources") or []
    if sources:
        st.markdown("#### Research Sources")
        for src in sources[:12]:
            st.markdown(f"- [{src['title']}]({src['url']})")

    queries = result.get("search_queries") or []
    if queries:
        st.caption("Search queries used: " + " · ".join(f"`{q}`" for q in queries[:5]))

    rep_payload = {
        "type": arena_label,
        "title": f"{a_name} vs {b_name}",
        "sport": domain_label,
        "text": clean_text,
        "sources": sources,
        "model": result.get("model", DEFAULT_GEMINI_MODEL),
        "time": time.strftime("%Y-%m-%d %H:%M"),
    }
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", rep_payload["title"]).strip("_") or "ran_neeti_report"
    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "Download Markdown (.md)",
            data=format_report_markdown(rep_payload),
            file_name=f"{slug}.md",
            mime="text/markdown",
            width="stretch",
            key=f"{download_key}_md",
        )
    with d2:
        st.download_button(
            "Download Printable Report (.html)",
            data=format_report_html(rep_payload),
            file_name=f"{slug}.html",
            mime="text/html",
            width="stretch",
            key=f"{download_key}_html",
        )


# Session state defaults
if "reports" not in st.session_state:
    st.session_state.reports = []
if "selected_sport" not in st.session_state:
    st.session_state.selected_sport = "Football / Soccer"
if "session_api_key" not in st.session_state:
    st.session_state.session_api_key = ""
if "session_model" not in st.session_state:
    st.session_state.session_model = resolve_gemini_config(secrets_obj=st.secrets)["model"]
if "use_grounding" not in st.session_state:
    st.session_state.use_grounding = False
if "conn_test_result" not in st.session_state:
    st.session_state.conn_test_result = None

inject_styles()

# Sidebar navigation & diagnostics
with st.sidebar:
    st.markdown(
        "<div style='padding:8px 2px 16px'><div class='brand' style='font-size:34px'>RAN-NEETI</div>"
        "<div class='kicker' style='letter-spacing:2px'>SPORTS × ANIME × STRATEGY</div></div>",
        unsafe_allow_html=True,
    )
    if st.session_state.get("nav_jump"):
        st.session_state["nav_page"] = st.session_state.pop("nav_jump")

    page = st.radio(
        "NAVIGATION",
        [
            "Home Dashboard",
            "Real Sports Lab",
            "Anime & Fictional Battles",
            "Recent Reports",
            "About RAN-NEETI",
        ],
        index=0,
        key="nav_page",
    )

    st.markdown("---")
    cfg = resolve_gemini_config(
        secrets_obj=st.secrets,
        session_key=st.session_state.session_api_key,
        session_model=st.session_state.session_model,
    )
    with st.expander("🔑 API Connection & Model", expanded=not bool(cfg["api_key"])):
        if cfg["api_key"]:
            st.success(f"Key ready ({cfg['key_source']})")
        else:
            st.warning("GEMINI_API_KEY not configured")
        if cfg["warning"]:
            st.caption(cfg["warning"])

        st.text_input(
            "Session API Key (optional override)",
            type="password",
            key="session_api_key",
            placeholder="AIza... (kept in browser session only)",
            help="Use for quick testing without editing Streamlit Secrets.",
        )
        model_options = list(SUPPORTED_GEMINI_MODELS)
        if st.session_state.session_model and st.session_state.session_model not in model_options:
            model_options.insert(0, st.session_state.session_model)
        st.selectbox(
            "Gemini Model",
            model_options,
            key="session_model",
            help="Use gemini-3.5-flash-lite (recommended fast default) or gemini-3.8-flash.",
        )
        st.checkbox(
            "Enable Google Search grounding (requires Search quota)",
            key="use_grounding",
            help="Free-tier keys often have 0 Search grounding quota; leave unchecked for fast standard generation.",
        )

        if st.button("🔌 TEST API CONNECTION", width="stretch", key="sidebar_test_api"):
            live_cfg = resolve_gemini_config(
                secrets_obj=st.secrets,
                session_key=st.session_state.session_api_key,
                session_model=st.session_state.session_model,
            )
            with st.spinner("Testing Gemini API..."):
                st.session_state.conn_test_result = test_gemini_connection(
                    live_cfg["api_key"],
                    model=live_cfg["model"],
                    use_grounding=st.session_state.use_grounding,
                )

        if st.session_state.conn_test_result:
            res = st.session_state.conn_test_result
            if res["ok"]:
                st.success(res["message"])
            else:
                st.error(res["message"])
            st.caption(res["detail"])

    st.markdown("---")
    st.markdown("**QUICK SPORTS JUMP**")
    quick_list = [
        "Football / Soccer",
        "Cricket",
        "Basketball",
        "Tennis",
        "Badminton",
        "MMA / UFC",
        "Motorsport / F1",
        "Esports",
    ]
    for sp in quick_list:
        if st.button(f"{SPORTS[sp]}  {sp}", width="stretch", key=f"qs_{sp}"):
            st.session_state.selected_sport = sp
            st.session_state.nav_jump = "Real Sports Lab"
            st.rerun()

    st.markdown("---")
    st.caption("Different worlds. Same question: who has the edge?")
    st.caption("Evidence-aware · Source-linked · Uncertainty shown")

# Refresh active config after sidebar interactions
cfg = resolve_gemini_config(
    secrets_obj=st.secrets,
    session_key=st.session_state.session_api_key,
    session_model=st.session_state.session_model,
)

# -------------------------------------------------------------------
# PAGE 1: HOME DASHBOARD
# -------------------------------------------------------------------
if page == "Home Dashboard":
    st.markdown(
        """
        <div class="hero">
            <div class="hero-slide hero-slide-a"></div>
            <div class="hero-slide hero-slide-b"></div>
            <div class="hero-content">
                <div class="kicker">THE NEXT-GEN MATCHUP INTELLIGENCE HUB</div>
                <div class="brand">RAN-NEETI</div>
                <div class="hero-sub">
                    Real-world sports analysis. Anime matchups. Fictional battles.
                    Compare two sides in a live versus arena, inspect resolved profiles,
                    and uncover the major moves, counters, turning points, and win conditions
                    that decide the outcome.
                </div>
                <span class="pill">⚡ Search-Grounded AI Research</span>
                <span class="pill">⚔️ Live Tekken-Style VS Arena</span>
                <span class="pill">📊 Probabilities + Major Moves</span>
                <span class="pill">🔎 Verifiable Candidate Matching</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div class="panel"><div class="kicker">01 / SPORTS</div>'
            f'<div class="section-title">REAL SPORTS LAB</div>'
            f'<div class="muted">Select from {len(SPORTS)} sport categories, confirm Side A & Side B entities, and run tactical analysis.</div>'
            f'<br><div style="font-size:30px">⚽ 🏏 🏀 🎾</div>'
            f'<div class="muted">Tactical moves · counters · turning points · win conditions</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="panel"><div class="kicker">02 / ANIME & FICTION</div>'
            '<div class="section-title">FICTIONAL BATTLE ARENA</div>'
            '<div class="muted">Compare anime fighters, anime sports teams, game characters, or comic icons with live portrait lookup.</div>'
            '<br><div style="font-size:30px">🥷 ⚔️ 🌌 💥</div>'
            '<div class="muted">Canon versions · feats · counters · what-if simulations</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            '<div class="panel"><div class="kicker">03 / STRATEGY ENGINE</div>'
            '<div class="section-title">MOVES THAT MATTER</div>'
            '<div class="muted">Not just who wins: inspect triggers, expected impact, opponent counters, risks, and uncertainty.</div>'
            '<br><div style="font-size:30px">📈 🎯 🧠</div>'
            '<div class="muted">Markdown & HTML export · session report history</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="section-title">Choose Your Arena</div>'
        '<div class="muted">Start from a dedicated workspace. Every matchup uses separate Side A and Side B inputs.</div>',
        unsafe_allow_html=True,
    )
    a_col, b_col = st.columns(2)
    with a_col:
        st.markdown(
            '<div class="tile"><div class="tile-icon">🏆</div>'
            '<div class="tile-title">Real Sports Dashboard</div>'
            '<div class="tile-sub">78 sport categories, Wikipedia entity confirmation, tactical win routes & probability split.</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open Real Sports Lab →", width="stretch", key="home_sports"):
            st.session_state["nav_jump"] = "Real Sports Lab"
            st.rerun()
    with b_col:
        st.markdown(
            '<div class="tile"><div class="tile-icon">⚔️</div>'
            '<div class="tile-title">Anime & Fictional Battle Dashboard</div>'
            '<div class="tile-sub">AniList, Jikan & Wikipedia portrait lookup, version rules, signature moves & what-if scenarios.</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open Anime & Fiction →", width="stretch", key="home_fiction"):
            st.session_state["nav_jump"] = "Anime & Fictional Battles"
            st.rerun()

    st.markdown('<div class="section-title">How RAN-NEETI Works</div>', unsafe_allow_html=True)
    steps = st.columns(4)
    step_items = [
        ("01", "Choose an Arena", "Pick Real Sports Lab or Anime & Fictional Battles."),
        ("02", "Verify Both Sides", "Enter Side A and Side B; preview portraits and pick exact candidates."),
        ("03", "Run AI Research", "Gemini researches sources via Google Search grounding (or preview offline demo)."),
        ("04", "Inspect & Export", "Review probability splits, major moves, counters, sources, and download reports."),
    ]
    for col, (num, title, desc) in zip(steps, step_items):
        with col:
            st.markdown(
                f'<div class="tile"><div class="kicker">STEP {num}</div>'
                f'<div class="tile-title">{title}</div><div class="tile-sub">{desc}</div></div>',
                unsafe_allow_html=True,
            )


# -------------------------------------------------------------------
# PAGE 2: REAL SPORTS LAB
# -------------------------------------------------------------------
elif page == "Real Sports Lab":
    st.markdown(
        '<div class="kicker">01 / REAL-WORLD COMPETITION</div>'
        '<div class="brand" style="font-size:42px">SPORTS MATCHUP LAB</div>'
        '<div class="hero-sub">Select a sport, verify both competitors in the live versus arena, and generate a source-aware tactical scouting report.</div>',
        unsafe_allow_html=True,
    )

    st.caption("Quick Presets:")
    p_cols = st.columns(len(SPORTS_PRESETS))
    for col, preset in zip(p_cols, SPORTS_PRESETS):
        with col:
            if st.button(preset["label"], width="stretch", key=f"sp_preset_{preset['label']}"):
                st.session_state.selected_sport = preset["sport"]
                st.session_state["sports_fmt"] = preset["fmt"]
                st.session_state["sports_venue"] = preset["venue"]
                st.session_state["sports_a"] = preset["a"]
                st.session_state["sports_b"] = preset["b"]
                st.session_state["sports_context"] = preset["context"]
                st.session_state["sports_extras"] = preset["extras"]
                st.rerun()

    sport_keys = list(SPORTS.keys())
    default_idx = sport_keys.index(st.session_state.selected_sport) if st.session_state.selected_sport in sport_keys else 0
    s1, s2, s3 = st.columns([1.2, 1, 1])
    with s1:
        sport = st.selectbox("SELECT SPORT", sport_keys, index=default_idx)
        st.session_state.selected_sport = sport
    with s2:
        fmt = st.selectbox(
            "MATCH FORMAT",
            [
                "Auto-detect",
                "Upcoming match",
                "Recent match",
                "League / tournament",
                "Best-of series",
                "T20",
                "ODI",
                "Test",
                "Friendly / exhibition",
                "Custom rules",
            ],
            key="sports_fmt",
        )
    with s3:
        venue = st.selectbox(
            "VENUE / CONTEXT",
            ["Auto research", "Home advantage matters", "Neutral venue", "Indoor", "Outdoor", "Custom"],
            key="sports_venue",
        )

    l_col, r_col = st.columns(2, gap="large")
    with l_col:
        a_name = st.text_input(
            "Side A (Blue Corner)",
            placeholder="e.g. Arsenal, India national cricket team, Carlos Alcaraz",
            key="sports_a",
        )
    with r_col:
        b_name = st.text_input(
            "Side B (Violet Corner)",
            placeholder="e.g. Liverpool, Australia national cricket team, Jannik Sinner",
            key="sports_b",
        )

    # Live Tekken-style VS stage with candidate confirmation
    a_resolved, b_resolved = render_versus_stage(a_name, b_name, "sports", "sp", sport_hint=sport)

    context = st.text_input(
        "Optional match / league / date (leave blank for AI to identify)",
        placeholder="e.g. Premier League, Champions League final, next match",
        key="sports_context",
    )
    extras = st.text_area(
        "Advanced controls (optional)",
        placeholder="e.g. focus on pressing vs counter-attack, neutral venue, recent form only",
        height=72,
        key="sports_extras",
    )

    b1, b2 = st.columns([3, 1.4])
    with b1:
        go = st.button("⚡  RESEARCH & COMPARE BOTH SIDES", width="stretch", key="sports_go")
    with b2:
        demo_go = st.button("👁️ Preview Demo Report", width="stretch", key="sports_demo")

    if go or demo_go:
        if not a_name.strip() or not b_name.strip():
            st.warning("Enter a name for both Side A and Side B to run the comparison.")
        elif a_name.strip().casefold() == b_name.strip().casefold():
            st.warning("Choose two different opponents for a head-to-head comparison.")
        else:
            supports_draw = sport in DRAW_CAPABLE_SPORTS
            if demo_go:
                result = build_demo_report("sports", sport, a_name.strip(), b_name.strip())
                st.session_state["last_sports_result"] = {
                    "result": result,
                    "a": a_name.strip(),
                    "b": b_name.strip(),
                    "sport": sport,
                    "supports_draw": supports_draw,
                    "a_resolved": a_resolved,
                    "b_resolved": b_resolved,
                }
            else:
                with st.spinner("Researching live sources with Gemini..."):
                    prompt = build_prompt(
                        mode="sports",
                        domain=sport,
                        a=a_name.strip(),
                        b=b_name.strip(),
                        context=context,
                        format_choice=fmt,
                        extras=f"Venue: {venue}. {extras}",
                        a_resolved=a_resolved,
                        b_resolved=b_resolved,
                    )
                    result, err = cached_grounded_analysis(
                        prompt,
                        cfg["api_key"],
                        cfg["model"],
                        st.session_state.use_grounding,
                    )
                if result:
                    metrics, clean_text = parse_metrics_from_report(
                        result["text"], a_name.strip(), b_name.strip(), supports_draw=supports_draw
                    )
                    result_store = dict(result)
                    result_store["metrics"] = metrics
                    result_store["text"] = clean_text
                    st.session_state["last_sports_result"] = {
                        "result": result_store,
                        "a": a_name.strip(),
                        "b": b_name.strip(),
                        "sport": sport,
                        "supports_draw": supports_draw,
                        "a_resolved": a_resolved,
                        "b_resolved": b_resolved,
                    }
                    st.session_state.reports.insert(
                        0,
                        {
                            "type": "Sports",
                            "title": f"{a_name.strip()} vs {b_name.strip()}",
                            "sport": sport,
                            "text": clean_text,
                            "sources": result.get("sources", []),
                            "model": result.get("model", cfg["model"]),
                            "time": time.strftime("%Y-%m-%d %H:%M"),
                        },
                    )
                else:
                    st.error(err)

    if st.session_state.get("last_sports_result"):
        saved = st.session_state["last_sports_result"]
        render_analysis_output(
            saved["result"],
            saved["a"],
            saved["b"],
            supports_draw=saved["supports_draw"],
            download_key="dl_sports_live",
            arena_label="Sports",
            domain_label=saved["sport"],
            mode="sports",
            a_resolved=saved.get("a_resolved"),
            b_resolved=saved.get("b_resolved"),
        )
        st.caption(
            "Image lookup and AI analysis are separate: a Wikipedia thumbnail identifies the entity, not current roster or form. "
            "AI probabilities are qualitative estimates unless backed by a separately trained and evaluated statistical model."
        )


# -------------------------------------------------------------------
# PAGE 3: ANIME & FICTIONAL BATTLES
# -------------------------------------------------------------------
elif page == "Anime & Fictional Battles":
    st.markdown(
        '<div class="kicker">02 / FICTIONAL UNIVERSES</div>'
        '<div class="brand" style="font-size:42px">ANIME & FICTION ARENA</div>'
        '<div class="hero-sub">Anime fights, anime sports, video game fighters, and fictional matchups. Portraits resolve automatically via AniList, Jikan &amp; Wikipedia.</div>',
        unsafe_allow_html=True,
    )

    st.caption("Quick Presets:")
    fp_cols = st.columns(len(FICTION_PRESETS))
    for col, preset in zip(fp_cols, FICTION_PRESETS):
        with col:
            if st.button(preset["label"], width="stretch", key=f"fic_preset_{preset['label']}"):
                st.session_state["fiction_typ"] = preset["typ"]
                st.session_state["fiction_universe"] = preset["universe"]
                st.session_state["fiction_a"] = preset["a"]
                st.session_state["fiction_b"] = preset["b"]
                st.session_state["fiction_versions"] = preset["versions"]
                st.session_state["fiction_rules"] = preset["rules"]
                st.session_state["fiction_extra"] = preset["extra"]
                st.rerun()

    f1, f2 = st.columns(2)
    with f1:
        typ = st.selectbox("CHOOSE MATCHUP TYPE", FICTION_TYPES, key="fiction_typ")
    with f2:
        universe = st.text_input(
            "Universe / series (optional)",
            placeholder="e.g. Naruto, Jujutsu Kaisen, Haikyuu!!, Tekken",
            key="fiction_universe",
        )

    l_col, r_col = st.columns(2, gap="large")
    with l_col:
        a_name = st.text_input(
            "Character / Team A (Challenger)",
            placeholder="e.g. Naruto Uzumaki, Satoru Gojo, Karasuno High",
            key="fiction_a",
        )
    with r_col:
        b_name = st.text_input(
            "Character / Team B (Rival)",
            placeholder="e.g. Sasuke Uchiha, Ryomen Sukuna, Nekoma High",
            key="fiction_b",
        )

    a_resolved, b_resolved = render_versus_stage(a_name, b_name, "fiction", "fic")

    v1, v2 = st.columns(2)
    with v1:
        versions = st.text_input(
            "Versions / story arc (optional)",
            placeholder="e.g. Six Paths Naruto vs Rinnegan Sasuke",
            key="fiction_versions",
        )
    with v2:
        rules = st.selectbox("BATTLE RULES", BATTLE_RULES, key="fiction_rules")

    extra = st.text_area(
        "Optional rules / scenario",
        placeholder="e.g. neutral arena, no outside help, win by knockout or surrender",
        height=72,
        key="fiction_extra",
    )

    b1, b2 = st.columns([3, 1.4])
    with b1:
        go = st.button("⚔️  ANALYSE THE MATCHUP", width="stretch", key="fiction_go")
    with b2:
        demo_go = st.button("👁️ Preview Demo Report", width="stretch", key="fiction_demo")

    if go or demo_go:
        if not a_name.strip() or not b_name.strip():
            st.warning("Enter two character or team names for comparison.")
        elif a_name.strip().casefold() == b_name.strip().casefold():
            st.warning("Choose two different characters for this versus matchup.")
        else:
            if demo_go:
                result = build_demo_report("fiction", typ, a_name.strip(), b_name.strip())
                st.session_state["last_fiction_result"] = {
                    "result": result,
                    "a": a_name.strip(),
                    "b": b_name.strip(),
                    "typ": typ,
                    "a_resolved": a_resolved,
                    "b_resolved": b_resolved,
                }
            else:
                with st.spinner("Researching canon feats & counters with Gemini..."):
                    ctx = (
                        f"Type: {typ}. Universe: {universe or 'Identify from names'}. "
                        f"Versions: {versions or 'State version assumptions clearly'}. "
                        f"Battle rules: {rules}. {extra}"
                    )
                    prompt = build_prompt(
                        mode="fiction",
                        domain=typ,
                        a=a_name.strip(),
                        b=b_name.strip(),
                        context=ctx,
                        format_choice="",
                        extras=extra,
                        a_resolved=a_resolved,
                        b_resolved=b_resolved,
                    )
                    result, err = cached_grounded_analysis(
                        prompt,
                        cfg["api_key"],
                        cfg["model"],
                        st.session_state.use_grounding,
                    )
                if result:
                    metrics, clean_text = parse_metrics_from_report(
                        result["text"], a_name.strip(), b_name.strip(), supports_draw=False
                    )
                    result_store = dict(result)
                    result_store["metrics"] = metrics
                    result_store["text"] = clean_text
                    st.session_state["last_fiction_result"] = {
                        "result": result_store,
                        "a": a_name.strip(),
                        "b": b_name.strip(),
                        "typ": typ,
                        "a_resolved": a_resolved,
                        "b_resolved": b_resolved,
                    }
                    st.session_state.reports.insert(
                        0,
                        {
                            "type": "Anime / Fiction",
                            "title": f"{a_name.strip()} vs {b_name.strip()}",
                            "sport": typ,
                            "text": clean_text,
                            "sources": result.get("sources", []),
                            "model": result.get("model", cfg["model"]),
                            "time": time.strftime("%Y-%m-%d %H:%M"),
                        },
                    )
                else:
                    st.error(err)

    if st.session_state.get("last_fiction_result"):
        saved = st.session_state["last_fiction_result"]
        render_analysis_output(
            saved["result"],
            saved["a"],
            saved["b"],
            supports_draw=False,
            download_key="dl_fiction_live",
            arena_label="Anime / Fiction",
            domain_label=saved["typ"],
            mode="fiction",
            a_resolved=saved.get("a_resolved"),
            b_resolved=saved.get("b_resolved"),
        )
        st.caption(
            "Fictional battle percentages are subjective interpretations of documented feats and declared assumptions, "
            "not empirical real-world probabilities."
        )


# -------------------------------------------------------------------
# PAGE 4: RECENT REPORTS
# -------------------------------------------------------------------
elif page == "Recent Reports":
    st.markdown(
        '<div class="kicker">YOUR SESSION</div><div class="brand" style="font-size:42px">RECENT REPORTS</div>',
        unsafe_allow_html=True,
    )
    if not st.session_state.reports:
        st.info("No live reports generated in this session yet. Run a comparison in Real Sports Lab or Anime & Fictional Battles first.")
    else:
        top_r1, top_r2 = st.columns([4, 1])
        with top_r1:
            filter_q = st.text_input("Filter session reports", placeholder="Search by team, character, or sport...")
        with top_r2:
            st.write("")
            if st.button("🗑️ Clear History", width="stretch"):
                st.session_state.reports = []
                st.rerun()

        filtered = [
            r
            for r in st.session_state.reports
            if not filter_q.strip()
            or filter_q.strip().lower() in (r["title"] + " " + r["sport"] + " " + r["type"]).lower()
        ]
        if not filtered:
            st.warning("No matching reports found for that filter.")
        for i, rep in enumerate(filtered):
            with st.expander(f"{rep['type']} · {rep['title']} · {rep['sport']} · {rep['time']}", expanded=(i == 0)):
                st.markdown(rep["text"])
                for src in rep.get("sources", [])[:12]:
                    st.markdown(f"- [{src['title']}]({src['url']})")
                slug = re.sub(r"[^a-zA-Z0-9]+", "_", rep["title"]).strip("_") or f"report_{i}"
                c_dl1, c_dl2 = st.columns(2)
                with c_dl1:
                    st.download_button(
                        "Download Markdown (.md)",
                        data=format_report_markdown(rep),
                        file_name=f"{slug}.md",
                        mime="text/markdown",
                        width="stretch",
                        key=f"hist_md_{i}",
                    )
                with c_dl2:
                    st.download_button(
                        "Download HTML (.html)",
                        data=format_report_html(rep),
                        file_name=f"{slug}.html",
                        mime="text/html",
                        width="stretch",
                        key=f"hist_html_{i}",
                    )


# -------------------------------------------------------------------
# PAGE 5: ABOUT RAN-NEETI
# -------------------------------------------------------------------
elif page == "About RAN-NEETI":
    st.markdown(
        '<div class="kicker">PROJECT OVERVIEW</div><div class="brand" style="font-size:42px">WHAT RAN-NEETI DOES</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="panel">
            <div class="section-title">One Platform. Two Separate Arenas.</div>
            <p>RAN-NEETI provides dedicated comparison workflows for <strong>Real-World Sports</strong> and
            <strong>Anime &amp; Fictional Matchups</strong>. Each comparison verifies Side A and Side B independently
            via public APIs (Wikipedia / MediaWiki, AniList, and Jikan) and generates an evidence-aware scouting report
            via the Gemini API with Google Search grounding.</p>
            <hr>
            <div class="section-title">Every Report Aims to Include</div>
            <ul>
                <li>Matchup / character version identity and context</li>
                <li>Outcome probabilities clearly labeled as qualitative AI estimates or cited figures</li>
                <li>Capabilities, strengths, weaknesses, and key matchup edges</li>
                <li>Major moves / tactical plays with triggers, impact, opponent counters, and risks</li>
                <li>Critical turning points, what-if simulations, and win conditions</li>
                <li>Source links, assumptions, unknowns, and uncertainty notes</li>
            </ul>
            <hr>
            <div class="section-title">Honest Technical Boundaries</div>
            <p>Web search grounding does not guarantee complete or infallible data, and public portrait APIs
            may return ambiguous matches (use the candidate selector to verify the right entity). A grounded
            language-model report is not a separately trained multi-sport machine-learning prediction engine.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Configure Gemini API Key (Streamlit Cloud Secrets)")
    st.write("Create a Gemini API key in Google AI Studio, then paste these exact lines into Streamlit Cloud → App settings → Secrets:")
    st.code(
        'GEMINI_API_KEY = "paste_your_private_key_here"\nGEMINI_MODEL = "gemini-3.5-flash-lite"',
        language="toml",
    )
    st.caption("Important: Keep GEMINI_API_KEY on one line inside double quotes, and never commit your real key to GitHub.")
