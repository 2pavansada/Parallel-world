# Shared data contracts

`models.py` defines the Pydantic domain types used by the intelligence engine and backend. `api_models.py` wraps those types for HTTP. Runtime validation covers payload shape, resource references within a campus, and consistency of world and result records. The independent verifier will evaluate scheduling feasibility in the intelligence phase.

The default profile comes from [dataset-specification.md](dataset-specification.md). It describes the full synthetic campus. The four JSON files under `fixtures/` are hand-authored examples for contract tests. They depict one floor, two rooms and two sessions. The fixture describes a lab whose second period is disrupted and an illustrative assignment that moves it to a later pair of periods. Its verification fields exemplify the wire format. They do not report an optimizer or verifier execution.

From the repository root:

```powershell
python -B -m shared.export_schemas
python -B -m shared.export_schemas --check
python -B -m pytest -q -p no:cacheprovider
```

Run `python -B -m backend.export_openapi` to produce `api-contract.json` from the registered FastAPI routes. Use `--check` to verify that the artifact matches the app. Generate frontend types from that artifact.
