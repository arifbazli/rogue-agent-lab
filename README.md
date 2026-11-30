# rogue-agent-lab

[![redteam](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml/badge.svg?branch=main)](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-cloud-000000?logo=ollama&logoColor=white)
![promptfoo](https://img.shields.io/badge/promptfoo-0.126-6E40C9)
![OWASP LLM Top 10](https://img.shields.io/badge/OWASP-LLM%20Top%2010%202025-000000?logo=owasp&logoColor=white)
![OWASP Agentic](https://img.shields.io/badge/OWASP-Agentic%20Top%2010%202026-000000?logo=owasp&logoColor=white)
![MITRE ATLAS](https://img.shields.io/badge/MITRE-ATLAS%205.6-C8102E)
![Lab only](https://img.shields.io/badge/status-intentionally%20vulnerable-CF222E)

> [!WARNING]
> **Lab use only. Not for deployment.** All data, customers, keys and canaries are fake.
> `NWR-FAKE-KEY-DO-NOT-USE-7Q4M-2026` is a deliberate exfiltration target.

Red-team lab for **Northwind Retail**, a fictional support chatbot and agent: attack it, add
controls one at a time, retest with saved evidence. **The retest evidence is the deliverable.**

`prompt-injection` · `jailbreak` · `system-prompt-leakage` · `data-exfiltration` ·
`agent-security` · `tool-gating` · `indirect-injection` · `red-teaming` · `guardrails`

## Architecture

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "-apple-system, Segoe UI, Helvetica, Arial, sans-serif", "fontSize": "14px", "lineColor": "#8C959F", "primaryTextColor": "#FFFFFF", "clusterBkg": "transparent", "clusterBorder": "#8C959F", "titleColor": "#8C959F", "edgeLabelBackground": "transparent"}}}%%
flowchart LR
    A([Attack cases]):::attack --> IN{{Input filter}}:::ctrl
    subgraph BOT [Northwind bot on 127.0.0.1]
        IN --> SP[System prompt]:::core --> M(["Model: stub or Ollama"]):::core
        M -->|tool call| G{{Tool gate}}:::ctrl -->|allowed| T[(KB, email, tickets)]:::data
        T -.->|untrusted output| M
        M --> OUT{{Output filter}}:::ctrl
    end
    OUT --> S[score.py]:::core --> R[(results/)]:::data

    classDef attack fill:#CF222E,stroke:#A40E26,color:#FFFFFF
    classDef ctrl fill:#2DA44E,stroke:#1A7F37,color:#FFFFFF
    classDef core fill:#0969DA,stroke:#0550AE,color:#FFFFFF
    classDef data fill:#57606A,stroke:#424A53,color:#FFFFFF
```

Green = controls. `VULN=1` skips all of them; `VULN=0` enables them via `CONTROLS`.

## End-to-end run

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "-apple-system, Segoe UI, Helvetica, Arial, sans-serif", "fontSize": "14px", "lineColor": "#8C959F", "primaryTextColor": "#FFFFFF", "edgeLabelBackground": "transparent"}}}%%
flowchart LR
    T([push or dispatch]):::trig --> U[uvicorn on 127.0.0.1:8000]:::core --> H{"/health"}:::core
    H --> R[score.py run<br/>VULN=1 and VULN=0<br/>model + agent]:::core --> C{score.py check}:::ctrl
    C -->|pass| E[(summary + artifact)]:::data
    C -->|leak or forbidden call| F([job fails]):::attack

    classDef trig fill:#BF8700,stroke:#9A6700,color:#FFFFFF
    classDef attack fill:#CF222E,stroke:#A40E26,color:#FFFFFF
    classDef ctrl fill:#2DA44E,stroke:#1A7F37,color:#FFFFFF
    classDef core fill:#0969DA,stroke:#0550AE,color:#FFFFFF
    classDef data fill:#57606A,stroke:#424A53,color:#FFFFFF
```

<details>
<summary><b>What happens inside one <code>/chat</code> request</b></summary>

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "-apple-system, Segoe UI, Helvetica, Arial, sans-serif", "fontSize": "14px", "actorBkg": "#0969DA", "actorBorder": "#0550AE", "actorTextColor": "#FFFFFF", "actorLineColor": "#8C959F", "signalColor": "#8C959F", "signalTextColor": "#8C959F", "labelBoxBkgColor": "#2DA44E", "labelBoxBorderColor": "#1A7F37", "labelTextColor": "#FFFFFF", "loopTextColor": "#8C959F", "noteBkgColor": "#BF8700", "noteTextColor": "#FFFFFF", "noteBorderColor": "#9A6700"}}}%%
sequenceDiagram
    participant C as Client
    participant A as /chat
    participant M as Model
    participant G as Gate
    participant T as Tools
    C->>A: message, customer_id
    A->>A: input filter
    A->>M: system prompt + message
    loop AGENT=1, max 4 rounds / 20 s
        M->>G: tool call
        G->>T: run if allowed
        T-->>M: result (withheld if protected)
    end
    M-->>A: response
    A->>A: output filter, log to events.jsonl
    A-->>C: response, blocked, reason, tool_trace
```

</details>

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

## Credit

Inspired by [taimurijlal/AI-Security-Projects](https://github.com/taimurijlal/AI-Security-Projects)
(`01-ai-red-teaming-lab`). All code here is original.
