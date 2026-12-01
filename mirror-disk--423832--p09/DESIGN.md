# Print design and acceptance

This is slot P09, owned by /root/p09. The visitor's first action changes an actual group generator or the seed drawing. Each accepted image belongs to the orbit of a single master in the open unit disk. Success requires an editable seed, multiple mirror systems, reflection-depth control, duplicate and size accounting, an ordinary vector print, and continued editing from that print.

## Four directions considered

| Direction | Type, layout and surface | Interaction | Decision |
|---|---|---|---|
| Oceanic woodcut proof | Italic serif caption, low text density, a broad stippled warm proof sheet with a tight, dark circle and opaque flat inks | Choose a chamber and cut a fish on the master block | Chosen. Asymmetric tails, fins and eyes make handedness visible at a glance. |
| Teaching compass | Upright labeled points, white diagram with a thick cobalt compass arm and open geometric margins | Construct a mirror with two endpoints | Better for a single reflection. A geometric drawing would compete with the print. |
| Stained-glass window | Black leaded seams, jewel-colored glass, tall narrow framed art, small margin label | Illuminate one facet of the chamber at a time | Seams would dominate the reflected seed. |
| Animated shadow theatre | Black stage, illuminated silhouettes and a slim timed cue strip | Reveal one reflection on each beat | Timing would slow edits and make static print quality secondary. |

Controls use solid dark fill for the chosen side count and a tick plus enclosing border for the selected palette. The print's salmon and mineral green alternate by reflection parity. Shapes, fins and the glint in each eye were drawn for this project. Small impressions have fewer hatch marks, reserving the detailed cuts for sizes where they remain distinguishable. The page uses local font fallbacks and contains no autoplaying motion.

## Stages

**V0.** In one Node run, build all three mirror systems to depth five. Stop and revisit the representation if double inversion error exceeds 1e-13, hyperbolic distance residual exceeds 1e-12, or nonunique center keys survive the traversed graph. Adjacent inversion circles and the disk boundary must meet orthogonally. The pilot passed with a maximum involution error of 3.38e-16. The pentagonal system produced 441 centers, 140 culled motifs and 225 suppressed repeated center visits. Raw comparisons are in [v0.txt](evidence/v0.txt), and the pilot is executable as [geometry.cjs](tests/geometry.cjs).

**V1.** Three regular right-angled chambers, zero to five expansion layers, three palettes, seams, three deformable control points and editable SVG round trips. At 1360 × 850 the opening plate had 166 visible motifs. The 390 × 844 touch run edited an anchor. An exported six-mirror document retained its palette, guides and keyboard modification after a reload. A malformed SVG left the previous print intact. See [browser output](evidence/v1.txt) and the [desktop](evidence/v1-desktop.png), [phone](evidence/v1-phone.png) and [editor](evidence/v1-editor.png) captures.

**V2.** In the independent screenshot review, the reviewer could see reflection symmetry but could not identify the parent of a particular fish. The direct browser review confirmed this gap and showed that all 168 checked paths already survived the V1 round trip. Added the on-plate trace control, shortest-word labels, a sampled geodesic thread through chamber centers, the last actual mirror segment, and parent/previous/next navigation. A leader moves the head control clear of the eye. The file opener now explicitly names SVG, and export feedback appears at the bottom of the viewport. Checked a two-step path and two parent steps. The exported SVG contains artwork and editable metadata while the trace overlay stays in the editor. [Revised plate](evidence/final-trace.png)

**V3.** Shape handles express only one predefined fish. Added three-ink freehand drawing and a blank-block option. A mark's outline is built before geometric transformation, so its two sides bend and scale independently. Undo removes the most recent stroke. Earlier V1 metadata can reopen with the original fish and no extra strokes. In a Chromium exercise, a hand-drawn line and separate dot produced the [custom vector print](demo/hand-drawn.svg). All 705 generated path strings in that six-mirror print, including seams, matched after a reload and import. The focus and touch-drag tests also passed. [Final output](evidence/final.txt)
