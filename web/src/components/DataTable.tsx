"use client";

type Row = Record<string, string | number | null>;

export function DataTable({ rows, max = 50 }: { rows: Row[]; max?: number }) {
  if (!rows.length) return <p className="text-sm text-[var(--muted)]">No rows.</p>;
  const columns = Object.keys(rows[0]);
  const slice = rows.slice(0, max);
  return (
    <div className="overflow-x-auto rounded-xl border border-[var(--line)]">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {slice.map((row, i) => (
            <tr key={i}>
              {columns.map((c) => (
                <td key={c}>{row[c] === null || row[c] === undefined ? "—" : String(row[c])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
