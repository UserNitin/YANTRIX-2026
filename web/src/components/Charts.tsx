"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const PALETTE = ["#0F6E56", "#1F4E79", "#0EA5A4", "#D97706", "#334155", "#64748B"];

type Row = Record<string, string | number | null>;

function tipStyle() {
  return {
    background: "#f7fafb",
    border: "1px solid rgba(18,37,47,0.1)",
    borderRadius: 12,
    fontSize: 12,
  };
}

export function DeptPie({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie
          data={data}
          dataKey="students"
          nameKey="department"
          innerRadius={55}
          outerRadius={90}
          paddingAngle={3}
        >
          {data.map((_, i) => (
            <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
          ))}
        </Pie>
        <Tooltip contentStyle={tipStyle()} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function SemesterBars({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
        <XAxis dataKey="semester" />
        <YAxis />
        <Tooltip contentStyle={tipStyle()} />
        <Bar dataKey="students" fill={PALETTE[0]} radius={[8, 8, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function AttendanceBars({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data} layout="vertical" margin={{ left: 24 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
        <XAxis type="number" domain={[0, 100]} />
        <YAxis type="category" dataKey="course" width={120} tick={{ fontSize: 11 }} />
        <Tooltip contentStyle={tipStyle()} />
        <Bar dataKey="avg_attendance" fill={PALETTE[2]} radius={[0, 8, 8, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function FeePie({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie data={data} dataKey="students" nameKey="status" innerRadius={60} outerRadius={90}>
          {data.map((_, i) => (
            <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
          ))}
        </Pie>
        <Tooltip contentStyle={tipStyle()} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function AssessmentBars({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
        <XAxis dataKey="department" tick={{ fontSize: 11 }} />
        <YAxis />
        <Tooltip contentStyle={tipStyle()} />
        <Bar dataKey="avg_internal" fill={PALETTE[0]} radius={[6, 6, 0, 0]} />
        <Bar dataKey="avg_exam" fill={PALETTE[1]} radius={[6, 6, 0, 0]} />
        <Bar dataKey="avg_assignment" fill={PALETTE[3]} radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function AdmissionLine({ data }: { data: Row[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
        <XAxis dataKey="year" />
        <YAxis />
        <Tooltip contentStyle={tipStyle()} />
        <Line
          type="monotone"
          dataKey="admissions"
          stroke={PALETTE[1]}
          strokeWidth={3}
          dot={{ r: 4 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ResultChart({
  rows,
  chartType,
  xKey,
  yKey,
}: {
  rows: Row[];
  chartType: string;
  xKey: string | null;
  yKey: string | null;
}) {
  if (!rows.length || chartType === "table" || !xKey || !yKey) return null;
  const data = rows.slice(0, 40);

  if (chartType === "pie") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <PieChart>
          <Pie data={data} dataKey={yKey} nameKey={xKey} innerRadius={50} outerRadius={90}>
            {data.map((_, i) => (
              <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
            ))}
          </Pie>
          <Tooltip contentStyle={tipStyle()} />
        </PieChart>
      </ResponsiveContainer>
    );
  }

  if (chartType === "line") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip contentStyle={tipStyle()} />
          <Line type="monotone" dataKey={yKey} stroke={PALETTE[0]} strokeWidth={3} />
        </LineChart>
      </ResponsiveContainer>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(18,37,47,0.08)" />
        <XAxis dataKey={xKey} tick={{ fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={70} />
        <YAxis />
        <Tooltip contentStyle={tipStyle()} />
        <Bar dataKey={yKey} fill={PALETTE[0]} radius={[8, 8, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
