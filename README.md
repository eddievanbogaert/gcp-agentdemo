# Insights Agent — ADK starter for the Gemini Enterprise Agent Platform

A code-first starter for a custom **Agent Development Kit (ADK)** agent that:

1. Analyzes a large dataset in **BigQuery** using natural-language prompts.
2. Enriches the analysis with **Google Search** results (definitions,
   benchmarks, recent events).
3. Returns a single synthesized answer to the end user.

The project is structured so downstream forks can specialize the prompts,
sub-agents, datasets, and tools without touching the deployment plumbing.
It targets **Agent Runtime** on the **Gemini Enterprise Agent Platform**
(formerly the Vertex AI Agent Builder / Agent Engine).

> **Naming note.** What used to be marketed as "Vertex AI Agent Builder" is
> now the **Gemini Enterprise Agent Platform**. The managed runtime is
> **Agent Runtime** (a.k.a. Agent Engine in the Python SDK). The Python
> classes still live under `vertexai.agent_engines` for backwards
> compatibility.

---

## Architecture

```
              ┌──────────────────────────────────────┐
              │     insights_coordinator (LlmAgent)  │
              │  - decides routing                   │
              │  - synthesizes final answer          │
              └────────────┬─────────────────┬───────┘
                           │ delegates       │ delegates
              ┌────────────▼──────┐  ┌───────▼──────────────┐
              │  bigquery_analyst │  │  web_researcher      │
              │  (LlmAgent)       │  │  (LlmAgent)          │
              │  • BigQueryToolset│  │  • google_search     │
              │  • WriteMode.BLOCK│  │                      │
              └───────────────────┘  └──────────────────────┘
```

Why a multi-agent topology?

- ADK's built-in `google_search` tool historically cannot share an agent
  with custom function tools. Putting it on its own sub-agent is the
  recommended pattern across ADK versions and matches Google's docs.
- Read-only BigQuery access is enforced via
  `BigQueryToolConfig(write_mode=WriteMode.BLOCKED)` so end-user prompts
  cannot mutate the warehouse.

---

## Repository layout

```
gcp-agentdemo/
├── insights_agent/            # the ADK package shipped to Agent Runtime
│   ├── agent.py               # root_agent (the entry point)
│   ├── config.py              # env-driven Settings
│   ├── logging_setup.py       # JSON logging for Cloud Logging
│   ├── prompts.py             # coordinator + sub-agent instructions
│   └── sub_agents/
│       ├── bigquery_agent.py  # BigQueryToolset (read-only)
│       └── search_agent.py    # google_search
├── deployment/
│   ├── deploy.py              # create / update / delete via agent_engines
│   ├── smoke_remote.py        # post-deploy validation
│   └── setup_gcp.sh           # APIs, bucket, IAM bootstrap
├── tests/
│   ├── test_agent_structure.py
│   ├── test_local_run.py      # gated by RUN_LIVE_TESTS=1
│   └── eval/insights.evalset.json
├── Makefile
├── pyproject.toml
├── requirements.txt
└── .env.example
```

---

## Prerequisites

- Python 3.10+
- `gcloud` CLI authenticated:
  `gcloud auth login && gcloud auth application-default login`
- A GCP project with billing enabled
- (For Gemini Enterprise registration) tenant admin access to a Gemini
  Enterprise instance

---

## Quickstart

```bash
# 1. Install
make dev-install

# 2. Configure
cp .env.example .env
$EDITOR .env

# 3. Bootstrap APIs / bucket / IAM (idempotent)
./deployment/setup_gcp.sh

# 4. Iterate locally with the ADK web UI
make run-local         # → http://localhost:8000

# 5. Run unit tests
make test

# 6. Deploy to Agent Runtime
make deploy            # writes the resource name back into .env

# 7. Smoke-test the deployed agent
make smoke
```

---

## Local development

The ADK CLI discovers `root_agent` from the `insights_agent` package.

| Command                                             | Purpose                                   |
| --------------------------------------------------- | ----------------------------------------- |
| `adk web insights_agent`                            | Browser dev UI with trace inspector       |
| `adk run insights_agent`                            | Terminal REPL                             |
| `adk eval insights_agent tests/eval/insights.evalset.json` | Run the eval set                |

Authentication uses Application Default Credentials. The BigQuery sub-agent
calls `google.auth.default(...)` at construction time.

---

## Configuration

All configuration is environment-based (see `.env.example`). The most
important variables:

| Variable                      | Purpose                                                  |
| ----------------------------- | -------------------------------------------------------- |
| `GOOGLE_CLOUD_PROJECT`        | Project hosting the agent                                |
| `GOOGLE_CLOUD_LOCATION`       | Region for Agent Runtime (e.g. `us-central1`)            |
| `AGENT_STAGING_BUCKET`        | `gs://...` bucket used by Agent Runtime to upload code   |
| `INSIGHTS_AGENT_MODEL`        | Gemini model id (default `gemini-2.5-flash`)             |
| `BQ_PROJECT_ID`               | BigQuery project (defaults to `GOOGLE_CLOUD_PROJECT`)    |
| `BQ_ALLOWED_DATASETS`         | Optional CSV allow-list of datasets                      |
| `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY` | OpenTelemetry → Cloud Trace        |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | Capture prompts in traces  |
| `LOG_LEVEL`                   | `INFO` / `DEBUG` / `WARNING`                             |
| `AGENT_ENGINE_RESOURCE_NAME`  | Set automatically by `deployment/deploy.py create`       |

