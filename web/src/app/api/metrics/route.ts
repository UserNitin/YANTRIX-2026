import { NextResponse } from "next/server";
import { dashboardPayload } from "@/lib/analytics";
import { isLlmConfigured, providerName } from "@/lib/llm";

export const runtime = "nodejs";

export async function GET() {
  try {
    const data = await dashboardPayload();
    return NextResponse.json({
      ...data,
      llm: { configured: isLlmConfigured(), provider: providerName() },
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
