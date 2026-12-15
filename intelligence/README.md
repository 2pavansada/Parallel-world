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

Simulation derives effective restrictions per resource and slot. A closure takes precedence over capacity limits, and the lowest cap wins when several apply. The Problem World releases the complete reservation of any affected session, including a lab affected during its second period. It retains historical findings alongside active findings. Utilization uses distinct occupied available room-periods. The API derives walking distances from the navigation graph.

## Phase 3B recovery

Install the project's `optimization` extra to enable the pinned OR-Tools CP-SAT solver. The engine runs locally and supports `minimize_disruption`, `minimize_walking` and `balance_utilization`. All three start with schedule recovery. The walking strategy then considers room reassignments as described in the [movement guide](../docs/movement.md). The API returns `503 OPTIMIZATION_UNAVAILABLE` if the solver cannot be imported.

The optimizer first tries to recover affected sessions while fixing original unaffected assignments. If that fails to recover every session, it expands to all sessions within the remaining time. At each eligible session and start slot, the model selects a room and an instructor separately. It enforces occupancy over every period and the faculty daily-period limits. Integer objective weights make recovering one session outweigh every possible assignment change, and preserving one unaffected session outweigh all room, start-slot, and instructor changes.

The verifier rebuilds conflicts and occupancy from returned assignments before a solution is exposed. A complete solution schedules every session and a partial solution schedules at least one session with zero hard violations. A proof from the unrestricted model can establish infeasibility. Budget exhaustion can return unknown or a verified incumbent. If search returns unknown without an incumbent, the deterministic fallback can preserve independently verified surviving bookings and labels that result heuristic. Runtime includes engine search and verification. Final verification can add overhead beyond the search deadline. SQLite persistence and the backend's final verification are outside the engine timing.

Within equal recovery and unaffected-session counts, the recovery solver minimizes changed start slots first, then counts changed rooms and instructors. For otherwise equivalent relocations, it prefers a classroom with no unaffected baseline bookings that day. This leaves teaching in rooms already in use undisturbed. No classroom is reserved as a recovery destination.

## Phase 5C resource allocation

The existing job endpoint accepts `balance_utilization`. After recovery, CP-SAT fixes the scheduled IDs, start slots and instructors, including the unresolved set for partial results. Every scheduled session can change rooms. Each candidate must match the required type and fit enrollment in every period after closures and capacity limits. Exactly one room covers a whole session. At most one session uses a room in any period. The verifier checks the resulting timetable independently.

For each occupied period let s be effective capacity minus enrollment. For the fixed timetable minimize these quantities in order.

1. Total unused seat-periods U = sum(s).
2. Squared slack Q = sum(s²), which discourages concentrating empty seats in a few classes when U ties.
3. Room changes R relative to the baseline.

The integer cost is `(U * (B + 1) + Q) * (N + 1) + R`. B sums the maximum Q contribution per session and N counts scheduled sessions. Each weight dominates every lower priority. The incumbent bounds this cost and supplies the solver hint. The API reports U as `objective_value`. The room stage shares the recovery deadline and keeps the verified incumbent if time runs out without a usable candidate. A solved room subproblem earns at most feasible status for the overall strategy because it fixes the recovery schedule. Recovery completeness and independent verification remain separate. Walking distance is measured independently.

World metrics include per-room and overall weekly counts under `resources`. Older stored worlds receive these counts when read. Room occupancy divides distinct occupied available room-periods by all room-periods without a closure. As before, a zero capacity limit does not constitute a closure. Seat utilization divides enrolled student-periods by effective seat-period capacity in occupied rooms. Both ratios are percentages and return null for zero denominators. Each lab period contributes separately. Filtered charts sum counts before division. Low occupancy is relative to the selected inventory. Comparisons require complete matching session identities and student-period totals.

Seed 2026 has uniform capacity within each room type. A closure with no capacity reductions cannot improve seat efficiency by swapping equivalent rooms. The mixed-capacity fixture in `tests/test_optimization.py` exercises genuine room-fit improvements without changing the generated dataset.
