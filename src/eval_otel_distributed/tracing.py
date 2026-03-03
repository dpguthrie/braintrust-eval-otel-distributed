from braintrust.otel import BraintrustSpanProcessor
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider


def setup_otel(service_name: str, parent: str):
    """Create a tracer provider that exports OTEL spans to Braintrust."""
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(BraintrustSpanProcessor(parent=parent))
    trace.set_tracer_provider(provider)
    tracer = trace.get_tracer(service_name)
    return tracer, provider
