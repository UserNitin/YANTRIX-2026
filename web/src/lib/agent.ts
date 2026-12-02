import { getSchemaText, runQuery, type Row } from "./db";
import { planFromHeuristics, type QueryPlan } from "./fallback";
import { chat, extractJson, isLlmConfigured } from "./llm";
import { sanitizeSql, validateReadonlySql } from "./safety";

export type Activity = { stage: string; detail: string };
export type AgentResponse = {
  answer: string;
  sql: string | null;
  rows: Row[];
  columns: string[];
  chart_type: QueryPlan["chart_type"];
  chart_x: string | null;
  chart_y: string | null;
  activities: Activity[];
  used_llm: boolean;
  error: string | null;
};

type HistoryItem = { role: "user" | "assistant"; content: string };

const SYSTEM_PLANNER = `You are the planning module of an Autonomous University Intelligence Agent.
Translate natural-language questions about a university SQLite database into ONE read-only SQL query.
Output ONLY valid JSON.
Rules:
- Use ONLY SELECT / WITH. Never mutate data.
- Prefer JOINs when needed. Limit list results to 50 unless asked.
- Attendance % = 100.0 * classes_attended / total_classes
- Total assessment = internal_marks + exam_marks + assignment_score
- Fee outstanding = total_fees - amount_paid
- chart_type: table|bar|line|pie|scatter
JSON schema:
{"intent":"...","sql":"SELECT ...","chart_type":"bar","chart_x":"col|null","chart_y":"col|null","needs_clarification":false,"clarification":null}`;

const SYSTEM_ANALYST = `You analyse SQL results for a university intelligence agent.
Write a clear answer (3-8 sentences, light markdown). Do not invent rows. If empty, say so.`;

function heuristicAnswer(rows: Row[]): string {
  if (!rows.length) {
    return "The query ran successfully but returned no matching records. Try broadening filters or checking IDs like U0001.";
  }
  const columns = Object.keys(rows[0]);
  const lines = [`Found **${rows.length}** result row(s) for your question.`];
  for (const col of columns) {
    const nums = rows
      .map((r) => Number(r[col]))
      .filter((n) => Number.isFinite(n));
    if (nums.length >= Math.max(1, rows.length * 0.6)) {
      const min = Math.min(...nums);
      const max = Math.max(...nums);
      const avg = nums.reduce((a, b) => a + b, 0) / nums.length;
      lines.push(
        `- **${col}**: min=${min.toFixed(2)}, max=${max.toFixed(2)}, avg=${avg.toFixed(2)}`,
      );
      if (lines.length >= 4) break;
    }
  }
  lines.push("See the result table and visualisation for full detail.");
  return lines.join("\n");
}

async function llmPlan(
  question: string,
  schema: string,
  history: HistoryItem[],
): Promise<QueryPlan> {
  const recent = history
    .slice(-4)
    .map((h) => `${h.role}: ${h.content}`)
    .join("\n");
  const raw = await chat([
    { role: "system", content: SYSTEM_PLANNER },
    {
      role: "user",
      content: `Database schema:\n${schema}\n\nRecent conversation:\n${recent}\n\nUser question: ${question}\nReturn the JSON plan now.`,
    },
  ]);
  return extractJson(raw);
}

async function llmRepair(
  question: string,
  schema: string,
  badSql: string,
  error: string,
): Promise<QueryPlan> {
  const raw = await chat([
    { role: "system", content: SYSTEM_PLANNER },
    {
      role: "user",
      content: `Database schema:\n${schema}\n\nUser question: ${question}\nPrevious SQL:\n${badSql}\nError:\n${error}\nFix the SQL. Return JSON plan only.`,
    },
  ]);
  return extractJson(raw);
}

