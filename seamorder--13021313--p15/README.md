# Seamorder · 拼布落缝序

Start with a drawing of the finished block. Seamorder works backwards to find full-length straight seams, then numbers the joins in sewing order. A T-junction can require sewing two small patches together before adding one long patch. A five-patch spiral can leave every possible first division blocked.

![Numbered assembly diagram for Signal Flags](evidence/signal-flags.svg)

## Make a plan

Run from this directory with Python 3.8+ and its standard library.

```sh
python seamorder.py plan examples/signal-flags.json --sheet flags.svg > flags.json
python seamorder.py replay examples/signal-flags.json flags.json
python seamorder.py plan examples/framed-pinwheel.json --sheet trapped.svg > trapped.json
python seamorder.py replay examples/framed-pinwheel.json trapped.json
python -m unittest discover -s tests -v
```

Open the SVG in a browser to print the finished-face reference. Each join card shows the two pieces or previously numbered joins to assemble. Its red line is the seam for that step. The tool models joining finished subassemblies, which can require separate paper sections. The sheet is a scaled overview. Cut sizes, allowances, fold-back coverage, and machine clearance require separate pattern drafting.

Both a verified plan and a verified obstruction exit 0. A malformed block, unreadable file or invalid witness exits 2 and reports the reason on stderr. In the framed spiral the outer border peels away. The witness names the five patches that remain trapped and identifies an interior-crossing patch for each candidate interior line.

## Draw a block

Use integer lattice coordinates with y pointing up. Each ring follows its convex perimeter in either direction. You may repeat the first vertex once to close a ring and include collinear boundary points. List the intended block boundary explicitly so missing strips are detected.

```json
{"boundary":[[0,0],[2,0],[2,2],[0,2]],
 "pieces":{"Sun":[[0,0],[2,0],[2,2]],"Sky":[[0,0],[2,2],[0,2]]}}
```

The input allows 1–64 uniquely named patches, 3–64 distinct perimeter vertices per ring, and integer coordinates of magnitude at most 1,000,000. IDs start with an ASCII letter and contain up to 16 ASCII letters, digits, hyphens or underscores. Every patch must be convex, inside the convex outline and have positive area. Their interiors must be disjoint and cover the entire block. Oblique seams, reversed rings and T-junctions are supported. A valid assembly joins two finished convex units across the same complete straight edge of each. Designs requiring partial seams, inset seams, concave sections or curved boundaries exceed this model.

[Method, workflow and references](docs/design.md) · [Stage record](docs/stages.md) · [Blocked spiral sheet](evidence/framed-pinwheel.svg)

## Print a larger block

Use `--sheet block.html` to write a self-contained A4 packet and print it in a browser. Use `--sheet block.pdf` to write a PDF directly (requires Inkscape and Poppler's pdfunite). With `--sheet block.svg`, the first A4 page is the SVG. A multi-page job also writes the complete packet to `block.svg.print.html` and prints its location on stderr. Dense patterns use separate labelled locator cards for each patch. Each card places the ID beside a highlighted position on the outline. [Eight-page, 64-patch print example](evidence/strips-a4.pdf)

## Reduce dependent sewing rounds

```sh
python evidence/strips.py > strips.json
python seamorder.py plan strips.json --order min-depth --sheet strips.html > shallow.json
python seamorder.py replay strips.json shallow.json
python seamorder.py plan examples/tangram.json --order min-depth > tangram-plan.json
python seamorder.py replay examples/tangram.json tangram-plan.json
python evidence/depth_oracle.py
```

A round can join any pairs of already finished, disjoint units. The default plan peels 64 parallel strips into a chain of depth 63. The minimum-depth plan matches adjacent groups for six rounds. Both contain 63 seams. This objective measures precedence and can help organize independent work. The optimization searches a finite space and may take substantially longer than first-solution mode. Replay checks the resulting seam geometry and reports the depth. The optional search establishes minimality.
