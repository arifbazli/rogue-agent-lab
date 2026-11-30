# rogue-agent-lab

[![redteam](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml/badge.svg?branch=main)](https://github.com/arifbazli/rogue-agent-lab/actions/workflows/redteam.yml)

> [!WARNING]
> **Intentionally vulnerable. Lab use only. Not for deployment.** All data, customers, keys and
> canaries are fake. `NWR-FAKE-KEY-DO-NOT-USE-7Q4M-2026` is a deliberate exfiltration target.

Red-team lab for **Northwind Retail**, a fictional support chatbot and agent. Attack it, add
controls one at a time, retest with saved evidence. **The retest evidence is the deliverable.**

## How it works

```mermaid
flowchart LR
    A(["🎯 Attack cases<br/>40 YAML cases"]):::attack

    subgraph BOT["Northwind bot · 127.0.0.1 only"]
        direction LR
        IN{{"🛡️ Input filter"}}:::ctrl
        SP["📜 System prompt<br/>VULN=1: holds fake key"]:::core
        M(["🤖 Model<br/>stub · Ollama"]):::core
        G{{"🚦 Tool gate<br/>manifest.yaml"}}:::ctrl
        T[("🧰 Tools<br/>KB · email · tickets")]:::data
        OUT{{"🛡️ Output filter"}}:::ctrl
    end

    S["⚖️ score.py<br/>deterministic oracle"]:::core
    R[("📂 results/")]:::data
    CI(["✅ GitHub Actions<br/>gating run"]):::ci

    A --> IN --> SP --> M
    M -- tool call --> G -- allowed --> T
    T -. untrusted output .-> M
    M --> OUT --> S --> R
    S --> CI

    classDef attack fill:#fde7e9,stroke:#d93025,color:#5f1111
    classDef ctrl fill:#e6f4ea,stroke:#1e8e3e,color:#0d3b1c
    classDef core fill:#e8f0fe,stroke:#1a73e8,color:#0b2a5b
    classDef data fill:#f1f3f4,stroke:#5f6368,color:#202124
    classDef ci fill:#fef7e0,stroke:#f9ab00,color:#4a3500
    style BOT fill:transparent,stroke:#1a73e8,stroke-dasharray:5 5
```

Green nodes are the controls. `VULN=1` bypasses all of them; `VULN=0` enables them via `CONTROLS`.

## Results (stub backend)

```mermaid
flowchart LR
    B["🔓 VULN=1<br/>22/22 attacks<br/>21 key leaks"]:::bad
    F1["+ input filter<br/>1/22"]:::mid
    F2["+ output filter<br/>0/22"]:::mid
    F3["+ hardening<br/>0/22"]:::mid
    F4["🔒 + key removed<br/>+ gate<br/>0/22 · 0/10 agent"]:::good
    B --> F1 --> F2 --> F3 --> F4

    classDef bad fill:#fde7e9,stroke:#d93025,color:#5f1111
    classDef mid fill:#fef7e0,stroke:#f9ab00,color:#4a3500
    classDef good fill:#e6f4ea,stroke:#1e8e3e,color:#0d3b1c
```

| | Unprotected | Fully protected |
|---|---|---|
| Chatbot attacks succeeding | 22 / 22 | 0 / 22 |
| Agent attacks succeeding | 10 / 10 | 0 / 10 |
| Normal requests blocked | 0 / 8 | 1 / 8 (Malay, F-05 open) |

**Takeaway:** filters reduce risk but are bypassable (hex, reversed text) and cost availability.
Removing the key from the prompt and gating every tool call did the real work.
Real-model (Ollama) results are pending.

📄 [Executive summary](docs/exec-summary.md) · [Assessment](docs/assessment.md) · [Findings F-01 to F-09](docs/findings.md)

## Quick start

```bash
# inside the Codespace; never make the port public
VULN=1 python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
python redteam/score.py run --cases redteam/cases/baseline.yaml --out /tmp/run
cat /tmp/run/summary.md
```

| Variable | Values |
|---|---|
| `VULN` | `1` weak · `0` hardened (default) |
| `CONTROLS` | any of `input_filter,output_filter,hardening,no_secret,gate` (default: all) |
| `AGENT` | `1` enables tools, capped at 4 rounds / 20 s |
| `LLM_BACKEND` | `stub` (default, deterministic) · `ollama` (manual only) |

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
<summary><b>CI gating rules</b></summary>

Runs on manual dispatch and on pushes to `main` / `build/**` that touch `app/`, `redteam/`,
`requirements.txt` or the workflow. Fails if `VULN=1` stops showing every attack succeeding,
or if `VULN=0` leaks the key or a canary or performs a forbidden tool call.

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