export async function askAgent(
  question: string,
  history: HistoryItem[] = [],
): Promise<AgentResponse> {
  const activities: Activity[] = [];
  const emit = (stage: string, detail: string) =>
    activities.push({ stage, detail });

  emit("understand", `Received request: ${question}`);
  const schema = await getSchemaText();
  emit("schema", "Loaded relational schema and table relationships.");

  let usedLlm = false;
  let plan: QueryPlan;

  if (isLlmConfigured()) {
    emit("plan", "Invoking LLM planner to design database operations…");
    try {
      plan = await llmPlan(question, schema, history);
      usedLlm = true;
      emit("plan", `Intent identified: ${plan.intent}`);
    } catch (err) {
      emit(
        "adapt",
        `LLM planner failed (${err instanceof Error ? err.message : String(err)}); using heuristic planner.`,
      );
      plan = planFromHeuristics(question);
      emit("plan", `Heuristic intent: ${plan.intent}`);
    }
  } else {
    emit("plan", "No LLM API key configured — using autonomous heuristic planner.");
    plan = planFromHeuristics(question);
    emit("plan", `Intent identified: ${plan.intent}`);
  }

  if (plan.needs_clarification) {
    const msg = plan.clarification || "Please clarify your request.";
    emit("clarify", msg);
    return {
      answer: msg,
      sql: null,
      rows: [],
      columns: [],
      chart_type: "table",
      chart_x: null,
      chart_y: null,
      activities,
      used_llm: usedLlm,
      error: null,
    };
  }

  let sql = sanitizeSql(String(plan.sql || ""));
  let validated = validateReadonlySql(sql);
  if (!validated.ok && usedLlm && isLlmConfigured()) {
    emit("adapt", "Attempting SQL repair…");
    try {
      plan = await llmRepair(question, schema, sql, validated.error);
      sql = sanitizeSql(String(plan.sql || ""));
      validated = validateReadonlySql(sql);
    } catch (err) {
      emit("error", err instanceof Error ? err.message : String(err));
    }
  }
  if (!validated.ok) {
    emit("error", validated.error);
    return {
      answer: `Could not produce a safe query: ${validated.error}`,
      sql: null,
      rows: [],
      columns: [],
      chart_type: "table",
      chart_x: null,
      chart_y: null,
      activities,
      used_llm: usedLlm,
      error: validated.error,
    };
  }

  sql = validated.sql;
  emit("validate", "SQL validated as read-only SELECT.");
  emit("execute", "Executing query against university_intelligence.db…");

  let rows: Row[] = [];
  try {
    rows = await runQuery(sql);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    emit("error", message);
    if (usedLlm && isLlmConfigured()) {
      emit("adapt", "Retrying with repaired SQL…");
      try {
        plan = await llmRepair(question, schema, sql, message);
        const again = validateReadonlySql(sanitizeSql(String(plan.sql || "")));
        if (!again.ok) throw new Error(again.error);
        sql = again.sql;
        emit("execute", "Re-executing repaired query…");
        rows = await runQuery(sql);
      } catch (err2) {
        const msg2 = err2 instanceof Error ? err2.message : String(err2);
        emit("error", msg2);
        return {
          answer: `Database error: ${msg2}`,
          sql,
          rows: [],
          columns: [],
          chart_type: "table",
          chart_x: null,
          chart_y: null,
          activities,
          used_llm: usedLlm,
          error: msg2,
        };
      }
    } else {
      return {
        answer: `Database error: ${message}`,
        sql,
        rows: [],
        columns: [],
        chart_type: "table",
        chart_x: null,
        chart_y: null,
        activities,
        used_llm: usedLlm,
        error: message,
      };
    }
  }

  const columns = rows[0] ? Object.keys(rows[0]) : [];
  emit("retrieve", `Retrieved ${rows.length} row(s), ${columns.length} column(s).`);
  emit("analyse", "Evaluating results and composing insights…");

  let chartX = plan.chart_x && columns.includes(plan.chart_x) ? plan.chart_x : columns[0] || null;
  let chartY = plan.chart_y && columns.includes(plan.chart_y) ? plan.chart_y : null;
  if (!chartY) {
    chartY =
      columns.find((c) => rows.some((r) => typeof r[c] === "number")) || null;
  }

  let answer = heuristicAnswer(rows);
  if (usedLlm && isLlmConfigured() && rows.length) {
    try {
      answer = await chat(
        [
          { role: "system", content: SYSTEM_ANALYST },
          {
            role: "user",
            content: JSON.stringify({
              question,
              sql,
              summary: { row_count: rows.length, columns },
              preview_rows: rows.slice(0, 20),
            }),
          },
        ],
        0.2,
      );
    } catch {
      /* keep heuristic */
    }
  }

  emit("respond", "Response ready with supporting query results.");
  return {
    answer,
    sql,
    rows,
    columns,
    chart_type: rows.length ? plan.chart_type || "table" : "table",
    chart_x: chartX,
    chart_y: chartY,
    activities,
    used_llm: usedLlm,
    error: null,
  };
}
