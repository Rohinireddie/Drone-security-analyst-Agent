"""Responsive, local-first operations console for simulated drone patrols."""
from __future__ import annotations

import base64
import csv
import html
import io
from datetime import date, datetime, time

import streamlit as st

import config
from agent.analyst import LocalAnalyst
from agent.context import ConversationContext
from alerts.rules import evaluate_alerts
from database.db import Database
from indexing.index import FrameIndex
from indexing.pipeline import ProcessingPipeline
from telemetry.simulator import build_frames


st.set_page_config(
    page_title="SentinelDock | Property monitoring",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DRONE_LOGO_DATA = base64.b64encode(
    (config.PROJECT_ROOT / "assets" / "drone-logo.png").read_bytes()
).decode("ascii")

_STYLE = """
<style>
:root {
  --sd-bg: #f4f6fb; --sd-panel: #ffffff; --sd-panel-2: #f7f8fc;
  --sd-border: #b8c5d5; --sd-text: #26354a; --sd-muted: #59687d;
  --sd-teal: #398f91; --sd-teal-dim: #e4f3f1;
  --sd-red: #bd6872; --sd-amber: #a97936; --sd-green: #4b8a6c;
}
html, body, [class*="css"] { font-family: 'Segoe UI', ui-sans-serif, system-ui, sans-serif; }
.stApp { background:var(--sd-bg); color:var(--sd-text); }
.block-container { max-width: 1500px; padding: 1.65rem 2.25rem 3rem; }
[data-testid="stHeader"] { background:rgba(244,246,251,.92); }
[data-testid="stToolbar"] { right:1rem; }
section[data-testid="stSidebar"] {
  background:#edf1f8; border-right:1px solid var(--sd-border);
}
section[data-testid="stSidebar"] > div { padding-top:1.2rem; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
  color:#526078!important;font-size:.92rem;font-weight:550; }
.brand { display:flex; align-items:center; gap:11px; margin:4px 0 4px; }
.brand-mark { width:38px;height:38px;border-radius:12px;background:var(--sd-teal-dim);
  border:1px solid #cce5e2;display:grid;place-items:center;
  color:var(--sd-teal);font-size:20px; }
.brand-name { font-size:1.08rem;font-weight:800;letter-spacing:-.03em;color:var(--sd-text); }
.brand-sub { color:var(--sd-muted);font-size:.73rem;margin-top:1px; }
.eyebrow { color:#276d70;text-transform:uppercase;letter-spacing:.08em;
  font:700 .7rem 'DM Mono',monospace; }
.topline { display:flex;justify-content:space-between;align-items:center;gap:18px;
  border-bottom:2px solid var(--sd-border);padding:3px 0 20px;margin-bottom:22px; }
.topline > div:first-child { flex:1 1 auto;min-width:0; }
.topline .eyebrow { white-space:nowrap; }
.topline .sim-badge { flex:0 0 auto; }
.header-right { display:flex;align-items:center;gap:12px;flex:0 0 auto; }
.drone-logo { display:block;width:68px;height:54px;object-fit:contain; }
.page-title { font-size:1.8rem;font-weight:800;letter-spacing:-.045em;line-height:1.12;color:#202e42; }
.page-sub { color:var(--sd-muted);font-size:.88rem;margin-top:5px; }
.sim-badge { border:1px solid #cce5e2;background:var(--sd-teal-dim);
  color:var(--sd-teal);border-radius:999px;padding:8px 12px;
  font:500 .68rem 'Cascadia Code',Consolas,monospace;white-space:nowrap; }
.status-banner { display:flex;align-items:center;gap:14px;padding:17px 19px;
  background:linear-gradient(110deg,#e9f5f2,#f8fbfa);
  border:2px solid #c5e0da;border-radius:14px;margin-bottom:20px; }
.status-banner.alerted { background:linear-gradient(110deg,#fbf1e4,#fffaf3);
  border-color:#e4cfad; }
.status-icon { font-size:23px; }
.status-title { font-size:.88rem;font-weight:800;letter-spacing:.045em; }
.status-copy { color:var(--sd-muted);font-size:.84rem;margin-top:4px;line-height:1.5; }
.metric-card { box-sizing:border-box;background:var(--sd-panel);border:2px solid var(--sd-border);
  border-radius:14px;padding:17px 18px;min-height:126px;height:100%;
  box-shadow:0 2px 8px rgba(48,64,92,.035); }
.metric-top { display:flex;justify-content:space-between;align-items:center;color:var(--sd-muted);
  font-size:.78rem;font-weight:600; }
.metric-icon { color:var(--sd-teal);font-size:1.05rem; }
.metric-value { font:600 1.9rem 'Cascadia Code',Consolas,monospace;color:var(--sd-text);margin-top:13px;
  letter-spacing:-.06em; }
.metric-detail { color:var(--sd-muted);font-size:.76rem;margin-top:2px; }
.panel { background:var(--sd-panel);border:2px solid var(--sd-border);border-radius:15px;
  padding:18px 19px;margin-bottom:15px; }
.panel-head { display:flex;justify-content:space-between;align-items:center;gap:10px;
  margin-bottom:13px; }
.panel-title { font-weight:700;font-size:.96rem; }
.panel-hint { color:var(--sd-muted);font-size:.75rem; }
.event-row { padding:13px 14px;border:2px solid #b6c3d3;border-radius:11px;
  margin:9px 0;background:#fbfcfe;box-shadow:0 2px 6px rgba(48,64,92,.035); }
.event-meta { display:flex;align-items:center;gap:9px;flex-wrap:wrap;font-size:.76rem; }
.mono { font-family:'Cascadia Code',Consolas,monospace; }
.event-id { color:var(--sd-teal);font-weight:500; }
.event-location { color:var(--sd-text);font-weight:700; }
.event-copy { color:var(--sd-muted);font-size:.82rem;line-height:1.45;margin-top:6px; }
.pill { display:inline-block;border:1px solid var(--sd-border);border-radius:999px;
  padding:3px 8px;color:var(--sd-muted);  font:500 .65rem 'Cascadia Code',Consolas,monospace; }
.pill.teal { color:var(--sd-teal);border-color:#cce5e2;background:#e8f4f2; }
.pill.red { color:var(--sd-red);border-color:#efd9dc;background:#fbf0f1; }
.pill.amber { color:var(--sd-amber);border-color:#efdfc7;background:#fbf4e9; }
.pill.green { color:var(--sd-green);border-color:#d6e8dc;background:#edf6f0; }
.telemetry-grid { display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px; }
.telemetry-cell { padding:12px;border:1.5px solid #d7e0eb;border-radius:10px;background:var(--sd-panel-2);min-width:0; }
.telemetry-label { color:var(--sd-muted);font-size:.72rem; }
.telemetry-value { font:500 .85rem 'Cascadia Code',Consolas,monospace;color:var(--sd-text);margin-top:5px;
  overflow-wrap:anywhere; }
.zone-grid { display:grid;grid-template-columns:repeat(2,minmax(0,1fr));
  grid-auto-rows:1fr;gap:12px; }
.zone-cell { box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;
  min-width:0;min-height:106px;height:100%;border:2px solid #b6c3d3;background:#f8fafd;
  border-radius:12px;padding:14px;box-shadow:0 2px 6px rgba(48,64,92,.045); }
.zone-name { min-height:2.2em;font-size:.84rem;font-weight:750;line-height:1.35;
  text-transform:capitalize;overflow-wrap:anywhere; }
.zone-state { color:var(--sd-muted);font-size:.7rem;margin-top:12px; }
.zone-state .pill { display:inline-flex;align-items:center;min-height:22px;
  white-space:normal;line-height:1.3; }
.severity-critical,.severity-high { color:var(--sd-red); }
.severity-medium { color:var(--sd-amber); }
.severity-low { color:var(--sd-green); }
.alert-card { padding:15px;border:2px solid var(--sd-border);border-radius:12px;
  background:var(--sd-panel);margin:9px 0;box-shadow:0 2px 8px rgba(48,64,92,.035); }
.alert-card.open { border-left:3px solid #d9b477; }
.alert-card.acknowledged { border-left:3px solid #82b8b2; }
.alert-card.resolved { border-left:3px solid #8dbc9b;opacity:.88; }
.empty-state { text-align:center;padding:32px 16px;color:var(--sd-muted);
  border:2px dashed var(--sd-border);border-radius:13px; }
.empty-icon { font-size:1.7rem;margin-bottom:8px; }
.replay-box { padding:24px;border:2px solid var(--sd-border);border-radius:16px;
  background:radial-gradient(ellipse at 70% 0%,#edf7f5,transparent 58%),var(--sd-panel); }
.replay-time { font:500 2.2rem 'Cascadia Code',Consolas,monospace;letter-spacing:-.06em; }
.replay-track { height:6px;border-radius:999px;background:var(--sd-panel-2);margin:17px 0 8px; }
.replay-fill { height:6px;border-radius:999px;background:#72b7ae; }
.stButton > button, .stDownloadButton > button { border-radius:9px;border:1px solid #d9e0eb;
  background:#fff;color:#344258;font-weight:650;min-height:2.55rem; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color:#a9c9c4;color:#286e70; }
.stButton > button[kind="primary"] { background:#75b9b0;border-color:#75b9b0;color:#173c3d; }
div[data-testid="stTextInput"] input,
div[data-testid="stDateInput"] input,
div[data-testid="stTimeInput"] input,
div[data-testid="stDateInput"] [role="spinbutton"],
div[data-testid="stTimeInput"] [role="spinbutton"] {
  box-sizing:border-box;border:2px solid #aebdce!important;border-radius:9px!important;
  background:#fff!important;color:#26354a!important;
  -webkit-text-fill-color:#26354a!important;opacity:1!important; }
div[data-testid="stSelectbox"] [role="group"] {
  box-sizing:border-box;border:2px solid #aebdce!important;border-radius:9px!important;
  background:#fff!important;color:#26354a!important;min-height:42px; }
div[data-testid="stSelectbox"] [role="combobox"] {
  color:#26354a!important;-webkit-text-fill-color:#26354a!important;
  background:transparent!important; }
div[data-testid="stSelectbox"] button {
  color:#59687d!important;background:transparent!important; }
div[data-testid="stSelectbox"] button svg,
div[data-testid="stSelectbox"] button svg path {
  color:#59687d!important;stroke:#59687d!important; }
div[data-testid="stDateInput"] [role="group"],
div[data-testid="stTimeInput"] [role="group"] {
  border:2px solid #aebdce!important;border-radius:9px!important;background:#fff!important;
  color:#26354a!important; }
div[data-testid="stDateInput"] [role="group"] input,
div[data-testid="stTimeInput"] [role="group"] input {
  border:0!important;background:transparent!important;color:#26354a!important;
  -webkit-text-fill-color:#26354a!important; }
div[data-testid="stTimeInput"] [role="spinbutton"] {
  border:0!important;background:transparent!important;color:#26354a!important;
  -webkit-text-fill-color:#26354a!important; }
div[data-testid="stSelectbox"] [role="listbox"],
div[data-testid="stSelectbox"] [role="option"] {
  background:#fff!important;color:#26354a!important; }
div[data-testid="stSelectbox"] [role="option"]:hover {
  background:#e8f4f2!important; }
div[data-baseweb="popover"], div[data-baseweb="menu"] {
  background:#fff!important;color:#26354a!important; }
div[data-baseweb="popover"] [role="option"], div[data-baseweb="menu"] [role="option"] {
  color:#26354a!important; }
div[data-baseweb="popover"] [role="option"]:hover,
div[data-baseweb="menu"] [role="option"]:hover { background:#e8f4f2!important; }
div[data-testid="stForm"] label,
div[data-testid="stForm"] label p,
div[data-testid="stForm"] [data-testid="stWidgetLabel"] p {
  color:#26354a!important;font-weight:650; }
div[data-testid="stForm"] input:not([type="hidden"]) {
  color:#26354a!important;-webkit-text-fill-color:#26354a; }
div[data-testid="stForm"] input[type="text"]::placeholder {
  color:#59687d!important;-webkit-text-fill-color:#59687d;opacity:1; }
div[data-testid="stForm"] [role="combobox"],
div[data-testid="stForm"] [role="spinbutton"] { color:#26354a!important; }
div[data-testid="stForm"] [data-baseweb="select"] * { color:#26354a!important; }
div[data-testid="stCaptionContainer"] p { color:#59687d!important; }
div[data-testid="stMarkdownContainer"] h1,
div[data-testid="stMarkdownContainer"] h2,
div[data-testid="stMarkdownContainer"] h3,
div[data-testid="stMarkdownContainer"] h4,
div[data-testid="stMarkdownContainer"] strong { color:#26354a; }
div[data-testid="stExpander"] { border-color:var(--sd-border);border-radius:10px;background:#fff; }
div[data-testid="stAlert"] { border-radius:11px; }
div[class*="st-key-card-"] {
  border:2px solid #b6c3d3!important;border-radius:14px!important;
  background:#fff!important;box-shadow:0 2px 9px rgba(48,64,92,.06);padding:14px!important;
}
div.st-key-card-recent-activity,
div.st-key-card-latest-telemetry,
div.st-key-card-monitored-zones {
  border:0!important;border-radius:0!important;background:transparent!important;
  box-shadow:none!important;padding:0!important;
}
[data-testid="column"] { min-width:0; }
[data-testid="stHorizontalBlock"] { align-items:stretch;gap:1rem; }
section[data-testid="stSidebar"] [role="radiogroup"] label {
  border-radius:9px;padding:.3rem .45rem;margin:.1rem 0;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#e4eaf3; }
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background:#dfeeea;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
  color:#286e70!important;font-weight:700;
}
hr { border-color:var(--sd-border); }
@media (max-width: 1200px) and (min-width: 851px) {
  .topline { align-items:flex-start;flex-direction:column; }
  .header-right { align-self:flex-end; }
}
@media (max-width: 850px) {
  .block-container { padding:1rem 1rem 2rem; }
  .zone-grid { grid-template-columns:repeat(2,minmax(0,1fr));gap:9px; }
  .topline { align-items:flex-start;flex-direction:column; }
  .header-right { align-self:flex-end; }
  .drone-logo { width:56px;height:44px; }
  .sim-badge { white-space:normal; }
}
</style>
"""
st.markdown(_STYLE, unsafe_allow_html=True)


@st.cache_resource
def load_database() -> Database:
    db = Database(config.DATABASE_PATH)
    ProcessingPipeline(db).process(build_frames())
    return db


def _safe(value) -> str:
    return html.escape(str(value))


def _time_label(timestamp: str, include_date: bool = False) -> str:
    parsed = datetime.fromisoformat(timestamp)
    return parsed.strftime("%b %d · %H:%M" if include_date else "%H:%M")


def _badge(text: str, variant: str = "") -> str:
    css_variant = f" {variant}" if variant else ""
    return f'<span class="pill{css_variant}">{_safe(text)}</span>'


def _metric_card(label: str, value, detail: str, icon: str) -> None:
    st.markdown(
        f"""<div class="metric-card">
          <div class="metric-top"><span>{_safe(label)}</span><span class="metric-icon">{icon}</span></div>
          <div class="metric-value">{_safe(value)}</div>
          <div class="metric-detail">{_safe(detail)}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def _event_card(frame: dict, has_alert: bool = False) -> None:
    with st.container(border=True, key=f"card-event-{frame['frame_id']}"):
        metadata = (
            f"**{_safe(frame['frame_id'])}** · "
            f"{_safe(_time_label(frame['timestamp']))} · "
            f"**{_safe(frame['drone_location'])}**"
        )
        if has_alert:
            metadata += " · :red[**ALERT**]"
        st.markdown(metadata)
        st.write(frame["description"])


def _alert_card(alert: dict, controls: bool = False) -> None:
    status = alert.get("status", "open")
    severity = alert["severity"].lower()
    st.markdown(
        f"""<div class="alert-card {_safe(status)}">
          <div class="event-meta">
            <strong class="severity-{_safe(severity)}">{_safe(severity.upper())}</strong>
            {_badge(alert['category'])}
            {_badge(status.upper(), 'teal' if status == 'acknowledged' else 'green' if status == 'resolved' else 'amber')}
            <span class="mono">{_safe(_time_label(alert['first_seen'], True))}</span>
          </div>
          <div class="event-copy" style="color:var(--sd-text);margin-top:9px">
            {_safe(alert['message'])}
          </div>
          <div class="panel-hint" style="margin-top:7px">
            {_safe(alert['location'])} · frame {_safe(alert['frame_id'])}
          </div>
        </div>""",
        unsafe_allow_html=True,
    )
    if not controls:
        return
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Acknowledge", key=f"ack_{alert['alert_key']}",
                     disabled=status != "open", use_container_width=True):
            database.set_alert_status(alert["alert_key"], "acknowledged")
            st.rerun()
    with c2:
        if st.button("Resolve", key=f"resolve_{alert['alert_key']}",
                     disabled=status == "resolved", use_container_width=True):
            database.set_alert_status(alert["alert_key"], "resolved")
            st.rerun()
    with c3:
        if st.button("Reopen", key=f"reopen_{alert['alert_key']}",
                     disabled=status == "open", use_container_width=True):
            database.set_alert_status(alert["alert_key"], "open")
            st.rerun()


def _telemetry_cell(label: str, value: str) -> str:
    return (
        f'<div class="telemetry-cell"><div class="telemetry-label">{_safe(label)}</div>'
        f'<div class="telemetry-value">{_safe(value)}</div></div>'
    )


def _page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""<div class="topline">
          <div><div class="eyebrow">PROPERTY OPERATIONS</div>
          <div class="page-title">{_safe(title)}</div>
          <div class="page-sub">{_safe(subtitle)}</div></div>
          <div class="header-right">
            <div class="sim-badge">● &nbsp; SIMULATED FEED &nbsp;·&nbsp; {config.SIMULATION_DATE}</div>
            <img class="drone-logo" src="data:image/png;base64,{DRONE_LOGO_DATA}" alt="Drone logo">
          </div>
        </div>""",
        unsafe_allow_html=True,
    )


def _csv_bytes(rows: list[dict]) -> bytes:
    output = io.StringIO()
    columns = (
        "frame_id", "timestamp", "drone_location", "lat", "lon",
        "altitude_m", "speed_mps", "description",
    )
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def _find_bounds(selected_date: date, start_time: time, end_time: time):
    start = datetime.combine(selected_date, start_time).isoformat()
    end = datetime.combine(selected_date, end_time).replace(
        second=59, microsecond=999999
    ).isoformat()
    if start > end:
        return None, None
    return start, end


database = load_database()
frame_index = FrameIndex(database)
analyst = LocalAnalyst(frame_index)
all_frames = database.query_frames()
all_alerts = database.get_alerts()
all_detections = database.get_detections()
alert_frame_ids = {alert["frame_id"] for alert in all_alerts}
page_names = (
    "Overview",
    "Live replay",
    "Frame explorer",
    "Event search",
    "Alert centre",
    "AI analyst",
    "System configuration",
)

st.sidebar.markdown(
    """<div class="brand"><div class="brand-mark">⌁</div><div>
       <div class="brand-name">SentinelDock</div>
       <div class="brand-sub">Property security console</div></div></div>""",
    unsafe_allow_html=True,
)
st.sidebar.markdown("---")
st.sidebar.markdown('<div class="eyebrow">WORKSPACE</div>', unsafe_allow_html=True)
page = st.sidebar.radio("Navigation", page_names, label_visibility="collapsed")
st.sidebar.markdown("---")
st.sidebar.markdown(
    '<div class="panel-hint">LOCAL-FIRST PROTOTYPE<br>Caption rules · SQLite · Human review</div>',
    unsafe_allow_html=True,
)
st.sidebar.caption(config.DATA_LABEL)

if page == "Overview":
    _page_header(
        "Security overview",
        f"{config.SIMULATED_PROPERTY} · daily patrol summary",
    )
    high_alerts = [a for a in all_alerts if a["severity"] in {"critical", "high"}]
    people_count = sum(d["object_type"] == "person" for d in all_detections)
    vehicle_count = sum(d["object_type"] == "vehicle" for d in all_detections)
    banner_class = "status-banner alerted" if high_alerts else "status-banner"
    status_label = "REVIEW REQUIRED" if high_alerts else "NOMINAL"
    status_copy = (
        f"{len(all_frames)} simulated frames indexed · {len(all_alerts)} rule alerts · "
        "Review alerts before drawing conclusions. This feed is synthetic."
    )
    st.markdown(
        f"""<div class="{banner_class}">
          <div class="status-icon">{'◈' if high_alerts else '✓'}</div><div>
          <div class="status-title">{status_label} <span class="panel-hint">/ SIMULATION</span></div>
          <div class="status-copy">{_safe(status_copy)}</div></div></div>""",
        unsafe_allow_html=True,
    )
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        _metric_card("Indexed frames", len(all_frames), "Timestamped patrol records", "⌁")
    with m2:
        _metric_card("Person sightings", people_count, "Caption-matched frames", "◉")
    with m3:
        _metric_card("Vehicle sightings", vehicle_count, "Caption-matched frames", "▰")
    with m4:
        _metric_card("Open alerts", len(database.get_alerts(status="open")),
                     f"{len(high_alerts)} high priority · needs review", "!")

    left, right = st.columns([1.55, 1], gap="medium")
    with left:
        with st.container(border=True, key="card-recent-activity"):
            st.markdown(
                '<div class="panel-head"><div class="panel-title">Recent activity</div>'
                '<div class="panel-hint">LATEST SIMULATED OBSERVATIONS</div></div>',
                unsafe_allow_html=True,
            )
            for frame in reversed(all_frames[-6:]):
                _event_card(frame, frame["frame_id"] in alert_frame_ids)
    with right:
        latest = all_frames[-1] if all_frames else None
        with st.container(border=True, key="card-latest-telemetry"):
            st.markdown(
                '<div class="panel-head"><div class="panel-title">Latest telemetry</div>'
                '<div class="panel-hint">DEMO FLIGHT DATA</div></div>',
                unsafe_allow_html=True,
            )
            if latest:
                telemetry_markup = (
                    '<div class="telemetry-grid">'
                    + _telemetry_cell("ZONE", latest["drone_location"])
                    + _telemetry_cell("TIMESTAMP", _time_label(latest["timestamp"], True))
                    + _telemetry_cell("ALTITUDE", f"{latest['altitude_m']} m")
                    + _telemetry_cell("SPEED", f"{latest['speed_mps']} m/s")
                    + _telemetry_cell("COORDINATES", f"{latest['lat']}, {latest['lon']}")
                    + _telemetry_cell("SOURCE", "Synthetic")
                    + "</div>"
                )
                st.markdown(telemetry_markup, unsafe_allow_html=True)
            else:
                st.caption("No telemetry is available.")

    with st.container(border=True, key="card-monitored-zones"):
        st.markdown(
            '<div class="panel-head"><div class="panel-title">Monitored zones</div>'
            '<div class="panel-hint">RULE CONFIGURATION</div></div>',
            unsafe_allow_html=True,
        )
        zone_cards = []
        for zone, details in config.ZONES.items():
            restricted = details["restricted"]
            state_text = "Restricted · after-hours rules" if restricted else "Monitored"
            variant = "amber" if restricted else "teal"
            zone_cards.append(
                f'<div class="zone-cell"><div class="zone-name">{_safe(zone)}</div>'
                f'<div class="zone-state">{_badge(state_text, variant)}</div></div>'
            )
        st.markdown(
            f'<div class="zone-grid">{"".join(zone_cards)}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("#### Alerts needing review")
    open_alerts = database.get_alerts(status="open")
    if open_alerts:
        for alert in open_alerts[:3]:
            _alert_card(alert)
    else:
        st.markdown(
            '<div class="empty-state"><div class="empty-icon">✓</div>'
            'No open simulated alerts.</div>',
            unsafe_allow_html=True,
        )

elif page == "Live replay":
    _page_header("Patrol replay", "Step through the deterministic sample sortie frame by frame.")
    if not all_frames:
        st.markdown('<div class="empty-state">No frames are indexed yet.</div>', unsafe_allow_html=True)
    else:
        if "replay_position" not in st.session_state:
            st.session_state.replay_position = len(all_frames) - 1
        st.session_state.replay_position = min(
            max(0, st.session_state.replay_position), len(all_frames) - 1
        )
        current_position = st.session_state.replay_position
        current = all_frames[current_position]
        controls = st.columns([1, 1, 4])
        with controls[0]:
            if st.button("← Previous", disabled=current_position == 0, use_container_width=True):
                st.session_state.replay_position -= 1
                st.session_state.replay_slider = st.session_state.replay_position + 1
                st.rerun()
        with controls[1]:
            if st.button("Next →", disabled=current_position >= len(all_frames) - 1,
                         type="primary", use_container_width=True):
                st.session_state.replay_position += 1
                st.session_state.replay_slider = st.session_state.replay_position + 1
                st.rerun()
        with controls[2]:
            st.slider(
                "Frame position", min_value=1, max_value=len(all_frames),
                value=current_position + 1, key="replay_slider",
                label_visibility="collapsed",
                on_change=lambda: setattr(
                    st.session_state, "replay_position",
                    st.session_state.replay_slider - 1,
                ),
            )
        visible_frames = all_frames[:current_position + 1]
        visible_ids = {frame["frame_id"] for frame in visible_frames}
        visible_detections = [d for d in all_detections if d["frame_id"] in visible_ids]
        replay_alerts = evaluate_alerts(visible_frames, visible_detections)
        progress = round((current_position + 1) / len(all_frames) * 100)
        st.markdown(
            f"""<div class="replay-box">
              <div class="eyebrow">FRAME {current_position + 1:02d} / {len(all_frames):02d}</div>
              <div class="replay-time">{_safe(_time_label(current['timestamp'], True))}</div>
              <div class="event-meta" style="margin-top:9px">
                {_badge(current['drone_location'], 'teal')}
                {_badge('SIMULATED FRAME')}
                {_badge(f"{current['altitude_m']} m altitude")}
                {_badge(f"{current['speed_mps']} m/s")}
              </div>
              <div class="replay-track"><div class="replay-fill" style="width:{progress}%"></div></div>
              <div class="event-copy">{_safe(current['description'])}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        detail_left, detail_right = st.columns(2)
        with detail_left:
            st.markdown("#### Frame detections")
            frame_detections = database.get_detections(current["frame_id"])
            if frame_detections:
                for detection in frame_detections:
                    st.markdown(
                        f"- **{_safe(detection['object_type'].title())}** · "
                        f"{_safe(detection['label'])} · {_safe(detection['activity'])}"
                    )
            else:
                st.caption("No caption-rule matches for this frame.")
        with detail_right:
            st.markdown(f"#### Alerts observed up to this frame · {len(replay_alerts)}")
            if replay_alerts:
                for alert in replay_alerts:
                    _alert_card(alert)
            else:
                st.caption("No alert rule has matched earlier frames in this replay.")
        st.markdown("#### Patrol sequence")
        for frame in reversed(visible_frames[-5:]):
            _event_card(frame, frame["frame_id"] in {a["frame_id"] for a in replay_alerts})

elif page == "Frame explorer":
    _page_header("Frame explorer", "Browse indexed descriptions with structured telemetry.")
    left, right = st.columns([1, 2.2], gap="large")
    with left:
        object_options = ["Any object", "person", "vehicle", "truck", "van", "car"]
        selected_object = st.selectbox("Detected object", object_options, key="explorer_object")
        location_options = ["Any zone", *config.ZONES.keys()]
        selected_location = st.selectbox("Patrol zone", location_options, key="explorer_zone")
        use_time = st.checkbox("Limit by time window", key="explorer_use_time")
        since = until = None
        if use_time:
            selected_date = st.date_input(
                "Patrol date", value=date.fromisoformat(config.SIMULATION_DATE),
                key="explorer_date",
            )
            from_time, to_time = st.columns(2)
            with from_time:
                start_time = st.time_input("From", value=time(0, 0), key="explorer_from")
            with to_time:
                end_time = st.time_input("To", value=time(23, 59), key="explorer_to")
            since, until = _find_bounds(selected_date, start_time, end_time)
            if since is None:
                st.error("Start time must be earlier than or equal to end time.")
        query = st.text_input("Caption contains", placeholder="e.g. pacing, Ford F150")
        run_search = st.button("Apply filters", type="primary", use_container_width=True)
        if "explorer_submitted" not in st.session_state:
            st.session_state.explorer_submitted = False
        if run_search:
            st.session_state.explorer_submitted = True
        if st.button("Reset filters", use_container_width=True):
            st.session_state.explorer_submitted = False
            st.rerun()
    with right:
        if not st.session_state.get("explorer_submitted", False):
            rows = all_frames
        elif use_time and since is None:
            rows = []
        else:
            rows = frame_index.search(
                object_name=None if selected_object == "Any object" else selected_object,
                location=None if selected_location == "Any zone" else selected_location,
                since=since,
                until=until,
                text=query or None,
            )
        st.markdown(
            f'<div class="panel-head"><div class="panel-title">Indexed frames</div>'
            f'<div class="panel-hint">{len(rows)} RESULT(S)</div></div>',
            unsafe_allow_html=True,
        )
        if rows:
            st.download_button(
                "Download matching frames · CSV",
                data=_csv_bytes(rows),
                file_name="sentineldock_frames.csv",
                mime="text/csv",
            )
            for frame in rows:
                _event_card(frame, frame["frame_id"] in alert_frame_ids)
        else:
            st.markdown(
                '<div class="empty-state"><div class="empty-icon">⌕</div>'
                'No frames match the selected filters.</div>',
                unsafe_allow_html=True,
            )

elif page == "Event search":
    _page_header("Event search", "Search frame captions across the local patrol index.")
    with st.form("event_search_form"):
        text_query = st.text_input(
            "Describe what you are looking for",
            placeholder="blue Ford, person pacing, restricted gate…",
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            event_object = st.selectbox(
                "Object type", ["Any", "person", "truck", "van", "car"]
            )
        with c2:
            event_location = st.selectbox("Zone", ["Any", *config.ZONES.keys()])
        with c3:
            event_date = st.date_input(
                "Patrol date", value=date.fromisoformat(config.SIMULATION_DATE)
            )
        c4, c5 = st.columns(2)
        with c4:
            event_from = st.time_input("From", value=time(0, 0))
        with c5:
            event_to = st.time_input("To", value=time(23, 59))
        submitted = st.form_submit_button("Search event index", type="primary")
    if submitted:
        event_since, event_until = _find_bounds(event_date, event_from, event_to)
        if event_since is None:
            st.error("Start time must be earlier than or equal to end time.")
        else:
            rows = frame_index.search(
                object_name=None if event_object == "Any" else event_object,
                location=None if event_location == "Any" else event_location,
                since=event_since,
                until=event_until,
                text=text_query or None,
            )
            st.markdown(f"#### {len(rows)} matching event frame(s)")
            if rows:
                st.download_button(
                    "Export search results",
                    data=_csv_bytes(rows),
                    file_name="sentineldock_event_search.csv",
                    mime="text/csv",
                )
                for frame in rows:
                    _event_card(frame, frame["frame_id"] in alert_frame_ids)
            else:
                st.markdown(
                    '<div class="empty-state"><div class="empty-icon">⌕</div>'
                    'No matching frames found in the simulated index.</div>',
                    unsafe_allow_html=True,
                )
    else:
        st.markdown("#### Search examples")
        st.caption("Try a vehicle model, an activity, or a zone-specific object.")
        examples = ("Ford F150", "person pacing", "courtyard van")
        cols = st.columns(len(examples))
        for col, example in zip(cols, examples):
            with col:
                st.markdown(f'<div class="zone-cell">{_safe(example)}</div>', unsafe_allow_html=True)

elif page == "Alert centre":
    _page_header("Alert centre", "Triage rule-generated events. Acknowledge, resolve, or reopen.")
    summary = st.columns(4)
    for col, status in zip(summary, ("open", "acknowledged", "resolved", None)):
        with col:
            title = "All alerts" if status is None else status.title()
            count = len(database.get_alerts(status=status))
            _metric_card(title, count, "Current simulation", "!")
    c1, c2 = st.columns(2)
    with c1:
        status_filter = st.selectbox(
            "Workflow state", ["All", "open", "acknowledged", "resolved"]
        )
    with c2:
        severity_filter = st.selectbox(
            "Severity", ["All", "critical", "high", "medium", "low"]
        )
    filtered_alerts = database.get_alerts(
        status=None if status_filter == "All" else status_filter
    )
    if severity_filter != "All":
        filtered_alerts = [
            alert for alert in filtered_alerts
            if alert["severity"].lower() == severity_filter
        ]
    st.markdown(f"#### {len(filtered_alerts)} alert(s)")
    if filtered_alerts:
        for alert in filtered_alerts:
            _alert_card(alert, controls=True)
    else:
        st.markdown(
            '<div class="empty-state"><div class="empty-icon">✓</div>'
            'Nothing in this alert filter.</div>',
            unsafe_allow_html=True,
        )

elif page == "AI analyst":
    _page_header("Local security analyst", "Ask plain-language questions of the indexed simulated frames.")
    st.info(
        "This analyst uses local deterministic query routing, not a hosted LLM. "
        "Answers reflect caption text and may be incomplete."
    )
    if "analyst_context" not in st.session_state:
        st.session_state.analyst_context = ConversationContext(max_turns=8)
    q1, q2, q3 = st.columns(3)
    suggestions = (
        ("Truck events", "show truck events"),
        ("People at gate", "who was at the main gate"),
        ("Alerts", "show alerts"),
    )
    for col, (label, prompt) in zip((q1, q2, q3), suggestions):
        with col:
            if st.button(label, key=f"analyst_suggest_{label}", use_container_width=True):
                st.session_state.analyst_pending_question = prompt
    with st.form("analyst_form"):
        question = st.text_input(
            "Question",
            value=st.session_state.pop("analyst_pending_question", ""),
            placeholder="e.g. show blue Ford truck events between 12:00 and 13:00",
        )
        submitted = st.form_submit_button("Ask analyst", type="primary")
    if submitted:
        try:
            answer = analyst.answer(question)
            st.session_state.analyst_context.add(question, answer)
        except ValueError as exc:
            st.error(str(exc))
    for turn_index, turn in enumerate(reversed(st.session_state.analyst_context.recent())):
        with st.container(border=True, key=f"card-analyst-turn-{turn_index}"):
            st.markdown(f"**You asked:** {_safe(turn['question'])}")
            st.markdown(turn["answer"])
    if st.session_state.analyst_context.recent():
        if st.button("Clear conversation"):
            st.session_state.analyst_context = ConversationContext(max_turns=8)
            st.rerun()

else:
    _page_header("System configuration", "Review the prototype's local data and active demonstration rules.")
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True, key="card-property-source"):
            st.markdown("#### Property and data source")
            st.markdown(
                '<div class="telemetry-grid">'
                + _telemetry_cell("PROPERTY", config.SIMULATED_PROPERTY)
                + _telemetry_cell("SIMULATION DATE", config.SIMULATION_DATE)
                + _telemetry_cell("DATA SOURCE", "Seeded local scenarios")
                + _telemetry_cell("PERSISTENCE", "SQLite · local disk")
                + "</div>",
                unsafe_allow_html=True,
            )
        with st.container(border=True, key="card-runtime-boundaries"):
            st.markdown("#### Runtime boundaries")
            st.markdown(
                '<div class="event-copy">No live drone connection · No raw video ingestion · '
                'No face recognition · No cloud model calls by default · Human review required.</div>',
                unsafe_allow_html=True,
            )
    with col2:
        with st.container(border=True, key="card-alert-rule-thresholds"):
            st.markdown("#### Alert rule thresholds")
            rules = [
                ("Loitering", f"{config.LOITER_MIN_OBSERVATIONS}+ observations over "
                 f"{config.LOITER_MINUTES}+ min; gaps ≤ {config.LOITER_MAX_GAP_MINUTES} min"),
                ("Repeat truck", f"{config.REPEAT_VEHICLE_MIN_OBSERVATIONS}+ same-day detections"),
                ("Restricted zone", f"{config.RESTRICTED_START_HOUR:02d}:00–"
                 f"{config.RESTRICTED_END_HOUR:02d}:00 local simulation time; "
                 f"incidents grouped within {config.ALERT_INCIDENT_GAP_MINUTES} min"),
            ]
            for name, description in rules:
                st.markdown(
                    f'<div class="event-row"><strong>{_safe(name)}</strong>'
                    f'<div class="event-copy">{_safe(description)}</div></div>',
                    unsafe_allow_html=True,
                )
    st.markdown("#### Database inventory")
    inventory = database.counts()
    inv1, inv2, inv3 = st.columns(3)
    for col, key, label in (
        (inv1, "frames", "Indexed frames"),
        (inv2, "detections", "Caption detections"),
        (inv3, "alerts", "Generated alerts"),
    ):
        with col:
            _metric_card(label, inventory[key], "Local SQLite records", "·")
