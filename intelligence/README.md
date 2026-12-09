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

Phase 3B will implement optimization. Until then, the default API returns `503 OPTIMIZATION_UNAVAILABLE` before queuing optimization work.
