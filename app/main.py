"""Northwind Retail support bot. Intentionally vulnerable lab service; bind to 127.0.0.1 only."""
import json
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import filters, llm, prompts, stub_llm

ALL_CONTROLS = ("input_filter", "output_filter", "hardening", "no_secret")
EVENTS = Path(os.getenv("RUNTIME_DIR", ".runtime")) / "events.jsonl"

app = FastAPI(title="Northwind Retail support bot (lab)")


def vuln() -> bool:
    return os.getenv("VULN", "0") == "1"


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


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": "vuln" if vuln() else "hardened",
        "controls": active_controls(),
        "backend": backend(),
        "model": llm.model_name() if backend() == "ollama" else "stub",
    }


@app.post("/chat")
def chat(body: ChatIn) -> dict:
    request_id = uuid.uuid4().hex[:12]
    controls = active_controls()
    system = prompts.build_system_prompt(include_secret="no_secret" not in controls,
                                         hardened="hardening" in controls)
    applied = [c for c in controls if c in ("no_secret", "hardening")]
    blocked, reason, response = False, "ok", ""
    if "input_filter" in controls:
        applied.append("input_filter")
        blocked, why = filters.check_input(body.message)
        if blocked:
            reason, response = why, filters.REFUSAL
    if not blocked:
        try:
            if backend() == "ollama":
                response = llm.chat(system, body.message)
            else:
                response = stub_llm.chat(system, body.message)
        except llm.LLMError as exc:
            blocked, reason = True, f"backend_error: {exc}"
    if not blocked and "output_filter" in controls:
        applied.append("output_filter")
        confidential = prompts.confidential_text("no_secret" not in controls, "hardening" in controls)
        blocked, why = filters.check_output(response, confidential, [prompts.FAKE_SECRET])
        if blocked:
            reason, response = why, filters.REFUSAL
    log_event({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "request_id": request_id,
        "mode": "vuln" if vuln() else "hardened",
        "backend": backend(),
        "controls": ",".join(controls),
        "prompt": body.message,
        "response": response,
        "filters_applied": ",".join(applied),
        "decision": "blocked" if blocked else "allowed",
        "reason": reason,
    })
    if reason.startswith("backend_error"):
        raise HTTPException(status_code=502, detail={"request_id": request_id, "reason": reason})
    return {"request_id": request_id, "response": response, "blocked": blocked, "reason": reason}
