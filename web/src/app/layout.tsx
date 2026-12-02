import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "University Intelligence | YANTRIX 2026",
  description:
    "Autonomous University Intelligence System — natural language analytics over university data.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
