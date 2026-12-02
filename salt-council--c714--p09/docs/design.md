# The Salt Council · 盐井议约

A six-week, solo strategy game about governing a fictional estuary. Choose one public work each week. Salt extraction brings immediate income and soil debt next week. Irrigation protects harvests and the levee mitigates incoming surges. A three-seat council votes after each fortnight. The design assumes short, repeatable sessions and readable deterministic consequences. The game is a fictional system with ordinal values.

## Four directions considered

| Direction | Composition and interaction | Tradeoff |
|---|---|---|
| Basin atlas (selected) | Warm paper, dark serif headings, wide field illustration, annotated landscape paired with the order sheet. Pick a work and see its site, then convene the council. | Keeps land, public works and consequences in view. Map includes the same action choices as the order sheet. |
| Petition table | Three large character portraits in a woodcut triptych, rust and ink, each advancing a petition. | Gives villagers a voice but subordinates soil and forecasts. |
| Tide machine | Indigo circular brass gauges around a central tide clock, rotary controls on a narrow surface. | Good for timing. Crop and vote targets need too many other instruments. |
| Assembly minutes | Plain white broadsheet with columns, typography-led turn transcripts and votes in red margins. | Clear audit trail but a weak first decision. Use the ledger as a secondary view. |

Use illustrated horizontal landforms, green fields, pale mineral pans and a dark teal levee as the focal geography. Red-oxide signals the selected order and primary button. Numerals and report metadata use monospace, titles use book serifs, compact labels use system sans. Preserve keyboard focus and native dialogs. No animation is necessary to understand a changed state. A small screen shows the same controls and illustration in one vertical document.

## V0 spike scope and stopping rule

Before building the interface, enumerate every six-order sequence on independent sample seeds. Require a win and loss on each sample seed and check that extraction affects later harvest through stored debt. If any sample has no winning or losing sequence, tune or simplify before building the screen. Treat these as playability checks on enumerated seeds only.