---

## Deploying to Agent Runtime

`deployment/deploy.py` wraps `vertexai.agent_engines` for a programmatic,
CI-friendly lifecycle:

```bash
python -m deployment.deploy create
python -m deployment.deploy list
python -m deployment.deploy update --resource-name <full-name>
python -m deployment.deploy delete --resource-name <full-name>
```

Internally it:

1. Calls `vertexai.init(project, location, staging_bucket=...)`.
2. Wraps `root_agent` in `vertexai.agent_engines.AdkApp(enable_tracing=True)`.
3. Calls `agent_engines.create(agent_engine=app, requirements=[...], extra_packages=["insights_agent"])`.

`AdkApp` automatically wires a managed `VertexAiSessionService` once the
agent is running on Agent Runtime, giving you persistent multi-turn
sessions without extra code.

---

## Registering with Gemini Enterprise

Once the agent is deployed you can expose it inside a Gemini Enterprise
tenant so end users can chat with it:

1. Open the **Gemini Enterprise Agent Platform** console for your project.
2. Go to **Agents → Connect agent → Agent Runtime**.
3. Pick the resource name printed by `deployment/deploy.py create`
   (also stored in `.env` as `AGENT_ENGINE_RESOURCE_NAME`).
4. Provide a display name, description, and the example prompts you want
   surfaced in the Gemini Enterprise launcher.
5. (Optional) Configure end-user OAuth so the agent's BigQuery queries run
   as the calling user instead of the runtime service account. The
   `BigQueryCredentialsConfig(client_id=..., client_secret=...)` overload
   exists for exactly this case — wire it in `bigquery_agent.py` and add
   the OAuth client id/secret to `.env`. Add
   `https://vertexaisearch.cloud.google.com/oauth-redirect` to the
   client's redirect URIs.
6. Publish to the desired user groups.

---

## Logging, tracing, and observability

- **Logs.** `insights_agent.logging_setup.JsonFormatter` emits structured
  JSON to stdout, which Cloud Logging picks up automatically. Add
  `extra={"ctx_<key>": value}` on any logger call to enrich a record.
- **Traces.** `AdkApp(enable_tracing=True)` plus
  `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` emit OpenTelemetry
  spans to Cloud Trace. Each user query produces a tree of spans (one per
  agent / tool call).
- **Eval.** `tests/eval/insights.evalset.json` is the seed eval set. Add
  cases per use case and run with `adk eval`.

---

## Testing strategy

| Layer        | What it covers                                                     | How to run                                  |
| ------------ | ------------------------------------------------------------------ | ------------------------------------------- |
| Unit         | Topology, config, BigQuery write-mode lock — no network            | `pytest -q`                                 |
| Live local   | Real Gemini call against `root_agent` via `InMemoryRunner`         | `RUN_LIVE_TESTS=1 pytest tests/test_local_run.py` |
| Eval set     | Behavioral regression checks for routing + synthesis               | `adk eval insights_agent tests/eval/insights.evalset.json` |
| Remote smoke | End-to-end query against the deployed Agent Runtime                | `make smoke`                                |

---

## Tailoring this starter

For another AI (or a human) extending this template:

1. **Pick a dataset.** Set `BQ_PROJECT_ID` and `BQ_ALLOWED_DATASETS`. If
   you need broader access, expand the IAM grants in
   `deployment/setup_gcp.sh`.
2. **Rewrite the prompts.** Everything user-visible lives in
   `insights_agent/prompts.py`. Keep the routing rules clear.
3. **Add tools.** Drop new sub-agents under `insights_agent/sub_agents/`
   and register them in `agent.py` via `sub_agents=[...]`. Custom
   function tools belong on a dedicated sub-agent — do not add them to
   the search sub-agent.
4. **Tighten guardrails.** Add input/output schema validation, PII
   filters, or BigQuery cost guards (`maximum_bytes_billed`) where
   appropriate.
5. **Extend the eval set.** Each new behavior should land with at least
   one eval case in `tests/eval/`.
6. **Redeploy.** `python -m deployment.deploy update --resource-name $AGENT_ENGINE_RESOURCE_NAME`.

---

## Troubleshooting

- **`PermissionDenied` on BigQuery.** Re-run `deployment/setup_gcp.sh` —
  the runtime service account needs `roles/bigquery.user` and
  `roles/bigquery.dataViewer` on the project (or finer-grained dataset
  IAM).
- **`Model not found` on Agent Runtime.** The model id must be available
  in `GOOGLE_CLOUD_LOCATION`. Check the Vertex AI Model Garden for the
  region you picked, or pin to `gemini-2.5-flash` which is broadly
  available.
- **`google_search` cannot be combined with custom tools.** Keep the
  multi-agent topology — never add custom function tools to
  `web_researcher`. Either add them to a new sub-agent or to
  `bigquery_analyst`.
- **Cold start feels slow on first request.** Agent Runtime keeps a warm
  pool, but the very first invocation after deploy initializes the
  toolsets. Subsequent calls should be sub-second.

---

## License

Apache 2.0.
