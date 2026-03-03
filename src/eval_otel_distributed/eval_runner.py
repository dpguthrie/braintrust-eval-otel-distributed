import os

import requests
from braintrust import Eval, current_span
from braintrust.otel import context_from_span_export
from dotenv import load_dotenv
from opentelemetry import context as otel_context
from opentelemetry.propagate import inject

from eval_otel_distributed.tracing import setup_otel

load_dotenv()

SERVICE_URL = os.getenv("SERVICE_B_URL", "http://127.0.0.1:8000/process")
PROJECT_NAME = os.getenv("BRAINTRUST_PROJECT", "distributed-otel-eval-demo")
BRAINTRUST_PARENT = os.getenv("BRAINTRUST_PARENT", f"project_name:{PROJECT_NAME}")

tracer, provider = setup_otel("service-a-eval-runner", parent=BRAINTRUST_PARENT)


def call_fastapi_service(user_input: str) -> str:
    # Convert the current Braintrust span to an OTEL context for cross-service tracing.
    bt_span = current_span()
    ctx = context_from_span_export(bt_span.export())

    token = otel_context.attach(ctx)
    try:
        with tracer.start_as_current_span("service_a.call_fastapi"):
            headers: dict[str, str] = {}
            inject(headers)

            response = requests.post(
                SERVICE_URL,
                json={"input": user_input},
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()
            return response.json()["output"]
    finally:
        otel_context.detach(token)


def exact_match(input: str, output: str, expected: str) -> float:
    return 1.0 if output == expected else 0.0


def main() -> None:
    Eval(
        PROJECT_NAME,
        data=[{"input": "world", "expected": "hello world"}],
        task=call_fastapi_service,
        scores=[exact_match],
        experiment_name="fastapi-distributed-otel-example",
    )

    provider.force_flush()
    provider.shutdown()


if __name__ == "__main__":
    main()
