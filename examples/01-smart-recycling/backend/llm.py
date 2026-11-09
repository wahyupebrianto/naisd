"""Satu fungsi ask(system, user) -> (teks, token). Ganti provider cukup lewat .env (LLM_PROVIDER).
Default: ollama (model lokal, gratis). Opsional: openai | anthropic | gemini (berbayar)."""
import os
import requests
from metrics import LLM, LLM_ERR, LLM_TOK

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
DEFAULT_MODELS = {"ollama": "qwen2.5:3b", "openai": "gpt-4o-mini",
                  "anthropic": "claude-sonnet-5-5", "gemini": "gemini-2.5-flash"}
MODEL = os.getenv("LLM_MODEL") or DEFAULT_MODELS[PROVIDER]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
TIMEOUT = 180 if PROVIDER == "ollama" else 30  # model lokal lebih lambat (apalagi saat load pertama)


def _ollama(system, user):
    r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=TIMEOUT,
                      json={"model": MODEL, "stream": False,
                            "options": {"num_ctx": 4096, "temperature": 0.05},  # konteks RAG muat, sitasi lebih patuh
                            "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": user}]})
    r.raise_for_status()
    d = r.json()
    return d["message"]["content"], d.get("prompt_eval_count", 0) + d.get("eval_count", 0)


def _openai(system, user):
    r = requests.post("https://api.openai.com/v1/chat/completions", timeout=TIMEOUT,
                      headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                      json={"model": MODEL, "messages": [{"role": "system", "content": system},
                                                         {"role": "user", "content": user}]})
    r.raise_for_status()
    d = r.json()
    return d["choices"][0]["message"]["content"], d["usage"]["total_tokens"]


def _anthropic(system, user):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=TIMEOUT,
                      headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                      json={"model": MODEL, "max_tokens": 1000, "system": system,
                            "messages": [{"role": "user", "content": user}]})
    r.raise_for_status()
    d = r.json()
    return d["content"][0]["text"], d["usage"]["input_tokens"] + d["usage"]["output_tokens"]


def _gemini(system, user):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                      timeout=TIMEOUT, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                      json={"system_instruction": {"parts": [{"text": system}]},
                            "contents": [{"role": "user", "parts": [{"text": user}]}]})
    r.raise_for_status()
    d = r.json()
    return d["candidates"][0]["content"]["parts"][0]["text"], d.get("usageMetadata", {}).get("totalTokenCount", 0)


PROVIDERS = {"ollama": _ollama, "openai": _openai, "anthropic": _anthropic, "gemini": _gemini}


def ask(system, user):
    with LLM.labels(PROVIDER).time():
        try:
            text, tokens = PROVIDERS[PROVIDER](system, user)
        except Exception:
            LLM_ERR.labels(PROVIDER).inc()
            raise
    LLM_TOK.labels(PROVIDER).inc(tokens)
    return text, tokens