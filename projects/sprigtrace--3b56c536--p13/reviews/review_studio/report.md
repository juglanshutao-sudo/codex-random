# Sprigtrace independent release review

Project 20261201-3b56c536-P13. Reviewer /root/review_studio. Commit 0d07325c638d6d080a30adf775596d27b412fb40. Verdict **pass with one low-severity appearance defect**. Compiler semantics, source provenance, input errors and documented budgets passed.

## Open finding

**Low — long, ordinary specimen filenames produce visibly truncated titles.** I compiled winter-willow-with-long-windblown-branches.sprig with a single F. On the generated 800-unit plate the heading starts at x=36.36 with rendered width 913.6 (Inkscape 1.4). Roughly 150 units of the right end lie beyond the viewBox. The filename is below the compiler's 46-character title cap. Constrain the display width, wrap or reduce the heading during layout. The byte-identical shipped examples and their drawings are unaffected. Input and measurement commands are in probe.py and observed output in probe.txt.

## Independent observations

- Before reading project source or README, rendered and opened fen-plume.svg, fork.svg and wind-comb.svg using Inkscape and the image viewer. Fen Plume has a diagonal trunk, successive fine branch tips and a red ring on the middle trunk. Fork has three rectilinear segments, with its red eastbound arm meeting the upright at the junction. Wind Comb has irregular recurving tips plus longer gaps along the stem. The shared compass-like layout, headings, line weights and footnotes made all three readable at 550 px. The console is needed to learn a marked stroke's ancestry.
- Queried marked Fen Plume stroke 128 through the real CLI. Its delivered SVG ID points to 7:12. The ancestry goes through the axiom at 2:7, the second trunk F in line 6 at column 20, then three selections of the second F in line 7 at column 12. The recompiled SVG matches the tracked file byte for byte. Changing that doubling rule to a single F in a temporary source reduced the drawing from 240 to 170 strokes.
- My independent small grammar has two different productions supply opening/closing brackets, with a pen-up move inside. The branch stroke runs from (1,1) to (1,2), has nesting 1 and origin 4:15. The turtle returns to the fork and finishes at (2,0) after three drawn strokes. The unchanged terminal retains its generation-1 ancestry at requested depth 2. An erasing production at depth 64 visited one symbol and produced zero terminals and zero strokes.
- Terminal-doubling at depth 64 failed promptly with the 100,000 final-symbol budget. A length-16,000 axiom of unary replacements hit the separate 1,000,000 visit budget. Oversize UTF-8 input, a closing bracket originating in a rule, and a missing selected stroke each returned exit 2. All five failed inputs left an existing SVG byte-identical. The supplied verifier also returned 105 oracle cases, 332 endpoint/source checks, 121 queried paths and 33 publication-error checks.
- The Nature of Code teaches separate generations and turtle interpretation, L-studio documents producing plant models from source files, and Python's turtle documents explicit heading and position. These motivate an illustrator's source-tracing task. The ability to locate a particular generating character was demonstrated locally. Artist adoption and performance on external grammars were not measured. [Nature of Code](https://natureofcode.com/fractals/) · [Algorithmic Botany](https://algorithmicbotany.org/lstudio/whatis.html) · [Python turtle](https://docs.python.org/3/library/turtle.html)

## Reproduction

Linux 6.18.64 x86_64, CPython 3.12.14, Inkscape 1.4 (e7c3feb100). Ran from a local git archive of the exact commit. The reviewer probe embeds every argument and checks the entire expected failure set.

```sh
cd /tmp/reviewstudio-0d07325/projects/sprigtrace--3b56c536--p13
for f in examples/*.svg; do inkscape "$f" --export-type=png --export-width=550 --export-filename="/tmp/reviewstudio-0d07325/$(basename "$f" .svg).png"; done
python -B verify.py
python -B /workspace/scratch/reviews/P13/review_studio/probe.py
```

I opened the three temporary renders with view_image. The original verifier output is in verifier.txt. The repeatable temporary-file probes and raw output are in probe.py and probe.txt. All project source and tracked example files were left intact.
