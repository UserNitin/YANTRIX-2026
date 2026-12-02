"""
YANTRIX 2026 — Autonomous University Intelligence System
Alliance University Agentic AI Challenge
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from agent.llm import is_configured, _provider
from agent.sql_agent import UniversityIntelligenceAgent
from components.charts import (
    admission_chart,
    assessment_chart,
    attendance_chart,
    fee_chart,
    result_chart,
    students_dept_chart,
    students_sem_chart,
)
from db import analytics

ROOT = Path(__file__).resolve().parent
CSS = (ROOT / "assets" / "styles.css").read_text(encoding="utf-8")

SAMPLE_QUESTIONS = [
    "How many students are there in each department?",
    "Show average attendance by course",
    "List students with outstanding fee payments",
    "Who are the top 10 performing students?",
    "Show attendance details for student U0001",
    "Compare assessment scores across departments",
    "How many MCA students are enrolled?",
    "Show admissions by year",
]


def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def init_state() -> None:
    if "agent" not in st.session_state:
        st.session_state.agent = UniversityIntelligenceAgent()
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "query_log" not in st.session_state:
        st.session_state.query_log = []


def fmt_inr(n: float | int) -> str:
    try:
        return f"₹{int(n):,}"
    except Exception:
        return str(n)


def render_hero() -> None:
    provider = _provider().upper()
    mode = (
        f'<span class="status-pill status-on">LLM · {provider}</span>'
        if is_configured()
        else '<span class="status-pill status-off">Heuristic agent (add API key for LLM)</span>'
    )
    st.markdown(
        f"""
        <div class="brand-hero">
          <div class="brand-kicker">YANTRIX 2026 · Alliance University</div>
          <h1 class="brand-title">University Intelligence</h1>
          <p class="brand-sub">
            An autonomous agent that understands natural language, investigates the university
            database, executes read-only analysis, and returns actionable insights with live visuals.
          </p>
          <div style="margin-top:0.7rem">{mode}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard() -> None:
    metrics = analytics.overview_metrics()
    st.markdown(
        f"""
        <div class="metric-grid">
          <div class="metric-card">
            <div class="metric-label">Students</div>
            <div class="metric-value">{metrics['students']}</div>
            <div class="metric-hint">Across all programmes</div>
          </div>
          <div class="metric-card">
            <div class="metric-label">Courses</div>
            <div class="metric-value">{metrics['courses']}</div>
            <div class="metric-hint">{metrics['enrollments']} enrollments</div>
          </div>
          <div class="metric-card">
            <div class="metric-label">Avg Attendance</div>
            <div class="metric-value">{metrics['avg_attendance']}%</div>
            <div class="metric-hint">All course sections</div>
          </div>
          <div class="metric-card">
            <div class="metric-label">Outstanding Fees</div>
            <div class="metric-value">{fmt_inr(metrics['outstanding_fees'])}</div>
            <div class="metric-hint">{metrics['fees_partial']} partial · {metrics['fees_paid']} paid</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<h2 class="section-head">Campus pulse</h2>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-copy">Live aggregates pulled directly from university_intelligence.db</p>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            students_dept_chart(analytics.students_by_department()),
            use_container_width=True,
        )
        st.plotly_chart(
            attendance_chart(analytics.attendance_by_course()),
            use_container_width=True,
        )
    with c2:
        st.plotly_chart(
            students_sem_chart(analytics.students_by_semester()),
            use_container_width=True,
        )
        st.plotly_chart(
            fee_chart(analytics.fee_status_breakdown()),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(
            assessment_chart(analytics.assessment_by_department()),
            use_container_width=True,
        )
    with c4:
        st.plotly_chart(
            admission_chart(analytics.admission_trend()),
            use_container_width=True,
        )

    st.markdown('<h2 class="section-head">Watchlists</h2>', unsafe_allow_html=True)
    w1, w2 = st.columns(2)
    with w1:
        st.markdown("**Top performers**")
        st.dataframe(analytics.top_performers(), use_container_width=True, hide_index=True)
    with w2:
        st.markdown("**Attendance below 50%**")
        st.dataframe(analytics.low_attendance(), use_container_width=True, hide_index=True)

    with st.expander("Course catalog"):
        st.dataframe(analytics.course_catalog(), use_container_width=True, hide_index=True)


def render_activity(activities: list[dict]) -> None:
    if not activities:
        st.info("Agent activity will appear here when you ask a question.")
        return
    html = ['<div class="panel">']
    for a in activities:
        stage = a.get("stage", "")
        detail = a.get("detail", "")
        html.append(
            f'<div class="activity-item">'
            f'<div class="activity-stage">{stage}</div>'
            f'<div class="activity-detail">{detail}</div>'
            f"</div>"
        )
    html.append("</div>")
    st.markdown("\n".join(html), unsafe_allow_html=True)


def run_agent(question: str) -> None:
    agent: UniversityIntelligenceAgent = st.session_state.agent
    with st.spinner("Agent investigating the university database…"):
        result = agent.ask(question)

    payload = {
        "role": "assistant",
        "content": result.answer,
        "sql": result.sql,
        "activities": result.activities,
        "chart_type": result.chart_type,
        "chart_x": result.chart_x,
        "chart_y": result.chart_y,
        "used_llm": result.used_llm,
        "error": result.error,
        "table": None,
    }
    if result.dataframe is not None:
        payload["table"] = result.dataframe.to_dict(orient="list")
        st.session_state.query_log.append(
            {
                "question": question,
                "sql": result.sql,
                "rows": len(result.dataframe),
                "intent": next(
                    (a["detail"] for a in result.activities if a["stage"] == "plan"),
                    "",
                ),
            }
        )
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append(payload)


def render_workspace() -> None:
    st.markdown(
        '<h2 class="section-head">Natural language workspace</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="section-copy">Ask anything about students, courses, attendance, assessments or fees. '
        "Follow-up questions keep conversational context.</p>",
        unsafe_allow_html=True,
    )

    chips = " ".join(f'<span class="chip">{q}</span>' for q in SAMPLE_QUESTIONS[:4])
    st.markdown(f'<div class="chip-row">{chips}</div>', unsafe_allow_html=True)

    cols = st.columns(4)
    for i, q in enumerate(SAMPLE_QUESTIONS[:4]):
        if cols[i].button(f"Try #{i+1}", key=f"sample_{i}", use_container_width=True):
            run_agent(q)
            st.rerun()

    left, right = st.columns([1.35, 1])

    with left:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    if msg.get("sql"):
                        with st.expander("Inspect generated SQL", expanded=False):
                            st.markdown(
                                f'<div class="sql-box">{msg["sql"]}</div>',
                                unsafe_allow_html=True,
                            )
                    table = msg.get("table")
                    if table:
                        df = pd.DataFrame(table)
                        st.dataframe(df, use_container_width=True, hide_index=True)
                        fig = result_chart(
                            df,
                            msg.get("chart_type", "table"),
                            msg.get("chart_x"),
                            msg.get("chart_y"),
                        )
                        if fig is not None:
                            st.plotly_chart(fig, use_container_width=True)

        prompt = st.chat_input("Ask the university intelligence agent…")
        if prompt:
            run_agent(prompt)
            st.rerun()

    with right:
        st.markdown("#### Agent activity")
        last = next(
            (m for m in reversed(st.session_state.messages) if m["role"] == "assistant"),
            None,
        )
        if last:
            render_activity(last.get("activities") or [])
            badge = "LLM-assisted" if last.get("used_llm") else "Heuristic planner"
            st.caption(f"Execution mode: {badge}")
        else:
            st.info("Submit a question to watch the agent plan, query and analyse.")

        st.markdown("#### More starter questions")
        for i, q in enumerate(SAMPLE_QUESTIONS[4:]):
            if st.button(q, key=f"more_{i}", use_container_width=True):
                run_agent(q)
                st.rerun()


def render_history() -> None:
    st.markdown(
        '<h2 class="section-head">Query & result exploration</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="section-copy">Session history of natural-language questions and the SQL the agent executed.</p>',
        unsafe_allow_html=True,
    )
    log = st.session_state.query_log
    if not log:
        st.warning("No queries yet. Ask something in the workspace tab.")
        return

    for i, item in enumerate(reversed(log), start=1):
        with st.expander(f"#{len(log) - i + 1} · {item['question']}", expanded=(i == 1)):
            st.markdown(f"**Rows returned:** {item['rows']}")
            if item.get("intent"):
                st.caption(item["intent"])
            st.markdown(
                f'<div class="sql-box">{item.get("sql") or "—"}</div>',
                unsafe_allow_html=True,
            )

    if st.button("Clear session history"):
        st.session_state.messages = []
        st.session_state.query_log = []
        st.session_state.agent = UniversityIntelligenceAgent()
        st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="University Intelligence | YANTRIX 2026",
        page_icon="◈",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_css()
    init_state()
    render_hero()

    tab_dash, tab_ask, tab_hist = st.tabs(
        ["Interactive Dashboard", "Ask the Agent", "Query Explorer"]
    )
    with tab_dash:
        render_dashboard()
    with tab_ask:
        render_workspace()
    with tab_hist:
        render_history()


if __name__ == "__main__":
    main()
