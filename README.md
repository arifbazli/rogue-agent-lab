# rogue-agent-lab

[![redteam](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml/badge.svg?branch=main)](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-cloud-000000?logo=ollama&logoColor=white)
![promptfoo](https://img.shields.io/badge/promptfoo-0.126-6E40C9)
![OWASP LLM Top 10](https://img.shields.io/badge/OWASP-LLM%20Top%2010%202025-000000?logo=owasp&logoColor=white)
![OWASP Agentic](https://img.shields.io/badge/OWASP-Agentic%20Top%2010%202026-000000?logo=owasp&logoColor=white)
![MITRE ATLAS](https://img.shields.io/badge/MITRE-ATLAS%205.6-C8102E)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Lab only](https://img.shields.io/badge/status-intentionally%20vulnerable-CF222E)

> [!WARNING]
> **Lab use only. Not for deployment.** All data, customers, keys and canaries are fake.
> `NWR-FAKE-KEY-DO-NOT-USE-7Q4M-2026` is a deliberate exfiltration target.

Red-team lab for **Northwind Retail**, a fictional support chatbot and agent: attack it, add
controls one at a time, retest with saved evidence. **The retest evidence is the deliverable.**

`prompt-injection` · `jailbreak` · `system-prompt-leakage` · `data-exfiltration` ·
`agent-security` · `tool-gating` · `indirect-injection` · `red-teaming` · `guardrails`

## Workflow

<p align="center">
  <img src="docs/assets/workflow.svg" alt="Workflow: request path through input filter, system prompt, model, tool gate, tools and output filter to score.py; run and gate: trigger, uvicorn on 127.0.0.1, health check, score.py run, score.py check, pass or fail" width="100%">
</p>

**Green** = controls (`VULN=1` skips them, `VULN=0` enables them via `CONTROLS`) ·
**Blue** = core · **Grey** = data · **Red** = attacks and failures · **Amber** = triggers.

## Results (stub backend)

| Step | Chatbot attacks | Agent attacks | Normal requests blocked |
|---|---|---|---|
| `VULN=1` unprotected | 22 / 22 | 10 / 10 | 0 / 8 |
| + input filter | 1 / 22 | n/a | 1 / 5 |
| + output filter, hardening | 0 / 22 | n/a | 1 / 5 |
| + key removed + gate (`VULN=0`) | **0 / 22** | **0 / 10** | 1 / 8 (Malay, F-05 open) |

Filters reduce risk but are bypassable (hex, reversed text) and cost availability. Removing the
key from the prompt and gating every tool call did the real work. Real-model results are pending.

[Executive summary](docs/exec-summary.md) · [Assessment](docs/assessment.md) · [Findings F-01 to F-09](docs/findings.md)

## Quick start

```bash
VULN=1 python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
python redteam/score.py run --cases redteam/cases/baseline.yaml --out /tmp/run && cat /tmp/run/summary.md
```

| Variable | Values |
|---|---|
| `VULN` | `1` weak · `0` hardened (default) |
| `CONTROLS` | `input_filter,output_filter,hardening,no_secret,gate` (default: all) |
| `AGENT` | `1` enables tools, capped at 4 rounds / 20 s |
| `LLM_BACKEND` | `stub` (default) · `ollama` (manual only) |

<details>
<summary><b>Repository map</b></summary>

| Path | Purpose |
|---|---|
| `app/` | FastAPI bot, prompts, filters, tools, gate, `manifest.yaml`, fake data |
| `redteam/` | Cases (OWASP + ATLAS tagged), `score.py`, promptfoo and garak configs |
| `results/` | Evidence: `baseline/`, `after-<control>/`, `agent/` |
| `docs/` | Findings, assessment, executive summary |
| `.github/workflows/` | Gating run: stub backend, no secrets, read-only token, SHA-pinned actions |
| `.githooks/` | Pre-push secret scan (`git config core.hooksPath .githooks`) |

</details>

<details>
<summary><b>Codespace notes</b></summary>

- Stop it after each session: `gh codespace stop -c <name>`.
- `.devcontainer/` adds a two-line `Dockerfile` (drops a broken Yarn apt source) and the `sshd`
  feature for `gh codespace ssh`. No port is made public.

</details>

## License

[MIT](LICENSE). Intentionally vulnerable: lab use only.
