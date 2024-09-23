"""
OpenTelemetry distributed tracing and metrics.

Instruments:
- FastAPI requests (via middleware)
- Database queries
- Redis operations
- API calls to LLM services
- Critic execution (Ray tasks)
"""

import logging
import os
from typing import Optional

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

logger = logging.getLogger(__name__)

# Global tracer
tracer: Optional[trace.Tracer] = None
meter: Optional[metrics.Meter] = None


def init_telemetry():
    """Initialize OpenTelemetry tracing and metrics."""
    global tracer, meter

    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    environment = os.getenv("ENVIRONMENT", "development")

    try:
        # Tracing
        span_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
        trace_provider = TracerProvider()
        trace_provider.add_span_processor(BatchSpanProcessor(span_exporter))
        trace.set_tracer_provider(trace_provider)

        # Metrics
        metric_reader = PeriodicExportingMetricReader(
            OTLPMetricExporter(endpoint=otlp_endpoint)
        )
        meter_provider = MeterProvider(metric_readers=[metric_reader])
        metrics.set_meter_provider(meter_provider)

        # Instrument libraries
        FastAPIInstrumentor().instrument()
        SQLAlchemyInstrumentor().instrument()
        RedisInstrumentor().instrument()
        RequestsInstrumentor().instrument()

        tracer = trace.get_tracer(__name__)
        meter = metrics.get_meter(__name__)

        logger.info(f"✓ OpenTelemetry initialized (endpoint: {otlp_endpoint}, env: {environment})")

    except Exception as e:
        logger.warning(f"⚠️  OpenTelemetry initialization failed (tracing disabled): {e}")


def get_tracer() -> Optional[trace.Tracer]:
    """Get current tracer."""
    return tracer


def get_meter() -> Optional[metrics.Meter]:
    """Get current meter."""
    return meter


__all__ = ["init_telemetry", "get_tracer", "get_meter"]
