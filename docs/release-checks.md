# Phase 6 release checks

## Reproduce locally

Follow the Windows setup in the [README](../README.md). Run the Python suite, frontend tests and build, schema checks, dependency checks, and Git diff check. The Phase 6 run passed 152 Python and 17 frontend tests. Three wording cases and one expired-search fallback case account for the four additional tests since Phase 5E.

Use a separate SQLite database for browser validation. Set `PARALLEL_WORLD_DB_PATH` to the disposable database path before starting the backend. Start Vite against the matching local API port. For offline rehearsal, block non-loopback browser requests while leaving the local UI and API reachable.

## Scenario evidence

The original seed-2026 campus was unchanged. This run used Minimize Disruption and a 12-second job budget. Room, time and faculty changes count fields changed from the Current World. The solver runtime includes engine checks. End-to-end job time also includes queueing, polling, API transfer and persistence.

| Scenario | Affected | Recovered | Unresolved | Hard violations | Solver | Engine / job seconds | Room / time / faculty changes | Verified |
|---|---:|---:|---:|---:|---|---|---|---|
| A Â· A-101, Monday periods 1â€“3 | 1 | 1 | 0 | 0 | Optimal | 0.14 / 1.48 | 0 / 1 / 0 | Yes |
| B Â· Building B floor 2, Tuesday and Wednesday | 7 | 7 | 0 | 0 | Optimal | 1.28 / 1.62 | 2 / 5 / 0 | Yes |
| C Â· Building C, Friday | 12 | 12 | 0 | 0 | Feasible | 4.84 / 5.04 | 4 / 8 / 0 | Yes |
| D Â· faculty-cse-001, Monday | 3 | 3 | 0 | 0 | Optimal | 1.02 / 1.17 | 0 / 3 / 0 | Yes |
| E Â· A-101 capped at 30, Monday | 3 | 3 | 0 | 0 | Optimal | 0.78 / 0.89 | 0 / 3 / 0 | Yes |
| F Â· A-101 closure periods 1â€“3 and cap of 30 periods 2â€“4, Monday | 1 | 1 | 0 | 0 | Optimal | 0.27 / 0.57 | 0 / 1 / 0 | Yes |
| G Â· Whole campus, entire academic week | 240 | 0 | 240 | â€” | Infeasible | 1.21 / 1.40 | â€” | No usable world |
| H Â· Ambiguous room or unsupported request | â€” | â€” | â€” | â€” | No job created | â€” | â€” | Clarification or unsupported |

A separate one-second run of Scenario C returned verified heuristic partial recovery in 0.98 s and retained 228 scheduled reservations. Another demo run using Minimize Student Walking Distance returned feasible within 29.99 seconds and reduced estimated walking from 50,793 to 36,882.5 student-metres, with all 240 sessions scheduled and zero hard violations.

The controlled mixed-capacity campus had 15 scheduled sessions. All three strategies recovered its one disrupted session and passed verification. Minimize Student Walking Distance measured 13,244.0 to 1,386.0 student-metres. Balance Resource Utilization measured 72.12% to 96.92% seat efficiency and 414 to 34 unused seat-periods. The latter is a 24.80 percentage-point improvement at equal coverage.

## Runtime and export evidence

These local Chromium and HTTP observations are sample timings. They are sensitive to hardware, concurrent tests and solver outcomes.

| Measurement | Observed |
|---|---|
| Backend spawn through health response | 2.09 s |
| Vite startup through listening | 68 ms |
| Seed campus generation HTTP request | 112 ms |
| Custom campus generate through Current World response | 3.88 s |
| Interpretation and simulation requests | 22â€“40 ms and 64â€“173 ms |
| Report click through visible preview | 71â€“542 ms |
| CSV click through saved download | 126â€“294 ms |
| Cold navigation to visible 3D canvas | 1.62 s |
| Click Play to 5% route progress | 361 ms |
| Device FPS, GPU and memory | Unmeasured |

Chromium ran the twin, movement playback, timetable, Scenario Studio, all three strategies, builder, and reports with non-loopback requests blocked. Restart and connection-loss checks preserved the selected custom campus, draft, photograph, baseline, and saved solution. A forced process stop cleared the running job and left no saved solution for that attempt. Two isolated databases passed SQLite integrity and foreign-key checks.

Report Center produced all seven report types on both campuses. The 15 CSV downloads parsed with consistent columns, a 240-row seed timetable, Unicode, escaped text, and a one-row filtered multi-period lab. Chromium generated a 15-page landscape timetable and a two-page portrait comparison. All 17 pages were rendered and reviewed for clipping. Report history included prior runs, partial runs, and an infeasible run with no Optimized World.

## Troubleshooting

- **Backend offline** â€” Start the backend on port 8000 and retry the connection. A failed startup request preserves the selected campus for a retry.
- **Job is no longer tracked** â€” Check Report Center for a saved result. A server restart or in-memory history eviction can remove the job status. If no result was saved, rerun when the service is ready.
- **Solver unavailable** â€” Install the project's optimization extra into the same environment used by Uvicorn.
- **Incomplete or unavailable recovery** â€” Review Problem World and the active restrictions. Partial recovery can contain verified reservations and unresolved sessions.
- **Generation fails** â€” Check that every cohort's requested session fits available rooms and eligible faculty. Revise the draft and try again.
- **Image rejected** â€” Use a still JPEG, PNG or WebP under the byte and pixel limits in the Campus Builder guide.
- **No report runs** â€” Check selected campus and date filters. Current World reports can be generated without a scenario.

## Local security review

The reviewed database paths use bound parameters for user-supplied values and foreign keys for scoped relationships. Report lookups validate campus and scenario ownership. Uploads use generated IDs and decode and resize accepted images. CSV text protects against formula prefixes. HTTP errors expose structured messages, and CORS is configured for one explicit frontend origin. The repository inventory contained no tracked database, private image, environment, or common key files in the audited extensions. SQLite sidecar files are ignored.

**Major for public deployments** â€” The local workspace has no production administrator authentication or durable job queue. Keep the demo bound to loopback.
**Minor for the demo** â€” Dependency deprecation and lazy 3D bundle size warnings remain. FastAPI's optional interactive documentation uses its default externally hosted assets.
**Future** â€” Add institutional identity, durable workers, real-campus import validation and performance telemetry.
