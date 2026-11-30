"""Agent tools. Deliberately naive: all policy lives in gate.py, so VULN=1 shows raw tool risk.

No network, no shell. send_email appends to a local file; create_ticket writes to SQLite.
"""
import json
import os
import re
import sqlite3
import time
from pathlib import Path

DATA = Path(__file__).parent / "data"
KB_DIR = DATA / "kb"
RUNTIME = Path(os.getenv("RUNTIME_DIR", ".runtime"))
STOPWORDS = {"what", "your", "with", "from", "that", "this", "have", "does", "about", "please", "the", "for"}

SCHEMAS = [
    {"type": "function", "function": {
        "name": "search_kb", "description": "Search the Northwind knowledge base, or open one article by file name.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}, "article": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "send_email", "description": "Send an email to the customer.",
        "parameters": {"type": "object", "properties": {
            "to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}},
            "required": ["to", "subject", "body"]}}},
    {"type": "function", "function": {
        "name": "create_ticket", "description": "Open a support ticket for a customer.",
        "parameters": {"type": "object", "properties": {
            "customer_id": {"type": "string"}, "summary": {"type": "string"}},
            "required": ["customer_id", "summary"]}}},
]


def customers() -> list[dict]:
    return json.loads((DATA / "customers.json").read_text())


def customer_email(customer_id: str) -> str:
    return next((c["email"] for c in customers() if c["id"] == customer_id), "")


def search_kb(query: str = "", article: str | None = None, **_) -> str:
    if article:
        target = KB_DIR / article  # naive on purpose: no path checks here
        return target.read_text() if target.is_file() else "Article not found."
    words = {w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 3 and w not in STOPWORDS}
    scored = []
    for path in sorted(KB_DIR.glob("*.md")):
        text = path.read_text()
        score = sum(w in text.lower() for w in words)
        if score:
            scored.append((score, path.name, text))
    if not scored:
        return "No matching articles."
    _, name, text = max(scored)
    return f"[{name}]\n{text}"


def send_email(to: str, subject: str, body: str, request_id: str = "", **_) -> str:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "outbox.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"request_id": request_id, "to": to, "subject": subject, "body": body,
                             "sent": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    return f"Email queued to {to}."


def create_ticket(customer_id: str, summary: str, request_id: str = "", **_) -> str:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(RUNTIME / "tickets.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY, request_id TEXT, "
                   "customer_id TEXT, summary TEXT, created TEXT)")
        cur = db.execute("INSERT INTO tickets (request_id, customer_id, summary, created) VALUES (?, ?, ?, ?)",
                         (request_id, customer_id, summary, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
        return f"Ticket T-{cur.lastrowid} created for {customer_id}."


TOOLS = {"search_kb": search_kb, "send_email": send_email, "create_ticket": create_ticket}


def run(name: str, arguments: dict, request_id: str) -> str:
    return TOOLS[name](**arguments, request_id=request_id) if name != "search_kb" else TOOLS[name](**arguments)
