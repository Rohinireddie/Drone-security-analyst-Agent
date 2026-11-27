"""Streamlit dashboard for the simulated drone-security analyst."""
import streamlit as st
from datetime import date, datetime, time

import config
from agent.analyst import LocalAnalyst
from agent.context import ConversationContext
from database.db import Database
from indexing.index import FrameIndex
from indexing.pipeline import ProcessingPipeline
from telemetry.simulator import build_frames

st.set_page_config(page_title="Drone Security Analyst", page_icon="🛡️", layout="wide")

@st.cache_resource
def load_demo():
    database = Database(config.DATABASE_PATH)
    ProcessingPipeline(database).process(build_frames())
    return database


def render_alerts(alerts):
    if not alerts:
        st.success("No alerts in the current simulated index.")
        return
    for alert in alerts:
        st.markdown(
            f"**{alert['severity'].upper()} · {alert['category']}** — "
            f"{alert['message']}  \n"
            f"`{alert['first_seen']}` · {alert['location']} · frame `{alert['frame_id']}`"
        )


def render_frames(frames):
    if not frames:
        st.info("No matching frames.")
        return
    for frame in frames:
        st.markdown(
            f"**{frame['timestamp']} · {frame['drone_location']}** "
            f"· frame `{frame['frame_id']}`"
        )
        st.caption(
            f"{frame['description']} · altitude {frame['altitude_m']} m · "
            f"speed {frame['speed_mps']} m/s"
        )


database = load_demo()
index = FrameIndex(database)
analyst = LocalAnalyst(index)

st.title("Drone Security Analyst")
st.caption(config.DATA_LABEL + " · Text-described frames · Local SQLite index")

page = st.sidebar.radio("View", ("Overview", "Frame search", "Analyst"))
counts = database.counts()

if page == "Overview":
    st.subheader(config.SIMULATED_PROPERTY)
    st.info("Prototype only: all activity is deterministic simulated data, not a live drone feed.")
    first, second, third = st.columns(3)
    first.metric("Indexed frames", counts["frames"])
    second.metric("Detections", counts["detections"])
    third.metric("Alerts", counts["alerts"])
    st.subheader("Security alerts")
    render_alerts(database.get_alerts())
    st.subheader("Recent simulated frames")
    render_frames(database.query_frames()[-8:])
elif page == "Frame search":
    st.subheader("Search indexed frame descriptions")
    object_name = st.selectbox("Object", ("Any", "truck", "van", "car", "person"))
    location = st.selectbox(
        "Location", ("Any", "main gate", "garage", "east perimeter", "courtyard")
    )
    use_time = st.checkbox("Filter by date/time")
    start_bound = end_bound = None
    if use_time:
        selected_date = st.date_input(
            "Simulation date", value=date.fromisoformat(config.SIMULATION_DATE)
        )
        start_time = st.time_input("From", value=time(0, 0))
        end_time = st.time_input("Through", value=time(23, 59))
        start_bound = datetime.combine(selected_date, start_time).isoformat()
        end_bound = datetime.combine(selected_date, end_time).isoformat()
        if start_bound > end_bound:
            st.error("The start time must not be later than the end time.")
            st.stop()
    rows = index.search(
        object_name=None if object_name == "Any" else object_name,
        location=None if location == "Any" else location,
        since=start_bound,
        until=end_bound,
    )
    st.write(f"{len(rows)} matching frame(s)")
    render_frames(rows)
else:
    st.subheader("Ask about the local frame index")
    st.caption('Try “show truck events”, “people at the main gate”, or “show alerts”.')
    if "analyst_context" not in st.session_state:
        st.session_state.analyst_context = ConversationContext(max_turns=6)
    with st.form("analyst_question"):
        question = st.text_input("Question")
        submitted = st.form_submit_button("Ask")
    if submitted and question:
        try:
            answer = analyst.answer(question)
            st.session_state.analyst_context.add(question, answer)
        except ValueError as exc:
            st.error(str(exc))
    for turn in st.session_state.analyst_context.recent():
        st.markdown(f"**You:** {turn['question']}")
        st.text(turn["answer"])
