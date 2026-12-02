# P09 V1 functional review — /root/p12

Reviewed V1 ffb9d2e in a separate Chromium session after recording the screenshot-only review. I selected seven mirrors, one layer and seams, opened the motif, moved the lower-fin handle five arrow strokes to the right, closed the editor, downloaded the SVG, refreshed the app and opened the downloaded print. I independently compared the geometry paths before and after.

All 168 filled paths across eight fish changed after the fin edit. The download contained the expected .175 horizontal fin offset, seven mirrors, depth one and seams enabled. All 168 edited path coordinates and their order matched exactly after reopening (SHA-256 of the ordered path JSON a0c4556b441025995f5fa04ed3dc136493e336311b5d3eb48a05a523e8694b67). V1 already confirms that the downloaded print is editable in the export status message, resolving that uncertainty from the blind review.

The first-ring print lets me count the seven copies, but there is no action that connects a chosen fish to a mirror or to its parent in deeper layers. This remains the consequential gap in the requested tracing workflow. Suggested recheck after an improvement: follow a second-layer fish back through its parent, then confirm tracing overlays do not enter the exported print.

## V3 recheck

In a fresh Chromium session, I selected Trace a motif and advanced five motifs on the pentagon to “Seed → Mirror A → Mirror B”. Parent returned exactly “Seed → Mirror A”, then “Seed”. The visible ancestry and last-seam paths were absent from all 1,536 exported artwork path coordinates. The same SVG reopened with the tracing overlay off. This resolves the V1 reflection-tracing finding.
