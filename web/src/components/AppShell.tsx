"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  AdmissionLine,
  AssessmentBars,
  AttendanceBars,
  DeptPie,
  FeePie,
  ResultChart,
  SemesterBars,
} from "./Charts";
import { DataTable } from "./DataTable";

type Row = Record<string, string | number | null>;

type DashboardData = {
  metrics: {
    students: number;
    courses: number;
    enrollments: number;
    avg_attendance: number;
    fees_paid: number;
    fees_partial: number;
    outstanding_fees: number;
  };
  byDepartment: Row[];
  bySemester: Row[];
  attendanceByCourse: Row[];
  assessmentByDepartment: Row[];
  feeStatus: Row[];
  admissionTrend: Row[];
  topPerformers: Row[];
  lowAttendance: Row[];
  courseCatalog: Row[];
  llm: { configured: boolean; provider: string };
};

type Activity = { stage: string; detail: string };

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sql?: string | null;
  rows?: Row[];
  chart_type?: string;
  chart_x?: string | null;
  chart_y?: string | null;
  activities?: Activity[];
  used_llm?: boolean;
};

type QueryLog = { question: string; sql: string | null; rows: number };

const SAMPLES = [
  "How many students are there in each department?",
  "Show average attendance by course",
  "List students with outstanding fee payments",
  "Who are the top 10 performing students?",
  "Show attendance details for student U0001",
  "Compare assessment scores across departments",
  "How many MCA students are enrolled?",
  "Show admissions by year",
];

function formatInr(n: number) {
  return `₹${Math.round(n).toLocaleString("en-IN")}`;
}

function renderLiteMarkdown(text: string) {
  return text.split("\n").map((line, i) => {
    const html = line
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/^- (.+)$/, "• $1");
    return (
      <p key={i} dangerouslySetInnerHTML={{ __html: html || "&nbsp;" }} />
    );
  });
}

