# Langfuse Adoption Plan

This document maps Langfuse usage to the learning phases and runtime lifecycle.

## Stage Mapping

1. RAG or Agent pipeline runs end to end
- Primary phases: 6.1 to 7.4 and 10.1 to 10.3
- Setup in this repo now:
  - Optional tracing wrapper in backend core observability utility.
  - Evaluation and embedding scripts already instrumented.
- Next changes required:
  - Add span instrumentation in query API path once FastAPI flow exists.
  - Add correlation IDs from API request into trace metadata.

2. Retrieval and data ingestion changes
- Primary phases: 3.1 to 5.3
- Setup in this repo now:
  - Embedding/index preparation step emits optional traces and metrics.
- Next changes required:
  - Instrument extraction, normalization, chunking, and indexing functions as spans.
  - Add quality counters per run such as chunk count, empty chunk ratio, table ratio.

3. Prompt, model, or agentic logic tweaks
- Primary phases: 6.1 to 6.4 and future agentic extensions after baseline RAG
- Setup in this repo now:
  - None in answer generation yet because query API and generation flow are not implemented.
- Next changes required:
  - Log model name, prompt version, token usage, and guardrail outcomes per generation span.
  - Attach citation coverage and fallback reason to trace metadata.

4. Production bug reproduction post launch loop
- Primary phases: 10.4 and 11.x
- Setup in this repo now:
  - Foundation utility supports flushing and optional no-op mode when credentials are absent.
- Next changes required:
  - Add incident tags, release version, and tenant safe identifiers.
  - Save trace URL in incident runbooks and postmortem notes.

## Using The Self-Hosted Instance

The Python SDK does not launch Langfuse. Run the official Langfuse self-host deployment separately with Docker Compose, then open its web UI (default local URL: `http://localhost:3000`). Create a project and generate its API keys in the project settings.

The observability helper loads the repository-root `.env` without overriding variables already set in the process. Keep the project's API keys there for local development; `.env` is ignored by Git. Alternatively, set the keys in PowerShell for the current session and run an instrumented evaluation:

```powershell
$env:LANGFUSE_PUBLIC_KEY = "pk-lf-..."
$env:LANGFUSE_SECRET_KEY = "sk-lf-..."
$env:LANGFUSE_HOST = "http://localhost:3000"
python evaluation/run_ragas_retrieval_eval.py --top-k 3
```

Refresh the Langfuse UI and inspect the trace named `ragas_retrieval_eval`, its `retrieve_top_k` child spans, and the recorded scores. The embedding/index-prep script can be traced similarly:

```powershell
python backend/tests/test_embedding_index_prep.py
```

If the self-hosted server runs on another machine, set `LANGFUSE_HOST` to its reachable URL. The code defaults to `http://localhost:3000` when the variable is omitted. Keep API keys in environment variables or a local ignored `.env`; do not commit them.

## Environment Variables

Langfuse tracing is active only when these variables are set:
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_HOST` (defaults to `http://localhost:3000`)
- `LANGFUSE_BASE_URL` is accepted as an alias when `LANGFUSE_HOST` is not set.

## Guardrail Notes

- Do not send raw document content or PII to Langfuse metadata by default.
- Current instrumentation uses capture_input=false and capture_output=false.
- Record counts, scores, and opaque IDs only; avoid filenames or document text if names may contain sensitive information.
- The repository includes `docker-compose.yml` for the self-hosted server stack; keep its credentials private and provide the project API keys to the Python SDK through the ignored `.env` or process environment.
