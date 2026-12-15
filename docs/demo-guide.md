# Five-minute jury demonstration

Before judging, launch the local services using the README. Open the seed-2026 campus and save a verified A-101 recovery run. Also keep the controlled mixed-capacity campus and a verified utilization run available if you want to show room fit.

| Time | What to show |
|---|---|
| 0:00–0:35 | Introduce the disruption problem. Open the Current World 3D twin, switch to 2D, and select A-101. |
| 0:35–1:00 | Open Timetable. Show the baseline and how a multi-period lab spans a single session. |
| 1:00–1:55 | In Scenario Studio use **Room closure**. Interpret and confirm “Close room A-101 on Monday during periods 1 to 3.” Inspect the Problem World restriction and affected session. |
| 1:55–2:45 | Select **Minimize Disruption** and run optimization. Explain the capacity, room type, lab continuity, and double-booking constraints while the job runs. |
| 2:45–3:30 | Show the verified result and three-world comparison. The Phase 6 replay showed 240 → 239 → 240 and zero hard violations in the recovered timetable. Read the numbers displayed by the live run. |
| 3:30–4:10 | Open Movement Explorer, select a cohort and a nonzero-distance transition, then play it. Open Resource Analytics and explain seat efficiency versus room occupancy. |
| 4:10–4:35 | Open Campus Builder and show an already prepared draft with mixed seat capacities and a reference image. Point out 2D/3D preview and verification before campus activation. |
| 4:35–5:00 | Open Report Center, select the saved run, generate Three-World Comparison, and demonstrate CSV or Print / Save as PDF. |

## Fallback

If generation or optimization takes longer than expected, select the previously saved verified run in Report Center. Introduce it as **a saved run from rehearsal**. Use the optimized report, timetable, and comparison to discuss the outcome. If the local services are unavailable, use a PDF and screenshots captured in rehearsal and label them as exported evidence. Avoid walking optimization as the main timed path. Its configured search budget is 30 seconds.

Use Scenario B for a more visible floor closure, or switch to the controlled custom campus for an example of mixed-capacity room fit. The custom run improved seat efficiency by 24.80 percentage points. The seed-2026 campus has uniform capacities within each room type, so room swaps alone provide no capacity-fit gain for the simple A-101 closure.

## PSCMR Friday classroom relocation

From the repository root, run the following once per demonstration database. Running it again verifies the same baseline. The installer creates a separate campus and builder draft. Its input uses PSCMR's saved room geometry and the five lecture rooms specified for this demonstration.

```powershell
.\.venv\Scripts\python.exe -m demos.pscmr_relocation
```

1. Refresh the application. Select **PSCMR - Friday Relocation Demo** in the top **Campus** selector. In **Timetable → Current world**, show Friday periods 4–6: Mathematics in TE-104, Programming in TE-101 and Data Structures in TE-104.
2. Click **New scenario**, enter `Close room TE-101 on Friday during period 5.`, select **Minimize Disruption**, then click **Interpret scenario → Confirm and simulate**.
3. The Digital Twin selects the affected period. Show TE-101 marked **Closed** and the building partially restricted. Click **Run optimization**. In **Comparison**, check the recovery decision, changed rooms, start slots, instructors and hard violations.
4. In **Timetable → Optimized world → Table**, read Programming's recovered classroom and instructor. **Digital twin → Friday → Period 5** still shows TE-101 closed in the Optimized World. Switching to **Current world** shows the original room available.
5. Open **Movement Explorer → Optimized world**. In **Cohort movement**, choose cohort **CSE-Y1** and day **Friday**. Select the first transition. Use **2D → Isolate** to see the corridor path and **Play movement** to follow it. Select the second transition to show the return. A same-room transition correctly shows 0 m and disables playback.
6. Open **Report Center → Timetable Report**. Choose the closure under **Scenario**, its completed **Optimization solution**, and **Optimized World** under **Report world**. Click **Generate report**. To show walking totals for that run, choose **Student Movement Report** and generate it.
