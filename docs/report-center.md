# Report Center

Open Report Center and choose a campus. The scenario date range filters saved scenarios by creation date in the browser's local time. Choose a scenario and an explicit optimization run. Older runs and runs with unavailable recovery appear in the same selector. Current World reports are available as soon as a campus exists.

Choose a report type and its applicable filters, then select **Generate report**. Changing a selection clears the previous preview and exports. Timetable period filters include any session occupying that period. Timetable rows show one complete block per session. Movement day filters scope the transition table, while the summary keeps its labeled daily and weekly windows. Comparisons and executive findings use campus-wide totals.

**Download CSV** exports the selected preview table, with UTF-8 encoding and spreadsheet formula protection for text cells. **Print / Save as PDF** opens the native print dialog with an A4 report layout. The timetable uses landscape orientation. Each preview records the display campus, generation time and applicable scenario, solution and world identifiers.

The report API list and snapshot endpoints are read-only and enforce campus and scenario ownership when resolving historical records. Report analytics reuse existing timetable, conflict, resource and movement calculations. The existing local access model still applies. The scenario and run selectors cover records persisted to SQLite. Failed jobs that never produced a saved solver outcome do not appear in the history.

