# PARALLEL WORLD backend

Start the API from the repository root on Python 3.13:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

FastAPI serves interactive docs at `/docs`. The default app opens `parallel-world.db` and allows the frontend origin `http://localhost:5173`. Override these with `PARALLEL_WORLD_DB_PATH` and `PARALLEL_WORLD_FRONTEND_ORIGIN`. The worker accepts at most eight queued or running jobs by default and retains up to 64 pollable records. Set `PARALLEL_WORLD_JOB_CAPACITY` and `PARALLEL_WORLD_JOB_HISTORY` to change those bounds.

## Persistence

SQLite initializes during app startup and enforces foreign keys on every connection. Campus-owned entities use composite campus and entity keys. The schema uses typed JSON payloads for attributes alongside indexed relational identifiers and ownership references. Assignment rows are the sole stored reservation data. Campus baseline assignments, world responses, and optimized solutions are reconstructed from those rows. SQLite triggers reject updates and deletes on historical worlds and assignments. Campus writes, Problem World writes, and solution writes are transactional. One unique Problem World per scenario allows concurrent requests to reuse the same saved snapshot.

## Intelligence and jobs

The default app uses the offline campus adapter and enables CP-SAT recovery when the project's `optimization` extra is installed. Pass another implementation of `backend.intelligence.Intelligence` to `create_app(settings, intelligence)` for tests or future adapters. The port accepts shared models for generation, parsing, simulation, optimization, and independent verification. Use globally unique persistence IDs for campuses, worlds, and solutions. The backend calls independent verification before publishing a generated baseline or a usable Optimized World. If the solver cannot be imported, supported optimization requests return `503 OPTIMIZATION_UNAVAILABLE`. An app created without any adapter returns `503 INTELLIGENCE_UNAVAILABLE` for operations requiring computation. Persisted worlds and results remain readable.

Run one Uvicorn worker for this MVP. Optimization has one background thread and a bounded queue. The backend saves the solution before publishing the completed job state. Infeasibility can complete with an unavailable solution. Execution errors produce failed jobs. Polling records are process-local and may expire from the bounded history. They are lost on restart, while committed solutions remain queryable. The intelligence engine must honor the requested solver time limit. Graceful shutdown waits for submitted work.

## OpenAPI and tests

```powershell
python -B -m backend.export_openapi
python -B -m backend.export_openapi --check
python -B -m shared.export_schemas --check
python -B -m pytest -q -p no:cacheprovider
```

HTTP tests use HTTPX's ASGI transport against the application and isolated SQLite files. The end-to-end recovery test runs the real default adapter and checks persisted results after restart. The isolated job lifecycle tests inject `IllustrativeEngine`. Install the `optimization` extra before running the tests to exercise the real solver cases.
