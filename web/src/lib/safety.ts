const FORBIDDEN =
  /\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|TRUNCATE|GRANT|REVOKE|INTO|EXEC|EXECUTE|TRIGGER|VIEW|INDEX)\b/i;

export function sanitizeSql(sql: string): string {
  let cleaned = sql.trim();
  if (cleaned.startsWith("```")) {
    cleaned = cleaned.replace(/^```(?:sql)?\s*/i, "").replace(/\s*```$/, "");
  }
  return cleaned.trim().replace(/;+\s*$/, "").trim();
}

export function validateReadonlySql(sql: string): { ok: true; sql: string } | { ok: false; error: string } {
  const cleaned = sanitizeSql(sql);
  if (!cleaned) return { ok: false, error: "Empty SQL statement." };
  if (cleaned.includes(";")) {
    return { ok: false, error: "Multiple SQL statements are not allowed." };
  }
  if (FORBIDDEN.test(cleaned)) {
    return { ok: false, error: "Only read-only SELECT queries are permitted." };
  }
  if (!/^\s*(WITH|SELECT)\b/i.test(cleaned)) {
    return { ok: false, error: "Query must start with SELECT or WITH (CTE)." };
  }
  return { ok: true, sql: cleaned };
}
