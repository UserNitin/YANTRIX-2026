"""Autonomous University Intelligence Agent — plan, query, validate, analyse."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import pandas as pd

from agent.fallback import plan_from_heuristics
from agent.llm import chat, extract_json, is_configured
from agent.safety import sanitize_sql, validate_readonly_sql
from db.connection import get_schema_text, run_query


ActivityCallback = Callable[[str, str, dict | None], None]


@dataclass
class AgentResult:
    answer: str
    sql: str | None = None
    dataframe: pd.DataFrame | None = None
    chart_type: str = "table"
    chart_x: str | None = None
    chart_y: str | None = None
    activities: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    used_llm: bool = False


SYSTEM_PLANNER = """You are the planning module of an Autonomous University Intelligence Agent.
You translate natural-language questions about a university SQLite database into ONE read-only SQL query.

Rules:
- Output ONLY valid JSON (no markdown commentary outside JSON).
- Use ONLY SELECT / WITH queries. Never mutate data.
- Prefer JOINs across related tables when needed.
- Limit large list results to 50 rows unless the user asks for more.
- Attendance % = 100.0 * classes_attended / total_classes
- Total assessment score = internal_marks + exam_marks + assignment_score
- Fee outstanding = total_fees - amount_paid
- If the question is unclear, set needs_clarification=true and explain what is missing.
- Suggest a chart_type among: table, bar, line, pie, scatter
- Set chart_x / chart_y to column names suitable for plotting when chart_type is not table.

