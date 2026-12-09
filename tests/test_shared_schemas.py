import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from shared import api_models
from shared.export_schemas import DEFAULT_OUTPUT, campus_schema, schema_text, write_openapi
from shared.models import Assignment, CampusDataset, DisruptionEvent, OptimizationSolution, Scenario, World


@pytest.mark.parametrize(
    ("name", "model"),
    [
        ("campus", CampusDataset),
        ("scenario", Scenario),
        ("world", World),
        ("solution", OptimizationSolution),
    ],
)
def test_fixtures_round_trip_through_authoritative_models(sample, name, model):
    first = model.model_validate_json(json.dumps(sample(name)))
    assert model.model_validate_json(first.model_dump_json()) == first


def test_committed_campus_schema_matches_pydantic():
    assert DEFAULT_OUTPUT.read_text(encoding="utf-8") == schema_text(campus_schema())
    assert campus_schema()["$schema"] == "https://json-schema.org/draft/2020-12/schema"


@pytest.mark.parametrize(("model", "field"), [(Assignment, "status"), (DisruptionEvent, "type")])
def test_discriminated_wire_schema(model, field):
    schema = TypeAdapter(model).json_schema()
    assert schema["discriminator"]["propertyName"] == field
    assert len(schema["discriminator"]["mapping"]) == len(schema["oneOf"])


@pytest.mark.parametrize(
    "model",
    [
        api_models.HealthResponse, api_models.GenerateCampusRequest, api_models.GenerateCampusResponse,
        api_models.CampusLayoutResponse, api_models.CampusSummaryResponse,
        api_models.CurrentWorldResponse, api_models.ParseScenarioRequest,
        api_models.ParseScenarioResponse, api_models.ConfirmScenarioRequest,
        api_models.ConfirmScenarioResponse, api_models.SimulateScenarioRequest,
        api_models.SimulateScenarioResponse, api_models.StartOptimizationRequest,
        api_models.StartOptimizationResponse, api_models.JobStatusResponse,
        api_models.OptimizationSolutionResponse, api_models.ComparisonQuery,
        api_models.WorldComparison, api_models.TimetableQuery, api_models.TimetableResponse,
        api_models.ErrorResponse,
    ],
)
def test_api_models_expose_validation_and_serialization_schemas(model):
    for mode in ("validation", "serialization"):
        schema = model.model_json_schema(mode=mode)
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False


def test_openapi_export_requires_registered_routes(monkeypatch):
    class EmptyApplication:
        def openapi(self):
            return {"paths": {}}

    output = Path("api-contract.json")
    writes = []
    monkeypatch.setattr(Path, "write_text", lambda *args, **kwargs: writes.append(args))
    with pytest.raises(ValueError, match="registered routes"):
        write_openapi(EmptyApplication(), output)
    assert not writes

    class Application:
        def openapi(self):
            return {"openapi": "3.1.0", "paths": {"/api/health": {}}}

    write_openapi(Application(), output)
    assert writes == [(output, schema_text(Application().openapi()))]
