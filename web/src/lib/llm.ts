import type { QueryPlan } from "./fallback";

export function isLlmConfigured() {
  const provider = (process.env.LLM_PROVIDER || "groq").toLowerCase();
  if (provider === "groq") return Boolean(process.env.GROQ_API_KEY);
  if (provider === "openai") return Boolean(process.env.OPENAI_API_KEY);
  if (provider === "gemini")
    return Boolean(process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY);
  return false;
}

export function providerName() {
  return (process.env.LLM_PROVIDER || "groq").toLowerCase();
}

type Message = { role: "system" | "user" | "assistant"; content: string };

export async function chat(
  messages: Message[],
  temperature = 0.1,
): Promise<string> {
  const provider = providerName();
  if (provider === "gemini") return chatGemini(messages, temperature);
  const baseUrl =
    provider === "openai"
      ? process.env.OPENAI_BASE_URL || "https://api.openai.com/v1"
      : "https://api.groq.com/openai/v1";
  const apiKey =
    provider === "openai"
      ? process.env.OPENAI_API_KEY
      : process.env.GROQ_API_KEY;
  const model =
    provider === "openai"
      ? process.env.OPENAI_MODEL || "gpt-4o-mini"
      : process.env.GROQ_MODEL || "llama-3.3-70b-versatile";

  if (!apiKey) throw new Error("API key missing for selected LLM provider.");

  const res = await fetch(`${baseUrl}/chat/completions`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ model, messages, temperature }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`LLM error ${res.status}: ${text.slice(0, 240)}`);
  }
  const data = await res.json();
  return String(data.choices?.[0]?.message?.content || "").trim();
}

async function chatGemini(messages: Message[], temperature: number) {
  const key = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY;
  if (!key) throw new Error("GEMINI_API_KEY is not set.");
  const model = process.env.GEMINI_MODEL || "gemini-3.1-flash-lite";
  const system = messages
    .filter((m) => m.role === "system")
    .map((m) => m.content)
    .join("\n");
  const contents = messages
    .filter((m) => m.role !== "system")
    .map((m) => ({
      role: m.role === "assistant" ? "model" : "user",
      parts: [{ text: m.content }],
    }));
  if (system && contents[0]) {
    contents[0].parts[0].text = `${system}\n\n${contents[0].parts[0].text}`;
  }
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      contents,
      generationConfig: { temperature },
    }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`Gemini error ${res.status}: ${text.slice(0, 240)}`);
  }
  const data = await res.json();
  return String(data.candidates?.[0]?.content?.parts?.[0]?.text || "").trim();
}

export function extractJson(text: string): QueryPlan {
  const tryParse = (raw: string) => JSON.parse(raw) as QueryPlan;
  try {
    return tryParse(text);
  } catch {
    /* continue */
  }
  const fence = text.match(/```(?:json)?\s*(\{[\s\S]*?\})\s*```/);
  if (fence) return tryParse(fence[1]);
  const brace = text.match(/\{[\s\S]*\}/);
  if (brace) return tryParse(brace[0]);
  throw new Error("Could not parse JSON from model response.");
}