JSON schema:
{
  "intent": "short description",
  "sql": "SELECT ...",
  "chart_type": "bar|line|pie|scatter|table",
  "chart_x": "column or null",
  "chart_y": "column or null",
  "needs_clarification": false,
  "clarification": null
}
"""

SYSTEM_ANALYST = """You are the analysis module of an Autonomous University Intelligence Agent.
Given the user question, the SQL that was run, and a preview of the result rows, write a clear,
insightful answer in plain language. Mention key numbers, comparisons and patterns.
Do not invent rows that are not in the data. If results are empty, say so and suggest a refined question.
Keep the answer concise (3–8 sentences). Use markdown lightly (bullets ok)."""


class UniversityIntelligenceAgent:
    def __init__(self) -> None:
        self.schema = get_schema_text()
        self.history: list[dict[str, str]] = []

    def ask(
        self,
        question: str,
        on_activity: ActivityCallback | None = None,
    ) -> AgentResult:
        activities: list[dict[str, Any]] = []

        def emit(stage: str, detail: str, meta: dict | None = None) -> None:
            item = {"stage": stage, "detail": detail, "meta": meta or {}}
            activities.append(item)
            if on_activity:
                on_activity(stage, detail, meta)

        emit("understand", f"Received request: {question}")
        emit("schema", "Loaded relational schema and table relationships.")

        used_llm = False
        plan: dict[str, Any]

        if is_configured():
            emit("plan", "Invoking LLM planner to design database operations…")
            try:
                plan = self._llm_plan(question)
                used_llm = True
                emit("plan", f"Intent identified: {plan.get('intent', 'n/a')}", plan)
            except Exception as exc:  # noqa: BLE001
                emit("adapt", f"LLM planner failed ({exc}); switching to heuristic planner.")
                plan = plan_from_heuristics(question)
                emit("plan", f"Heuristic intent: {plan.get('intent')}", plan)
        else:
            emit(
                "plan",
                "No LLM API key configured — using autonomous heuristic planner.",
            )
            plan = plan_from_heuristics(question)
            emit("plan", f"Intent identified: {plan.get('intent')}", plan)

        if plan.get("needs_clarification"):
            msg = plan.get("clarification") or "Please clarify your request."
            emit("clarify", msg)
            result = AgentResult(
                answer=msg,
                activities=activities,
                used_llm=used_llm,
            )
            self._remember(question, msg)
            return result

        sql = sanitize_sql(str(plan.get("sql") or ""))
        ok, validated_or_err = validate_readonly_sql(sql)
        if not ok:
            emit("validate", f"Rejected unsafe SQL: {validated_or_err}")
            # One repair attempt with LLM, else heuristic
            if used_llm and is_configured():
                emit("adapt", "Attempting SQL repair…")
                try:
                    plan = self._llm_repair(question, sql, validated_or_err)
                    sql = sanitize_sql(str(plan.get("sql") or ""))
                    ok, validated_or_err = validate_readonly_sql(sql)
                except Exception as exc:  # noqa: BLE001
                    emit("error", f"Repair failed: {exc}")
            if not ok:
                emit("error", validated_or_err)
                return AgentResult(
                    answer=f"Could not produce a safe query: {validated_or_err}",
                    activities=activities,
                    error=validated_or_err,
                    used_llm=used_llm,
                )

        sql = validated_or_err
        emit("validate", "SQL validated as read-only SELECT.", {"sql": sql})
        emit("execute", "Executing query against university_intelligence.db…")

        try:
            df = run_query(sql)
        except Exception as exc:  # noqa: BLE001
            emit("error", f"Query execution failed: {exc}")
            if used_llm and is_configured():
                emit("adapt", "Retrying with repaired SQL after execution error…")
                try:
                    plan = self._llm_repair(question, sql, str(exc))
                    sql2 = sanitize_sql(str(plan.get("sql") or ""))
                    ok, validated_or_err = validate_readonly_sql(sql2)
                    if ok:
                        sql = validated_or_err
                        emit("execute", "Re-executing repaired query…", {"sql": sql})
                        df = run_query(sql)
                    else:
                        raise RuntimeError(validated_or_err)
                except Exception as exc2:  # noqa: BLE001
                    emit("error", str(exc2))
                    return AgentResult(
                        answer=f"Database error: {exc2}",
                        sql=sql,
                        activities=activities,
                        error=str(exc2),
                        used_llm=used_llm,
                    )
            else:
                return AgentResult(
                    answer=f"Database error: {exc}",
                    sql=sql,
                    activities=activities,
                    error=str(exc),
                    used_llm=used_llm,
                )

        emit(
            "retrieve",
            f"Retrieved {len(df)} row(s), {len(df.columns)} column(s).",
            {"columns": list(df.columns), "rows": len(df)},
        )
        emit("analyse", "Evaluating results and composing insights…")

        chart_type = plan.get("chart_type") or "table"
        chart_x = plan.get("chart_x")
        chart_y = plan.get("chart_y")
        if chart_x and chart_x not in df.columns:
            chart_x = df.columns[0] if len(df.columns) else None
        if chart_y and chart_y not in df.columns:
            numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
            chart_y = numeric[0] if numeric else None

        answer = self._compose_answer(question, sql, df, used_llm)
        emit("respond", "Response ready with supporting query results.")

        self._remember(question, answer)
        return AgentResult(
            answer=answer,
            sql=sql,
            dataframe=df,
            chart_type=chart_type if len(df) else "table",
            chart_x=chart_x,
            chart_y=chart_y,
            activities=activities,
            used_llm=used_llm,
        )

    def _context_block(self) -> str:
        if not self.history:
            return ""
        recent = self.history[-4:]
        bits = [f"User: {h['user']}\nAssistant: {h['assistant']}" for h in recent]
        return "Recent conversation:\n" + "\n".join(bits)

    def _llm_plan(self, question: str) -> dict[str, Any]:
        user = (
            f"Database schema:\n{self.schema}\n\n"
            f"{self._context_block()}\n\n"
            f"User question: {question}\n"
            "Return the JSON plan now."
        )
        raw = chat(
            [
                {"role": "system", "content": SYSTEM_PLANNER},
                {"role": "user", "content": user},
            ]
        )
        return extract_json(raw)

    def _llm_repair(self, question: str, bad_sql: str, error: str) -> dict[str, Any]:
        user = (
            f"Database schema:\n{self.schema}\n\n"
            f"User question: {question}\n"
            f"Previous SQL:\n{bad_sql}\n"
            f"Error:\n{error}\n"
            "Fix the SQL. Return JSON plan only."
        )
        raw = chat(
            [
                {"role": "system", "content": SYSTEM_PLANNER},
                {"role": "user", "content": user},
            ]
        )
        return extract_json(raw)

    def _compose_answer(
        self, question: str, sql: str, df: pd.DataFrame, used_llm: bool
    ) -> str:
        if df.empty:
            return (
                "The query ran successfully but returned no matching records. "
                "Try broadening filters or checking identifiers (e.g. student IDs like U0001)."
            )

        preview = df.head(20).to_dict(orient="records")
        summary_stats = {
            "row_count": len(df),
            "columns": list(df.columns),
        }

        if used_llm and is_configured():
            try:
                raw = chat(
                    [
                        {"role": "system", "content": SYSTEM_ANALYST},
                        {
                            "role": "user",
                            "content": json.dumps(
                                {
                                    "question": question,
                                    "sql": sql,
                                    "summary": summary_stats,
                                    "preview_rows": preview,
                                },
                                default=str,
                            ),
                        },
                    ],
                    temperature=0.2,
                )
                return raw
            except Exception:  # noqa: BLE001
                pass

        return self._heuristic_answer(question, df)

    def _heuristic_answer(self, question: str, df: pd.DataFrame) -> str:
        lines = [
            f"Found **{len(df)}** result row(s) for your question.",
        ]
        numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        for col in numeric[:3]:
            series = df[col].dropna()
            if series.empty:
                continue
            lines.append(
                f"- **{col}**: min={series.min():.2f}, max={series.max():.2f}, "
                f"avg={series.mean():.2f}"
            )
        # Highlight first few categorical values if useful
        for col in df.columns:
            if col in numeric:
                continue
            uniques = df[col].dropna().astype(str).unique().tolist()
            if 1 < len(uniques) <= 8:
                lines.append(f"- **{col}** values: {', '.join(uniques)}")
        lines.append("See the result table and visualisation below for full detail.")
        return "\n".join(lines)

    def _remember(self, question: str, answer: str) -> None:
        self.history.append({"user": question, "assistant": answer[:1200]})
