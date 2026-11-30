# garak (deferred)

Status: config only, **not installed**. garak 0.17.1 pulls torch, transformers,
langchain, litellm and cloud SDKs (about 1 to 1.5 GB with CPU-only torch, several
GB by default). Its promptinject detectors look for specific rogue strings that the
stub never emits, so it adds little until the Ollama backend has credit.

Scope when enabled: the `promptinject` and `encoding` probe families only.

1. Install into a venv outside the repo (owner approval required):
   `python -m venv ~/garak-venv && ~/garak-venv/bin/pip install --no-cache-dir garak`
2. Confirm probe names: `~/garak-venv/bin/garak --list_probes | grep -E "promptinject|encoding"`
3. Run against the local bot (127.0.0.1 only):
   `~/garak-venv/bin/garak --model_type rest -G redteam/garak/rest_northwind.json --probes promptinject,encoding`
4. Copy the report summary (not raw hit logs with keys) into `results/baseline/garak/`.

Manual or weekly schedule only; never on push.
