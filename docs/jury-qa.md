# Jury questions

**What problem does PARALLEL WORLD solve?**
It shows which classes a campus disruption invalidates and generates a verified recovery plan from the remaining resources.

**Why use a digital twin?**
The spatial view makes closures and rerouting visible, while the timetable identifies the operational consequences. Both use the same campus and world.

**Where is AI used? Is this machine learning?**
CP-SAT performs classical constraint optimization. Rule-based language interpretation maps supported statements to disruption events. Dijkstra computes navigation routes. The engine runs without trained models.

**Why CP-SAT? Why not manually adjust the timetable?**
Room, cohort, instructor, and laboratory constraints interact. CP-SAT searches many combinations while respecting the same rules and prioritizing recovery. Operators still choose which outcome to adopt.

**How does natural language work?**
A local grammar identifies a supported disruption type, resource, and weekday or period window. Ambiguous references require clarification. Operators review events before simulation.

**How are hard constraints enforced and checked?**
The solver models eligibility and occupancy across all session periods. A separate verifier reconstructs conflicts from assignments, checking capacity, type, qualifications, availability, workload, double bookings, and continuity before persistence.

**What if no complete solution exists?**
The app can display verified partial recovery with unresolved sessions. An infeasible or unavailable run has no usable Optimized World. A feasible solver status does not certify a global optimum.

**How is walking distance calculated?**
Dijkstra finds shortest routes through modeled corridors, stairs, entrances, and outdoor links. Weekly campus totals weight representative route metres by cohort size. Cancelled sessions and missing routes limit comparison coverage.

**How is utilization calculated?**
Room occupancy divides occupied available room-periods by total available room-periods. Seat efficiency divides student-periods by effective capacity in occupied room-periods. A lab contributes each occupied period.

**Can this work offline or on a real campus?**
The installed core workspace runs on local services. Campus Builder can represent bounded customized campuses. Real institutional deployment would require validated source schedules and geometry, access control, and operational testing.

**Can a photograph automatically generate an accurate building?**
The photo is a reference and can suggest a color. The administrator enters geometry, rooms, capacities, and periods. The resulting model is procedural.

**What are the limits and scaling options?**
Generation uses a weekly calendar and supported corridor template. Secondary strategies refine rooms for a fixed recovered schedule. Larger deployments could use imported institutional data, durable workers, load testing, and dedicated access control.

**How does it differ from conventional timetable software?**
The same workflow combines scenario isolation, spatial impact, constrained recovery, independent verification, movement and capacity analytics, and exportable decision reports.
