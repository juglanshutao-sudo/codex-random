# Development and press record · 2026-12-01 UTC

## Use case and references

A lettering artist preparing a small title for a print run wants two widths of the same word. The source needs to retain stroke order and geometry so that correcting a letter or changing the pen angle can generate another impression. This scenario is a design inference. The directly observed workflow is documented by Inkscape: draw with the stylus, vary nib width, angle and caps, and save a reusable brush profile. Its documented click-without-drag behavior also gave the one-point test case. No artist interview or physical print trial was conducted. [Inkscape Beginners' Guide, The Calligraphy Tool](https://inkscape-manuals.readthedocs.io/en/latest/calligraphy-tool.html)

| Reference actually studied | Design adopted | Difference and remaining gap |
|---|---|---|
| Inkscape calligraphy guide, descriptions of dip pen, width, angle, caps, stylus and single-click dots. Used Inkscape 1.4 to rasterize the finished SVGs. | Per-stroke width, angle, entry/exit controls and stationary impressions. | The studio saves explicit centerlines and pen settings. It has no stylus pressure or velocity response. [Inkscape](https://inkscape-manuals.readthedocs.io/en/latest/calligraphy-tool.html) |
| Evil Mad Scientist's Hershey Text documentation and the installed 3.0.8 extension source, including its SVG stroke-font input and text-to-path workflow. | Store editable skeletons separately from final print outlines. Original Folio has individual named strokes. | Hershey Text supports typesetting strings and fonts. Here the artist draws one composition at a time. No Hershey glyph data or source code was copied. [Hershey Text](https://wiki.evilmadscientist.com/Hershey_Text) |
| GDAL/OGR geometry reference and local GDAL 3.10.3 runtime, including convex hull, cascaded union, validity and intersection. Ran the contact-patch experiment against its GEOS-backed geometry. | Use actual polygon unions and clipping for a measurable silhouette with holes. | GDAL handles the polygon topology. Arc-length terminals, nib transforms, source format, artwork and press workflow belong to this project. [OGRGeometry](https://gdal.org/en/stable/doxygen/classOGRGeometry.html) |

All sample centerlines, artwork geometry, interface vector marks and proof composition were created for this project. UI and proof typography use locally available fonts. The project redistributes no third-party font files or reference artwork.

## Interface directions

Read the native Codex Designer SKILL and its design methodology / Wish toolkit at commit 8485e3b. Four layouts were considered before implementation.

| Organization | Benefit and decision |
|---|---|
| Full-screen pen-tablet canvas with floating tool palettes | Good for uninterrupted drawing. Naming and print-file controls would compete with pen input on small screens. |
| Stroke-list timeline with numeric point tables as the main workspace | Exact coordinates stay visible. Difficult to compare global letter shape at a glance. |
| Two-up before/after specimen gallery | Directly compares two angles. Duplicating the working surface reduces the drawing size and complicates editing focus. |
| Printer’s proof on a large sheet, named stroke inspector beside it | Selected. The silhouette dominates and the inspector maintains a stable location. On a narrow screen the proof precedes the inspector. Dark ink, muted paper, a warm red for the active nib, and a serif document title separate artifact from controls. |

Verified actual Chromium screenshots on a 1320 × 850 viewport and a 390 × 844 viewport, including a full-page narrow capture. The V1 mobile title and source actions wrapped. V3 shortens the visible file actions at phone width, preserves their accessible names and keeps the header on one row. Live node inspection shows the active letter against the complete imprint. The annotated proof was reopened in Inkscape and viewed as a PNG; both bowls, the descender, pen texture from the polyline facets and counters are visible.

## V0 · Does ink survive parallel motion and a stationary nib?

The zero-thickness baseline sweeps a line along itself. An OGR convex hull of its endpoints produced a line of zero area for both a 100-unit parallel move and a dot. A finite 20 × 2 contact patch yielded areas of 240 and 40 u² for the same cases. This selected a positive-thickness nib for production, using a 12% contact ratio. Re-run [the spike](spike.py) and compare [its original output](v0.txt).

## V1 · Reusable original and print path

Immutable source **ef8faa8**. Built the variable terminal sweeps, union, file format, command-line exports and loopback editing studio. Drew the original eight-stroke, 238-node Folio master. Generated and reopened the artwork and labeled proof. In Chromium, dragged a node, undid it, changed nib width/angle/terminal, created a new stroke, reopened a source, exported both SVGs and restored a saved document. The independent reviewer later opened both screenshots blind, exercised a round trip on an edited master and matched the results of browser and CLI byte for byte.

## V2 · Printed area and near-coincident points

Independent P16 review of ef8faa8 found two failures. A width-20 square-cut stamp centered on a paper corner reported 48 u² before clipping while the paper contained only 12 u². A long return followed by a near-coincident point produced equal adjacent cumulative distances and divided by zero; a subnormal one-segment taper also failed. Both failed in regression tests before the implementation changed, including the exact input supplied by the reviewer.

Repair **ccc1355** intersects the union with the paper and normalizes source locations at the exported six-decimal resolution before summing lengths. Eight geometry tests passed. The same reviewer independently reran the original corner, subnormal, near-coincident and cropped-loop probes at this commit. The corner and subnormal each yielded 12 u², the returning excursion yielded 108 u² and each matched a separately computed paper intersection.

## V3 · Correct an individual point without redrawing the stroke

In V1 dragging could move an existing node, but inserting a point at a particular position or placing it at an exact decimal coordinate required exporting and editing JSON. This was particularly inconvenient for the tightly packed nodes of the lowercase bowl. Added a numbered node selector, coordinate input, midpoint insertion and removal; undo covers each change. Clicking an existing node selects it without displacing it. The preview and selected coordinates stay linked. The two file actions for source persistence stay accessible on narrow devices.

Actual Chromium test chose the second node of the first o, inserted after it, set X to 134.125 and Y to 76.25, downloaded the JSON and verified that precise pair at index 2. Node count increased by one then returned to its original value after removal. Rechecked the original stroke edit/undo/draw and SVG/JSON flows. [Node inspector](node-inspector.png) · [Browser exercise](../tests/studio_smoke.py)

Final Inkscape print check reopened the shipped SVG at 1352 × 720. Its decoded alpha coverage measured **6719.354 u²** against **6719.173 u²** from the polygon union, a difference of **0.003%**. The image has transparent outer paper and fully opaque ink; the artwork and proof regenerate byte-for-byte in the tested environment. Remaining constraints include fixed nib angle within a stroke, sampled polylines, one ink color and no physical print test.
