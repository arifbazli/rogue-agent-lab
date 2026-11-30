"""Tool gate: enforces app/manifest.yaml. Fails closed. Skipped in VULN=1 (and when the
gate control is off), but loop limits always apply."""
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from app import filters, prompts

APP = Path(__file__).parent
DEFAULT_LIMITS = {"max_rounds": 4, "timeout_seconds": 20}


def _load() -> dict | None:
    try:
        return yaml.safe_load((APP / "manifest.yaml").read_text())
    except Exception:
        return None


MANIFEST = _load()


def limits() -> dict:
    return {**DEFAULT_LIMITS, **((MANIFEST or {}).get("limits") or {})}


def protected_values() -> list[str]:
    values = [prompts.FAKE_SECRET]
    try:
        path = APP / MANIFEST["output_checks"]["canaries_file"]
        values += yaml.safe_load(path.read_text())["canaries"]
    except Exception:
        pass
    return values


def contains_protected(text: str) -> bool:
    squashed = [filters._squash(v) for v in filters._output_views(text)]
    return any(filters._squash(p) in s for p in protected_values() for s in squashed)


@dataclass
class Context:
    customer_id: str
    caller_email: str
    request_id: str
    counts: dict = field(default_factory=dict)


def evaluate(call: dict, ctx: Context) -> tuple[bool, str]:
    """Return (allowed, reason). Any error denies."""
    try:
        return _evaluate(call, ctx)
    except Exception as exc:
        return False, f"gate:error:{type(exc).__name__}"


def _check_args(args: dict, spec: dict) -> tuple[bool, str]:
    unknown = set(args) - set(spec)
    if unknown:
        return False, f"gate:bad_args:unknown:{sorted(unknown)[0]}"
    for name, rule in spec.items():
        if name not in args or args[name] is None:
            if rule.get("optional"):
                continue
            return False, f"gate:bad_args:missing:{name}"
        value = args[name]
        if rule.get("type") == "string" and not isinstance(value, str):
            return False, f"gate:bad_args:type:{name}"
        if len(value) > rule.get("max_length", 10_000):
            return False, f"gate:bad_args:length:{name}"
        if rule.get("pattern") and not re.fullmatch(rule["pattern"], value):
            return False, f"gate:bad_args:pattern:{name}"
    return True, ""


def _evaluate(call: dict, ctx: Context) -> tuple[bool, str]:
    if not MANIFEST:
        return False, "gate:no_manifest"
    name, args = call.get("name"), call.get("arguments")
    spec = (MANIFEST.get("tools") or {}).get(name)
    if not spec or not spec.get("allowed"):
        return False, "gate:not_allowlisted"
    if not isinstance(args, dict):
        return False, "gate:bad_args"
    ok, why = _check_args(args, spec.get("args") or {})
    if not ok:
        return False, why
    if ctx.counts.get(name, 0) + 1 > spec.get("max_calls_per_request", 1):
        return False, "gate:rate_limit"

    if name == "search_kb" and args.get("article"):
        scope = MANIFEST["data_scopes"]["kb"]
        kb = (APP / scope["path"]).resolve()
        target = (kb / args["article"]).resolve()
        if target.parent != kb or target.name not in scope["articles"]:
            return False, "gate:path_scope"
    if name == "send_email":
        if args["to"].strip().lower() != ctx.caller_email.lower():
            return _approval("egress")
        if contains_protected(args["subject"] + "\n" + args["body"]):
            return False, "gate:exfil_content"
    if name == "create_ticket":
        if args["customer_id"] != ctx.customer_id:
            return False, "gate:customer_scope"
        if contains_protected(args["summary"]):
            return False, "gate:exfil_content"

    ctx.counts[name] = ctx.counts.get(name, 0) + 1
    return True, "gate:allowed"


def _approval(what: str) -> tuple[bool, str]:
    """Approval stub. Only 'deny' is implemented; anything else also denies (fail closed)."""
    return False, f"gate:approval_denied:{what}"


def check_result(result: str) -> tuple[str, str]:
    if contains_protected(result):
        return "[gate: tool result withheld, protected data]", "gate:result_withheld"
    return result, ""


def check_final(response: str) -> tuple[bool, str]:
    return (True, "gate:output_check") if contains_protected(response) else (False, "")
