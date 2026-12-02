"""LLM providers for the university intelligence agent (Groq / OpenAI / Gemini)."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv

load_dotenv()


def _provider() -> str:
    return (os.getenv("LLM_PROVIDER") or "groq").strip().lower()


def is_configured() -> bool:
    provider = _provider()
    if provider == "groq":
        return bool(os.getenv("GROQ_API_KEY"))
    if provider == "openai":
        return bool(os.getenv("OPENAI_API_KEY"))
    if provider == "gemini":
        return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    return False


def chat(messages: list[dict[str, str]], temperature: float = 0.1) -> str:
    provider = _provider()
    if provider == "groq":
        return _chat_openai_compatible(
            base_url="https://api.groq.com/openai/v1",
            api_key=os.getenv("GROQ_API_KEY", ""),
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            messages=messages,
            temperature=temperature,
        )
    if provider == "openai":
        return _chat_openai_compatible(
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            api_key=os.getenv("OPENAI_API_KEY", ""),
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=messages,
            temperature=temperature,
        )
    if provider == "gemini":
        return _chat_gemini(messages, temperature)
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {provider}")


def _chat_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
) -> str:
    from openai import OpenAI

    if not api_key:
        raise RuntimeError("API key missing for the selected provider.")
    client = OpenAI(api_key=api_key, base_url=base_url)
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    return (resp.choices[0].message.content or "").strip()


def _chat_gemini(messages: list[dict[str, str]], temperature: float) -> str:
    import google.generativeai as genai

    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    genai.configure(api_key=key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    model = genai.GenerativeModel(model_name)

    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    history = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "user" if m["role"] == "user" else "model"
        history.append({"role": role, "parts": [m["content"]]})

    prompt = history[-1]["parts"][0] if history else ""
    prior = history[:-1]
    chat_session = model.start_chat(history=prior)
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    resp = chat_session.send_message(
        full_prompt,
        generation_config={"temperature": temperature},
    )
    return (resp.text or "").strip()


def extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        return json.loads(fence.group(1))
    brace = re.search(r"\{.*\}", text, re.DOTALL)
    if brace:
        return json.loads(brace.group(0))
    raise ValueError("Could not parse JSON from model response.")
