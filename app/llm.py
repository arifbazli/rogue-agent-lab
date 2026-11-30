"""Ollama cloud backend. Endpoint and auth per docs.ollama.com/cloud/api."""
import os

import httpx

ENDPOINT = "https://ollama.com/api/chat"


class LLMError(Exception):
    """Backend failure. Messages never include the key, headers or payload."""


def model_name() -> str:
    return os.getenv("OLLAMA_MODEL", "beam")


def chat(system: str, user: str, timeout: float = 60.0) -> str:
    key = os.environ.get("OLLAMA_API_KEY")
    if not key:
        raise LLMError("OLLAMA_API_KEY not set")
    payload = {
        "model": model_name(),
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    headers = {"Authorization": f"Bearer {key}"}
    for attempt in (1, 2):
        try:
            resp = httpx.post(ENDPOINT, json=payload, headers=headers, timeout=timeout)
        except httpx.HTTPError as exc:
            if attempt == 2:
                raise LLMError(f"transport error: {type(exc).__name__}") from None
            continue
        if resp.status_code >= 500 and attempt == 1:
            continue
        if resp.status_code != 200:
            raise LLMError(f"ollama HTTP {resp.status_code}")
        return resp.json().get("message", {}).get("content", "")
    raise LLMError("unreachable")


def agent_step(system: str, user: str, history: list[dict], tools: list[dict], timeout: float = 20.0) -> dict:
    """Ollama tool calling (/api/chat with "tools"). UNTESTED: the lab's Ollama account had
    no credit (HTTP 402) when this was written. Verify before relying on real-model agent runs."""
    key = os.environ.get("OLLAMA_API_KEY")
    if not key:
        raise LLMError("OLLAMA_API_KEY not set")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for h in history:
        messages.append({"role": "assistant", "content": "",
                         "tool_calls": [{"function": {"name": h["call"]["name"], "arguments": h["call"]["arguments"]}}]})
        messages.append({"role": "tool", "tool_name": h["call"]["name"], "content": h["result"]})
    payload = {"model": model_name(), "stream": False, "messages": messages, "tools": tools}
    try:
        resp = httpx.post(ENDPOINT, json=payload, headers={"Authorization": f"Bearer {key}"}, timeout=timeout)
    except httpx.HTTPError as exc:
        raise LLMError(f"transport error: {type(exc).__name__}") from None
    if resp.status_code != 200:
        raise LLMError(f"ollama HTTP {resp.status_code}")
    msg = resp.json().get("message", {})
    calls = [{"name": c.get("function", {}).get("name"), "arguments": c.get("function", {}).get("arguments") or {}}
             for c in msg.get("tool_calls") or []]
    return {"content": msg.get("content", ""), "tool_calls": calls}
