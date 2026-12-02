import fs from "fs";
import path from "path";
import initSqlJs, { type Database, type SqlValue } from "sql.js";

export type Row = Record<string, string | number | null>;

let dbPromise: Promise<Database> | null = null;

function dbPath(): string {
  return path.join(process.cwd(), "data", "university_intelligence.db");
}

async function getDb(): Promise<Database> {
  if (!dbPromise) {
    dbPromise = (async () => {
      const SQL = await initSqlJs({
        locateFile: (file) =>
          path.join(process.cwd(), "node_modules", "sql.js", "dist", file),
      });
      const file = dbPath();
      if (!fs.existsSync(file)) {
        throw new Error(`Database not found at ${file}`);
      }
      const buffer = fs.readFileSync(file);
      return new SQL.Database(new Uint8Array(buffer));
    })();
  }
  return dbPromise;
}

export async function runQuery(sql: string): Promise<Row[]> {
  const db = await getDb();
  let result;
  try {
    result = db.exec(sql);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    throw new Error(`SQL execution failed: ${message}`);
  }
  if (!result.length) return [];
  const { columns, values } = result[0];
  return values.map((row) => {
    const obj: Row = {};
    columns.forEach((col, i) => {
      const v = row[i] as SqlValue;
      obj[col] = v === undefined ? null : (v as string | number | null);
    });
    return obj;
  });
}

export async function getSchemaText(): Promise<string> {
  const tables = await runQuery(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",
  );
  const lines: string[] = [];
  for (const t of tables) {
    const name = String(t.name);
    const cols = await runQuery(`PRAGMA table_info([${name}])`);
    const colBits = cols
      .map(
        (c) =>
          `${c.name} ${c.type}${Number(c.pk) === 1 ? " PRIMARY KEY" : ""}`,
      )
      .join(", ");
    const countRows = await runQuery(`SELECT COUNT(*) AS n FROM [${name}]`);
    lines.push(`TABLE ${name} (${countRows[0]?.n ?? 0} rows): ${colBits}`);
  }
  lines.push(
    "\nRelationships:\n" +
      "- students.student_id -> enrollments, attendance, assessments, fee_payments\n" +
      "- courses.course_id -> enrollments, attendance, assessments\n" +
      "- attendance % = 100.0 * classes_attended / total_classes\n" +
      "- total assessment score = internal_marks + exam_marks + assignment_score\n" +
      "- fee outstanding = total_fees - amount_paid; payment_status in ('Paid','Partial')",
  );
  return lines.join("\n");
}
