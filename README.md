# PARALLEL WORLD

**Simulate Before You Decide** · Team SYNORA · AI & Automation

A campus disruption can invalidate room, instructor, and cohort reservations at once. PARALLEL WORLD lets operators inspect the impact, recover as many sessions as possible, and review an independently verified proposal before changing a timetable.

| World | What it represents |
|---|---|
| Current | Immutable, verified weekly baseline |
| Problem | Confirmed disruption, effective restrictions, and released reservations |
| Optimized | Verified recovery when the solver returns a usable timetable |

The workspace includes an interactive 2D/3D campus twin, Scenario Studio, Timetable, Movement Explorer, Resource Analytics, Campus Builder, and Report Center. Builder generates procedural geometry and a feasible timetable from administrator inputs. Reference photographs can suggest a building color. Reports support historical runs, UTF-8 CSV, and browser-native PDF printing.

## Architecture

React, TypeScript, Vite, and Three.js render the workspace. FastAPI and Pydantic provide typed contracts. SQLite persists immutable snapshots, campus records, drafts, images, and completed solver outcomes. The Python intelligence engine implements offline rule-based interpretation, OR-Tools CP-SAT scheduling, Dijkstra routing, and independent conflict verification.

| Directory | Purpose |
|---|---|
| `frontend/` | Workspace, visualization, reporting, and client tests |
| `backend/` | API, database, and optimization job worker |
| `intelligence/` | Generator, simulation, optimizer, verifier, and analytics |
| `shared/` | Pydantic contracts, schemas, and dataset specification |
| `tests/` | Python contract, engine, and persistence tests |
| `docs/` | Architecture, guides, release evidence, and jury material |

## Windows PowerShell setup

Use Python 3.13 or later and Node.js 22.18 or later on the Node 22 line, or Node 24. First-time installation needs access to the Python and npm registries or cached packages. Run from the repository root.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[backend,optimization,test]'
npm.cmd --prefix frontend ci
```

Start the backend from the repository root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run the frontend and open [the workspace](http://localhost:5173).

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --strictPort
```

The backend uses `parallel-world.db` by default. For a separate session, set `PARALLEL_WORLD_DB_PATH` in the backend terminal before launch. Stop and restart only the local development services associated with that database. Interactive API documentation is available at [FastAPI docs](http://127.0.0.1:8000/docs) when online assets are available. The workspace itself runs locally after installation.

## Workflow and strategies

Generate or select a campus, inspect Current World, interpret or enter a disruption, confirm its effects, and optimize. Compare session coverage and verify the proposal before inspecting movement and resource changes. Open Report Center to retrieve a saved run and export the selected table or print the full report.

- **Minimize Disruption** prioritizes session recovery, unchanged unaffected sessions, and timetable stability.
- **Minimize Student Walking Distance** improves eligible room assignments after recovery using cohort-weighted shortest-path distances.
- **Balance Resource Utilization** reduces unused occupied seat-periods and uses room fit and baseline stability as tie-breakers.

Room occupancy is occupied available room-periods divided by all available room-periods. Seat efficiency is student-periods divided by effective seat-period capacity in occupied rooms. Both are percentages, and a zero denominator makes the percentage unavailable. Unused seat-periods are occupied effective capacity minus student-periods. Walking uses estimated route metres multiplied by cohort size, summed over qualifying transitions. Compare gains only for complete, comparable schedules and route totals.

## Verification and demonstration

The seed-2026 baseline has 240 sessions. In the Phase 6 browser replay, closing A-101 for Monday periods 1–3 left 239 scheduled, and Minimize Disruption restored 240 with zero hard violations. The separate controlled mixed-capacity campus improved seat efficiency from 72.12% to 96.92% with all 15 sessions scheduled. These are measured samples. Solver time and improvement can vary.

Run the automated checks from the root.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m shared.export_schemas --check
.\.venv\Scripts\python.exe -m backend.export_openapi --check
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend ls --all
git diff --check
```

The core workflow works with local services and installed dependencies. Campus geometry is procedural, routes estimate movement, and the academic calendar is weekly. The app uses a local access model without administrator authentication. In-flight job tracking lives in process memory. Future work includes authenticated deployments, durable job tracking, and validated imports from institutional timetable and building systems.

- [Five-minute demonstration](docs/demo-guide.md)
- [Jury questions](docs/jury-qa.md)
- [Architecture](docs/architecture.md) and [API usage](docs/api-contract.md)
- [Campus Builder](docs/campus-builder.md), [Movement Explorer](docs/movement.md), [resource allocation](intelligence/README.md), and [Report Center](docs/report-center.md)
- [Testing and troubleshooting](docs/release-checks.md)
