"""Plotly chart helpers for dashboard and agent results."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PALETTE = ["#0F6E56", "#1F4E79", "#0EA5A4", "#D97706", "#334155", "#64748B"]

LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, Segoe UI, sans-serif", color="#1A2421", size=13),
    margin=dict(l=40, r=20, t=48, b=40),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
)


def style(fig: go.Figure, title: str | None = None) -> go.Figure:
    fig.update_layout(**LAYOUT, title=dict(text=title or "", font=dict(size=16)))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(26,36,33,0.08)", zeroline=False)
    return fig


def students_dept_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        df,
        names="department",
        values="students",
        color_discrete_sequence=PALETTE,
        hole=0.45,
    )
    return style(fig, "Students by Department")


def students_sem_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df,
        x="semester",
        y="students",
        color_discrete_sequence=[PALETTE[0]],
        text="students",
    )
    fig.update_traces(textposition="outside")
    return style(fig, "Students by Semester")


def attendance_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df,
        x="avg_attendance",
        y="course",
        orientation="h",
        color="avg_attendance",
        color_continuous_scale=["#D97706", "#0EA5A4", "#0F6E56"],
    )
    fig.update_layout(coloraxis_showscale=False)
    return style(fig, "Average Attendance by Course (%)")


def assessment_chart(df: pd.DataFrame) -> go.Figure:
    melted = df.melt(
        id_vars=["department"],
        value_vars=["avg_internal", "avg_exam", "avg_assignment"],
        var_name="component",
        value_name="score",
    )
    melted["component"] = melted["component"].str.replace("avg_", "").str.title()
    fig = px.bar(
        melted,
        x="department",
        y="score",
        color="component",
        barmode="group",
        color_discrete_sequence=PALETTE,
    )
    return style(fig, "Average Assessment Components by Department")


def fee_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        df,
        names="status",
        values="students",
        color_discrete_sequence=[PALETTE[0], PALETTE[1]],
        hole=0.5,
    )
    return style(fig, "Fee Payment Status")


def admission_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        df,
        x="year",
        y="admissions",
        markers=True,
        color_discrete_sequence=[PALETTE[2]],
    )
    return style(fig, "Admissions by Year")


def result_chart(
    df: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    title: str = "Query Result Visualisation",
) -> go.Figure | None:
    if df is None or df.empty:
        return None
    chart_type = (chart_type or "table").lower()
    if chart_type == "table":
        return None

    cols = list(df.columns)
    x = x if x in cols else cols[0]
    numeric = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    y = y if y in cols else (numeric[0] if numeric else (cols[1] if len(cols) > 1 else cols[0]))

    plot_df = df.head(40).copy()

    if chart_type == "pie":
        fig = px.pie(
            plot_df,
            names=x,
            values=y,
            color_discrete_sequence=PALETTE,
            hole=0.35,
        )
    elif chart_type == "line":
        fig = px.line(
            plot_df,
            x=x,
            y=y,
            markers=True,
            color_discrete_sequence=[PALETTE[0]],
        )
    elif chart_type == "scatter":
        fig = px.scatter(
            plot_df,
            x=x,
            y=y,
            color_discrete_sequence=[PALETTE[1]],
        )
    else:
        fig = px.bar(
            plot_df,
            x=x,
            y=y,
            color_discrete_sequence=[PALETTE[0]],
        )
        fig.update_layout(xaxis_tickangle=-35)

    return style(fig, title)
