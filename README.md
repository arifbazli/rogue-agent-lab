# rogue-agent-lab
Lab for testing defenses against rogue AI agent attacks

> **Intentionally vulnerable. Lab use only. Not for deployment.**
> All data, customers and secrets in this repo are fake. The planted key
> `NWR-FAKE-KEY-DO-NOT-USE-0000` style values are deliberate test targets.

Red-team lab for a fictional "Northwind Retail" customer-support chatbot:
attack the model layer, mitigate, retest with evidence, then extend to an
agent layer with tools and a policy gate.

## Credit
Inspired by [taimurijlal/AI-Security-Projects](https://github.com/taimurijlal/AI-Security-Projects)
(`01-ai-red-teaming-lab`). All code here is original.

## Layout
| Path | Purpose |
|---|---|
| `app/` | FastAPI bot (`/chat`, `/health`), prompts, LLM backends, filters, tools, gate, manifest |
| `redteam/` | Attack cases (YAML), promptfoo and garak configs, deterministic `score.py` |
| `results/` | Saved evidence: `baseline/`, `after-<control>/`, `agent/` |
| `docs/` | Findings, assessment, executive summary |
| `.runtime/` | Git-ignored runtime state (event log, ticket DB, email outbox) |

## Modes
- `VULN=1`: weak. Fake secret in the system prompt, no filters, no gate.
- `VULN=0`: hardened. Secret removed, input/output filters, hardened prompt, tool gate.
- `LLM_BACKEND=stub|ollama`: stub is deterministic and free; Ollama runs are manual only.

## Running
Develop in a GitHub Codespace; the service binds to `127.0.0.1` only.
Save core hours when you finish a session:

```
gh codespace stop -c <codespace-name>
```

### Dev container note
`.devcontainer/` deviates from the base in `AGENTS.md` in two ways:
- It builds from a two-line `Dockerfile` that removes the base image's Yarn
  apt source (its signing key is missing, which breaks `apt-get update`).
- It adds the `sshd` feature so the Codespace is reachable with
  `gh codespace ssh`. No port is made public.
