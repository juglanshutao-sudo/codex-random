# Render observation — author self-check only

2026-12-02; codex-designer original-path method read before design. Four alternatives
are recorded in `design.md`; editorial evidence sheet selected. No browser binary
was available; this command renders the actual exported SVG using sharp, not a
browser screenshot:

```bash
node scripts/render_previews.cjs
```

Actually opened all four generated 1240-pixel PNGs with the image-view tool:
`overlap-register.preview.png`, `pending-observed.preview.png`,
`atomic-torn-read.preview.png`, `cas-racy.preview.png`.

First observation: intervals, ledger, status and witness ranks were readable, with
no overlap; unresolved lines' round caps made the dash gaps too small, labels repeated
the same ID/client, and pending ledger entries did not distinguish inferred versus
deleted. Changed SVG generation: 6-pixel butt-capped pending dashes, info-event
diamonds, concise same-client labels, explicit inferred/deleted ledger states.
Re-rendered and actually reopened the pending preview. Its timeout diamond, open
interval, witness 1/2 and deleted pending item are visibly distinct. XML controls are
sanitized while visible labels are escaped; original data stays in JSON.

Charts use recorded event positions. Circle positions are label placement, not
claims of measured linearization instants; the legend explicitly says so. Long
labels are summarized, with source JSON retained. This is an author observation,
not independent visual acceptance. The independent reviewer can inspect these
PNG/SVG files without a browser. CLI-only operation has no web interaction claim.


## V3 comparison observation

Rendered the actual retained V1 set-race formal and dependency-constrained outputs
with sharp into `artifacts/v3/formal.preview.png` and `closed.preview.png`; actually
opened both image files. The formal sheet visibly contains the orphan snapshot;
the constrained sheet retains both overlapping adds and the later snapshot. Labels,
JSON values and interval caps are readable with no clipped rows. Neither sheet
claims the dependency relation is a real-time edge; that distinction stays in the
reduction report and accompanying explanation. This is author visual observation,
not independent acceptance or a browser screenshot. The V1 previews are unchanged.
