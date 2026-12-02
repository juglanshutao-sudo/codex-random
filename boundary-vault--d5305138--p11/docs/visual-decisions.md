# Evidence figures

The primary interface is a JSON CLI. It does not need a GUI, browser or UI mockup.
For the optional exported evidence, four presentation approaches were considered:

1. A terminal-only numeric ledger preserves all exact values but hides where
   block reuse begins after insertion.
2. An object-graph diagram explains reference ownership but would not show
   empirical differences among data formats.
3. Cumulative storage curves clarify a long history but three snapshots provide
   too few observations to justify that emphasis.
4. **Chosen:** proportional chunk bands for the insertion mechanism, plus paired
   categorical bars for raw duplicate avoidance and stored bytes after compression.

All geometry comes from actual JSON outputs; colors only distinguish methods
or original/reused/new blocks. Ivory, charcoal, muted gold and deep teal keep
labels and boundaries readable. Figures explicitly state the small engineered
dataset and one-run scope. PNG/SVG exports are generated plots, not screenshots.
Actual rendered inspection is recorded in the owner report; independent visual
review remains separate from the author's observation.
