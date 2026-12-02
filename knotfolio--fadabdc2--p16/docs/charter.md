# Knotfolio · project 625

Owner: P16, batch 20261201-fadabdc2. A pattern author should be able to hand someone a score for a free, flat braid, follow it on paper with both hands intermittently occupied, stop at a sheet boundary, and recover the exact order of colored or labeled cords when unbraiding. The creator artifact is the printed score.

The planned path is a local JSON score → signed adjacent crossings → an ordered ledger and per-cord trace → A4 SVG leaves, including a return folio whose first row starts at the actual finish. Separate short named sections with repeats make patterns editable. A fixed-width chart and repeated endpoint badges should carry an identity unambiguously across a page turn. Every crossing is paired with a plain hand instruction so a black-and-white reader can work from the sheet. PDF assembly is useful for queueing a whole direction at once.

The demanding target is exact, legible work across hundreds of crossings, including partial last pages, sections that overlap page breaks, repeated material colors, asymmetric returns and empty words. A score with an incorrect declared end order should fail before any output is published. The tests will replay crossing roles, check braid relations against a separate algebraic observer, recompute unbraiding, inspect page handoffs, compile a real tutorial exercise, and rasterize actual exports. Physical tension, sizing, closures, and topology classification are outside this score's model.

The core uncertainty is whether pagination can silently restart strands or drift horizontally. V0 isolates that before laying out a complete sheet. V1 delivers a runnable compiler, source-derived exercise, original demo, exported instructions and independent checks. V2 is reserved for review, and V3 for work justified by that review and reference comparisons.

Creator evidence and references: T. J. Potter's five-strand flat-braid instructions, Laverne Waddington's five-strand finishing tutorial, Joanna Lewis's NRICH article, and SageMath's braid-plot and word conventions. More detail and source dates appear in the evidence directory.
