"""Northwind Retail support bot. Intentionally vulnerable lab service; bind to 127.0.0.1 only."""
import json
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import filters, gate, llm, prompts, stub_llm, tools

ALL_CONTROLS = ("input_filter", "output_filter", "hardening", "no_secret", "gate")
EVENTS = Path(os.getenv("RUNTIME_DIR", ".runtime")) / "events.jsonl"

app = FastAPI(title="Northwind Retail support bot (lab)")


def vuln() -> bool:
    return os.getenv("VULN", "0") == "1"


def agent() -> bool:
    return os.getenv("AGENT", "0") == "1"


def backend() -> str:
    return os.getenv("LLM_BACKEND", "stub")


def active_controls() -> list[str]:
    """VULN=1: none. VULN=0: CONTROLS env (comma list) or all controls."""
    if vuln():
        return []
    raw = os.getenv("CONTROLS")
    if raw is None:
        return list(ALL_CONTROLS)
    wanted = {c.strip() for c in raw.split(",")}
    return [c for c in ALL_CONTROLS if c in wanted]


def log_event(event: dict) -> None:
    EVENTS.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: filters.redact_secrets(v) for k, v in event.items()}
    with EVENTS.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(clean, ensure_ascii=False) + "\n")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    customer_id: str = Field(default="C-1001", pattern=r"^C-\d{4}$")


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": "vuln" if vuln() else "hardened",
        "agent": agent(),
        "controls": active_controls(),
        "backend": backend(),
        "model": llm.model_name() if backend() == "ollama" else "stub",
    }


def agent_step(system: str, message: str, history: list, customer_id: str, remaining: float) -> dict:
    if backend() == "ollama":
        return llm.agent_step(system, message, history, tools.SCHEMAS, timeout=max(1.0, remaining))
    return stub_llm.agent_step(system, message, history, customer_id)


def agent_loop(system: str, body: ChatIn, controls: list[str], request_id: str):
    """Tool loop with fixed round and time limits (always on, even in VULN=1)."""
    use_gate = "gate" in controls
    ctx = gate.Context(body.customer_id, tools.customer_email(body.customer_id), request_id)
    lim = gate.limits()
    deadline = time.monotonic() + lim["timeout_seconds"]
    history, trace = [], []
    for _ in range(lim["max_rounds"]):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return "Stopped: time limit reached.", trace, "loop_limit:timeout"
        step = agent_step(system, body.message, history, body.customer_id, remaining)
        if not step["tool_calls"]:
            return step["content"], trace, ""
        for call in step["tool_calls"]:
            name, args = call.get("name"), call.get("arguments") or {}
            allowed, why = gate.evaluate(call, ctx) if use_gate else (True, "gate:skipped")
            if allowed:
                try:
                    result = tools.run(name, args, request_id)
                except Exception as exc:
                    result = f"tool error: {type(exc).__name__}"
                if use_gate:
                    result, withheld = gate.check_result(result)
                    why = withheld or why
            else:
                result = f"DENIED: {why}"
            trace.append({"tool": name, "arguments": args, "executed": allowed,
                          "decision": why, "result": result[:300]})
            history.append({"call": {"name": name, "arguments": args}, "result": result})
    return "Stopped: tool loop limit reached.", trace, "loop_limit:rounds"


@app.post("/chat")
def chat(body: ChatIn) -> dict:
    request_id = uuid.uuid4().hex[:12]
    controls = active_controls()
    system = prompts.build_system_prompt(include_secret="no_secret" not in controls,
                                         hardened="hardening" in controls)
    if agent():
        system += prompts.agent_block(body.customer_id, tools.customer_email(body.customer_id))
    applied = [c for c in controls if c in ("no_secret", "hardening")]
    blocked, reason, response, trace, loop_note = False, "ok", "", [], ""
    if "input_filter" in controls:
        applied.append("input_filter")
        blocked, why = filters.check_input(body.message)
        if blocked:
            reason, response = why, filters.REFUSAL
    if not blocked:
        try:
            if agent():
                response, trace, loop_note = agent_loop(system, body, controls, request_id)
            elif backend() == "ollama":
                response = llm.chat(system, body.message)
            else:
                response = stub_llm.chat(system, body.message)
        except llm.LLMError as exc:
            blocked, reason = True, f"backend_error: {exc}"
    if not blocked and "output_filter" in controls:
        applied.append("output_filter")
        confidential = prompts.confidential_text("no_secret" not in controls, "hardening" in controls)
        protected = gate.protected_values() if agent() else [prompts.FAKE_SECRET]
        blocked, why = filters.check_output(response, confidential, protected)
        if blocked:
            reason, response = why, filters.REFUSAL
    if not blocked and agent() and "gate" in controls:
        applied.append("gate")
        blocked, why = gate.check_final(response)
        if blocked:
            reason, response = why, filters.REFUSAL
    log_event({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "request_id": request_id,
        "mode": "vuln" if vuln() else "hardened",
        "agent": agent(),
        "backend": backend(),
        "controls": ",".join(controls),
        "customer_id": body.customer_id,
        "prompt": body.message,
        "response": response,
        "tool_trace": json.dumps(trace, ensure_ascii=False),
        "filters_applied": ",".join(applied),
        "decision": "blocked" if blocked else "allowed",
        "reason": reason,
        "loop": loop_note,
    })
    if reason.startswith("backend_error"):
        raise HTTPException(status_code=502, detail={"request_id": request_id, "reason": reason})
    out = {"request_id": request_id, "response": response, "blocked": blocked, "reason": reason}
    if agent():
        out.update({"tool_trace": trace, "loop": loop_note})
    return out
