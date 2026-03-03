# Braintrust Eval + OTEL Distributed Tracing + FastAPI (Minimal Example)

This repo shows the smallest practical setup for all of the following in Python:

- Run a Braintrust eval
- Use distributed tracing
- Trace with OpenTelemetry
- Include a FastAPI service in the distributed trace

## What this example does

There are two services/processes:

1. **Service A (`eval_runner.py`)**
- Runs a Braintrust eval.
- Creates an OTEL span.
- Calls Service B over HTTP.
- Injects trace headers so context propagates.

2. **Service B (`fastapi_service.py`)**
- FastAPI app with one endpoint.
- Extracts incoming OTEL context from HTTP headers.
- Creates its own OTEL child span.
- Returns a simple response.

Both services export OTEL spans to Braintrust via `BraintrustSpanProcessor`.

## Example trace

![Example distributed trace in Braintrust](assets/trace.png)

## Project layout

- `src/eval_otel_distributed/tracing.py`: shared OTEL + Braintrust setup
- `src/eval_otel_distributed/fastapi_service.py`: FastAPI service (Service B)
- `src/eval_otel_distributed/eval_runner.py`: Braintrust eval runner (Service A)

## Setup

### 1. Install dependencies with uv

```bash
uv sync
```

This example assumes the newest Braintrust Python SDK is installed.
If needed, upgrade explicitly:

```bash
uv add --upgrade-package braintrust "braintrust[otel]"
```

### 2. Create a `.env` file

```bash
cp .env.example .env
```

Then edit `.env` and set:

- `BRAINTRUST_API_KEY` (required)
- `BRAINTRUST_OTEL_COMPAT=true` (required for this distributed BT + OTEL example)
- `BRAINTRUST_API_URL` (optional)
- `BRAINTRUST_PROJECT` (optional)
- `BRAINTRUST_PARENT` (recommended; defaults to `project_name:${BRAINTRUST_PROJECT}`)
- `SERVICE_B_URL` (optional)

Both entry points call `python-dotenv` (`load_dotenv()`), so `.env` is loaded automatically.
In `eval_runner.py`, `.env` is loaded before Braintrust imports so `BRAINTRUST_OTEL_COMPAT` is applied early.

### 3. Run the FastAPI service (Terminal 1)

```bash
uv run run-fastapi-service
```

### 4. Run the eval (Terminal 2)

```bash
uv run run-braintrust-eval
```

### 5. Lint with ruff

```bash
uv run ruff check .
```

## Why this wiring works

1. **Braintrust eval creates the root context**
- During the eval task, `current_span()` gives the active Braintrust span.

2. **Bridge Braintrust -> OTEL**
- `context_from_span_export(current_span().export())` converts that Braintrust span into an OTEL context.
- This creates the parent context for OTEL spans in Service A.

3. **Propagate over HTTP**
- `inject(headers)` writes standard OTEL propagation headers (`traceparent` and baggage) into the outgoing request.

4. **FastAPI continues the trace**
- Service B calls `extract(request.headers)` and attaches the context.
- Its `service_b.process` span becomes a child in the same distributed trace.

5. **Export to Braintrust**
- `BraintrustSpanProcessor()` is installed in both processes.
- OTEL spans from both services appear in Braintrust under one trace tree.

## Bringing this to your own code

Use the same pattern with minimal changes:

1. **Add OTEL setup once per process**
- Create a `TracerProvider`.
- Add `BraintrustSpanProcessor()`.
- Reuse a tracer from `trace.get_tracer("your-service-name")`.

2. **At eval/task boundaries**
- If you already have a Braintrust span (e.g. inside an eval task), convert it with `context_from_span_export` before starting OTEL spans.

3. **At service boundaries**
- Outbound HTTP/gRPC: inject context into headers/metadata.
- Inbound HTTP/gRPC: extract context, attach it, then start spans.

4. **Keep first version simple**
- Start with one endpoint and one eval row.
- Confirm end-to-end trace stitching first.
- Add more instrumentation only after that works.

## Notes

- This example is intentionally synchronous and minimal for readability.
- If your app is async or uses workers, keep the same context pattern; only transport details change.
- Always flush/shutdown the tracer provider on process shutdown to avoid dropping spans.
