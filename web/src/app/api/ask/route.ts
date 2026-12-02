import { NextResponse } from "next/server";
import { askAgent } from "@/lib/agent";

export const runtime = "nodejs";
export const maxDuration = 30;

type Body = {
  question?: string;
  history?: { role: "user" | "assistant"; content: string }[];
};

export async function POST(req: Request) {
  try {
    const body = (await req.json()) as Body;
    const question = (body.question || "").trim();
    if (!question) {
      return NextResponse.json({ error: "Question is required." }, { status: 400 });
    }
    if (question.length > 2000) {
      return NextResponse.json({ error: "Question is too long." }, { status: 400 });
    }
    const result = await askAgent(question, body.history || []);
    return NextResponse.json(result);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
