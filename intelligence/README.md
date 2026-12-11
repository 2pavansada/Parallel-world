# Phase 3A campus intelligence

The default backend runs the offline `CampusIntelligence` adapter. Campus content is deterministic for a fixed configuration and seed. The default seed is 2026. Each generation receives new persistence IDs, while the content checksum excludes those IDs. Geometry is conceptual and uses meters. Building origins and navigation nodes are global, room rectangles are building-local, and floor elevation increases by 3.5 meters per floor. Navigation distances are Euclidean segment lengths, including the vertical extent of stair connections.

Baseline construction places each cohort on its home floor with its own primary rooms and teaching group. It spreads lectures through the week, uses compatible contiguous slot pairs for labs, and derives the baseline verification from the actual reservations. Faculty availability covers the weekly teaching window for the synthetic roster, with a five-period daily limit. The independent check rebuilds occupancy, resource constraints, and faculty workload from the dataset and assignments.

The supported English grammar includes:

- Close room A-101 on Monday during periods 1 to 3.
- Close floor 2 of building B on Tuesday and Wednesday.
- Close building C on Friday.
- Make faculty-cse-001 unavailable on Monday.
- Reduce the capacity of room A-101 to 30 students on Monday.
- Close all academic buildings for the entire academic week.

Join multiple complete statements with semicolons. A named day without periods means the whole academic day. Missing dates, uncertain entity names, and invalid windows return clarification. Confirmed scenarios can also be submitted through the structured API.

Simulation derives effective restrictions per resource and slot. A closure takes precedence over capacity limits, and the lowest cap wins when several apply. The Problem World releases the complete reservation of any affected session, including a lab affected during its second period. It retains historical findings alongside active findings. Utilization uses distinct occupied available room-periods. Walking distance remains unavailable in this phase.

## Phase 3B recovery

Install the project's `optimization` extra to enable the pinned OR-Tools CP-SAT solver. The engine runs locally and supports `minimize_disruption` and `minimize_walking`. Both start with schedule recovery. The walking strategy then considers room reassignments as described in the [movement guide](../docs/movement.md). The API returns `503 OPTIMIZATION_UNAVAILABLE` if the solver cannot be imported.

The optimizer first tries to recover affected sessions while fixing original unaffected assignments. If that fails to recover every session, it expands to all sessions within the remaining time. At each eligible session and start slot, the model selects a room and an instructor separately. It enforces occupancy over every period and the faculty daily-period limits. Integer objective weights make recovering one session outweigh every possible assignment change, and preserving one unaffected session outweigh all room, start-slot, and instructor changes.

The verifier rebuilds conflicts and occupancy from returned assignments before a solution is exposed. A complete solution schedules every session and a partial solution schedules at least one session with zero hard violations. A proof from the unrestricted model can establish infeasibility. Budget exhaustion can return unknown or a verified incumbent. If search returns no incumbent and time remains, the deterministic fallback can preserve independently verified surviving bookings and labels that result heuristic. Runtime includes engine search and verification. SQLite persistence and the backend's final verification are outside the engine timing.
