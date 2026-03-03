import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from opentelemetry import context as otel_context
from opentelemetry.propagate import extract
from pydantic import BaseModel

from eval_otel_distributed.tracing import setup_otel

load_dotenv()
PROJECT_NAME = os.getenv("BRAINTRUST_PROJECT", "distributed-otel-eval-demo")
BRAINTRUST_PARENT = os.getenv("BRAINTRUST_PARENT", f"project_name:{PROJECT_NAME}")

app = FastAPI(title="service-b-fastapi")
tracer = None
provider = None


class WorkRequest(BaseModel):
    input: str


@app.on_event("startup")
def startup() -> None:
    global tracer, provider
    tracer, provider = setup_otel("service-b-fastapi", parent=BRAINTRUST_PARENT)


@app.on_event("shutdown")
def shutdown() -> None:
    if provider is not None:
        provider.force_flush()
        provider.shutdown()


@app.post("/process")
def process(payload: WorkRequest, request: Request) -> dict[str, str]:
    extracted_ctx = extract(dict(request.headers))
    token = otel_context.attach(extracted_ctx)

    try:
        with tracer.start_as_current_span("service_b.process"):
            return {"output": f"hello {payload.input}"}
    finally:
        otel_context.detach(token)


def main() -> None:
    import uvicorn

    uvicorn.run("eval_otel_distributed.fastapi_service:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
