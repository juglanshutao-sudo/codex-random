# Iteration record

## V0 · Can one cursor stack recover a sibling's origin?

**Goal.** Keep shared productions from overwriting each sibling's replacement offset. Check what happens when a letter survives several generations or disappears entirely.

**Change.** Implemented a stack traversal and a separate eager rewrite that attaches an origin list to every character. Both receive the same three grammars and depths.

**Test.** Run `python3 probes/v0.py` and compare with [the raw output](evidence/v0.json). The square, a repeated branching rule with an untouched final F, and a system with an erasing rule produced 7, 65 and 17 final symbols. All character/ancestry pairs agreed. The untouched F retained a single axiom entry.

**Remaining.** The prototype stores origin lists for every character and lacks a growth budget, turtle interpreter, source parser and publish step.

## V1 · Compile and query a complete specimen

**Goal.** Draw bounded, deterministic generations and identify the exact source of a plotted stroke.

**Change.** Added the source language, saturating terminal and work preflight, generation-limited frame traversal, separate branch-state stack, selective ancestry capture, source diagnostics, atomic SVG publication and JSON output. One specimen emphasizes nested shoots, another uses two tip symbols, and a hand-plotted fork isolates branch restoration.

**Test.** Run `python3 -B verify.py`. The [recorded result](evidence/v1.json) covers 105 oracle cases, 332 endpoint/source checks, 121 ancestry queries and 33 publication-failure checks. The square closes within 10⁻⁸. The hand fork restores its eastward heading. Three example SVGs reproduced byte-for-byte. Opened all three rendered plates after rasterization with Inkscape 1.4 and checked the branch restoration, selection marks and margins.

**Remaining.** The visible object ID is currently the bridge from illustration to query. A source inspection feature for a plate coordinate could bring L-studio's direct model manipulation closer to a static file workflow while retaining the headless CLI. Independent review is pending.
