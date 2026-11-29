"""Shared fixtures for the generated API tests."""

from collections.abc import Iterator

import importlib

import pytest
from api.routers.api.internal.health import draining
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from env.telemetry import env as telemetry_env
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mistralai_capabilities.fastapi.hooks import FastAPIHooks

telemetry_env.telemetry_enabled = False


def build_app(
    *,
    hooks: FastAPIHooks | None = None,
    routers: str = "api.routers",
    prefix: str = "",
) -> FastAPI:
    # Importing api.main constructs its module-level app, so do it only after telemetry is disabled.
    from api.main import create_app

    app = create_app(hooks=hooks if hooks is not None else FastAPIHooks.empty())
    if routers != "api.routers" or prefix:
        from mistralai_capabilities.fastapi.routing import create_api_router

        app.router.routes.clear()
        app.include_router(create_api_router(routers, prefix=prefix))
    app.dependency_overrides[draining] = lambda: False
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(build_app())


class _MetricReader:
    """Reads the metrics an InMemoryMetricReader collected, in the shape the tests assert."""

    def __init__(self, reader: InMemoryMetricReader) -> None:
        self._reader = reader

    def total(self, name: str, attributes: dict[str, str] | None = None) -> int:
        data = self._reader.get_metrics_data()
        if data is None:
            return 0
        total = 0
        for resource_metric in data.resource_metrics:
            for scope_metric in resource_metric.scope_metrics:
                for metric in scope_metric.metrics:
                    if metric.name != name:
                        continue
                    for point in metric.data.data_points:
                        if attributes and not _matches(point.attributes, attributes):
                            continue
                        total += int(getattr(point, "count", 1) or 1)
        return total


def _matches(point_attributes: object, wanted: dict[str, str]) -> bool:
    items = dict(getattr(point_attributes, "items", dict)())
    return all(str(items.get(name)) == expected for name, expected in wanted.items())


def _reset_meter_provider_globals() -> None:
    """Allow the next test to install its own provider: OTel allows only one set per process."""
    from opentelemetry.metrics import NoOpMeterProvider
    from opentelemetry.util._once import Once
    import opentelemetry.metrics._internal as internal

    internal._METER_PROVIDER = NoOpMeterProvider()
    internal._METER_PROVIDER_SET_ONCE = Once()


@pytest.fixture
def metric_reader() -> Iterator[_MetricReader]:
    """A metrics provider whose collected points the test reads, installed for the test only."""
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import InMemoryMetricReader

    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    _reset_meter_provider_globals()
    internal = importlib.import_module("opentelemetry.metrics._internal")
    internal._set_meter_provider(provider, log=False)
    try:
        yield _MetricReader(reader)
    finally:
        _reset_meter_provider_globals()
        provider.shutdown()