export default function AppShell() {
  const [tab, setTab] = useState<"dashboard" | "ask" | "history">("dashboard");
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [dashError, setDashError] = useState<string | null>(null);
  const [loadingDash, setLoadingDash] = useState(true);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [queryLog, setQueryLog] = useState<QueryLog[]>([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch("/api/metrics");
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to load metrics");
        if (!cancelled) setDash(data);
      } catch (err) {
        if (!cancelled)
          setDashError(err instanceof Error ? err.message : String(err));
      } finally {
        if (!cancelled) setLoadingDash(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const lastAssistant = useMemo(
    () => [...messages].reverse().find((m) => m.role === "assistant"),
    [messages],
  );

  async function ask(q: string) {
    const trimmed = q.trim();
    if (!trimmed || asking) return;
    setAsking(true);
    setTab("ask");
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setQuestion("");
    try {
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: trimmed, history }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Agent request failed");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
          sql: data.sql,
          rows: data.rows,
          chart_type: data.chart_type,
          chart_x: data.chart_x,
          chart_y: data.chart_y,
          activities: data.activities,
          used_llm: data.used_llm,
        },
      ]);
      setQueryLog((prev) => [
        ...prev,
        {
          question: trimmed,
          sql: data.sql,
          rows: Array.isArray(data.rows) ? data.rows.length : 0,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${err instanceof Error ? err.message : String(err)}`,
          activities: [{ stage: "error", detail: "Request failed" }],
        },
      ]);
    } finally {
      setAsking(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void ask(question);
  }

  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
      <section className="brand-hero mb-5">
        <div className="text-[0.78rem] font-semibold uppercase tracking-[0.16em] opacity-85">
          YANTRIX 2026 · Alliance University
        </div>
        <h1 className="display mt-1 text-[clamp(1.8rem,3.2vw,2.55rem)] font-bold leading-tight">
          University Intelligence
        </h1>
        <p className="mt-2 max-w-3xl text-[1rem] opacity-92">
          An autonomous agent that understands natural language, investigates the
          university database, executes read-only analysis, and returns actionable
          insights — now deployable on Vercel.
        </p>
        <div className="mt-3">
          {dash?.llm?.configured ? (
            <span className="inline-flex rounded-full bg-white/15 px-3 py-1 text-xs font-bold">
              LLM · {dash.llm.provider.toUpperCase()}
            </span>
          ) : (
            <span className="inline-flex rounded-full bg-[#d97706]/20 px-3 py-1 text-xs font-bold text-[#ffedd5]">
              Heuristic agent (add API key for LLM)
            </span>
          )}
        </div>
      </section>

      <div className="mb-5 flex flex-wrap gap-2 rounded-full border border-[var(--line)] bg-white/50 p-1.5 backdrop-blur">
        {(
          [
            ["dashboard", "Interactive Dashboard"],
            ["ask", "Ask the Agent"],
            ["history", "Query Explorer"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            className={`tab-btn ${tab === id ? "active" : ""}`}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "dashboard" && (
        <section className="space-y-5">
          {loadingDash && <p className="text-[var(--muted)]">Loading live metrics…</p>}
          {dashError && (
            <p className="rounded-xl bg-red-50 px-4 py-3 text-red-700">{dashError}</p>
          )}
          {dash && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  {
                    label: "Students",
                    value: dash.metrics.students,
                    hint: "Across all programmes",
                  },
                  {
                    label: "Courses",
                    value: dash.metrics.courses,
                    hint: `${dash.metrics.enrollments} enrollments`,
                  },
                  {
                    label: "Avg Attendance",
                    value: `${dash.metrics.avg_attendance}%`,
                    hint: "All course sections",
                  },
                  {
                    label: "Outstanding Fees",
                    value: formatInr(dash.metrics.outstanding_fees),
                    hint: `${dash.metrics.fees_partial} partial · ${dash.metrics.fees_paid} paid`,
                  },
                ].map((m, i) => (
                  <div
                    key={m.label}
                    className="panel p-4"
                    style={{ animationDelay: `${i * 0.05}s` }}
                  >
                    <div className="text-[0.78rem] font-semibold uppercase tracking-wide text-[var(--muted)]">
                      {m.label}
                    </div>
                    <div className="display mt-1 text-3xl font-bold text-[var(--teal-deep)]">
                      {m.value}
                    </div>
                    <div className="mt-1 text-sm text-[var(--muted)]">{m.hint}</div>
                  </div>
                ))}
              </div>

              <div>
                <h2 className="display text-xl">Campus pulse</h2>
                <p className="mb-3 text-[var(--muted)]">
                  Live aggregates from university_intelligence.db
                </p>
                <div className="grid gap-4 lg:grid-cols-2">
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Students by department</h3>
                    <DeptPie data={dash.byDepartment} />
                  </div>
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Students by semester</h3>
                    <SemesterBars data={dash.bySemester} />
                  </div>
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Attendance by course</h3>
                    <AttendanceBars data={dash.attendanceByCourse} />
                  </div>
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Fee payment status</h3>
                    <FeePie data={dash.feeStatus} />
                  </div>
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Assessment by department</h3>
                    <AssessmentBars data={dash.assessmentByDepartment} />
                  </div>
                  <div className="panel p-4">
                    <h3 className="mb-2 font-semibold">Admissions by year</h3>
                    <AdmissionLine data={dash.admissionTrend} />
                  </div>
                </div>
              </div>

              <div className="grid gap-4 lg:grid-cols-2">
                <div className="panel p-4">
                  <h3 className="mb-3 font-semibold">Top performers</h3>
                  <DataTable rows={dash.topPerformers} />
                </div>
                <div className="panel p-4">
                  <h3 className="mb-3 font-semibold">Attendance below 50%</h3>
                  <DataTable rows={dash.lowAttendance} />
                </div>
              </div>

              <details className="panel p-4">
                <summary className="cursor-pointer font-semibold">Course catalog</summary>
                <div className="mt-3">
                  <DataTable rows={dash.courseCatalog} />
                </div>
              </details>
            </>
          )}
        </section>
      )}

      {tab === "ask" && (
        <section className="space-y-4">
          <div>
            <h2 className="display text-xl">Natural language workspace</h2>
            <p className="text-[var(--muted)]">
              Ask about students, courses, attendance, assessments or fees.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {SAMPLES.map((s) => (
              <button key={s} className="chip" onClick={() => void ask(s)} disabled={asking}>
                {s}
              </button>
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-[1.35fr_1fr]">
            <div className="panel flex min-h-[28rem] flex-col p-4">
              <div className="mb-3 flex-1 space-y-3 overflow-y-auto">
                {!messages.length && (
                  <p className="text-sm text-[var(--muted)]">
                    Ask a question to start the agent investigation loop.
                  </p>
                )}
                {messages.map((m, i) => (
                  <div
                    key={i}
                    className={`rounded-2xl px-3.5 py-3 ${
                      m.role === "user"
                        ? "ml-8 bg-[rgba(15,110,86,0.1)]"
                        : "mr-4 bg-white border border-[var(--line)]"
                    }`}
                  >
                    <div className="mb-1 text-[0.7rem] font-bold uppercase tracking-wide text-[var(--muted)]">
                      {m.role === "user" ? "You" : "Agent"}
                    </div>
                    <div className="markdown-lite text-sm leading-relaxed">
                      {renderLiteMarkdown(m.content)}
                    </div>
                    {m.role === "assistant" && m.sql && (
                      <details className="mt-3">
                        <summary className="cursor-pointer text-xs font-semibold text-[var(--teal)]">
                          Inspect generated SQL
                        </summary>
                        <pre className="sql-box mt-2">{m.sql}</pre>
                      </details>
                    )}
                    {m.rows && m.rows.length > 0 && (
                      <div className="mt-3 space-y-3">
                        <DataTable rows={m.rows} />
                        <ResultChart
                          rows={m.rows}
                          chartType={m.chart_type || "table"}
                          xKey={m.chart_x || null}
                          yKey={m.chart_y || null}
                        />
                      </div>
                    )}
                  </div>
                ))}
                {asking && (
                  <p className="text-sm text-[var(--muted)]">
                    Agent investigating the university database…
                  </p>
                )}
              </div>
              <form onSubmit={onSubmit} className="flex gap-2 border-t border-[var(--line)] pt-3">
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask the university intelligence agent…"
                  className="flex-1 rounded-xl border border-[var(--line)] bg-white px-3 py-2.5 outline-none focus:border-[var(--teal)]"
                  disabled={asking}
                />
                <button
                  type="submit"
                  disabled={asking || !question.trim()}
                  className="rounded-xl bg-[var(--teal)] px-4 py-2.5 font-semibold text-white disabled:opacity-50"
                >
                  Ask
                </button>
              </form>
            </div>

            <div className="panel p-4">
              <h3 className="mb-2 font-semibold">Agent activity</h3>
              {!lastAssistant?.activities?.length && (
                <p className="text-sm text-[var(--muted)]">
                  Submit a question to watch plan → validate → execute → analyse.
                </p>
              )}
              {lastAssistant?.activities?.map((a, i) => (
                <div key={i} className="activity-item">
                  <div className="activity-stage">{a.stage}</div>
                  <div className="text-sm leading-snug">{a.detail}</div>
                </div>
              ))}
              {lastAssistant && (
                <p className="mt-3 text-xs text-[var(--muted)]">
                  Execution mode:{" "}
                  {lastAssistant.used_llm ? "LLM-assisted" : "Heuristic planner"}
                </p>
              )}
            </div>
          </div>
        </section>
      )}

      {tab === "history" && (
        <section className="space-y-4">
          <div>
            <h2 className="display text-xl">Query & result exploration</h2>
            <p className="text-[var(--muted)]">
              Session history of questions and the SQL the agent executed.
            </p>
          </div>
          {!queryLog.length && (
            <p className="panel p-4 text-[var(--muted)]">
              No queries yet. Ask something in the workspace tab.
            </p>
          )}
          {[...queryLog].reverse().map((item, i) => (
            <details key={i} className="panel p-4" open={i === 0}>
              <summary className="cursor-pointer font-semibold">
                #{queryLog.length - i} · {item.question}
              </summary>
              <p className="mt-2 text-sm text-[var(--muted)]">
                Rows returned: {item.rows}
              </p>
              <pre className="sql-box mt-2">{item.sql || "—"}</pre>
            </details>
          ))}
          {!!queryLog.length && (
            <button
              className="rounded-xl border border-[var(--line)] bg-white px-4 py-2 text-sm font-semibold"
              onClick={() => {
                setMessages([]);
                setQueryLog([]);
              }}
            >
              Clear session history
            </button>
          )}
        </section>
      )}
    </main>
  );
}
