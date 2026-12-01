# Design record

Registered slot P10, category A. The creative proposition is to compose a coherent field as a printable two-ink image. Moving a point changes geometric path differences across the plate. The artist can revisit exactly one captured instant. Artistic value is a design hypothesis. No user interviews or print-shop trials were conducted.

## Reference checks, 2026-12-01

| Directly inspected reference | What informed the design | Where Ripple Plate diverges |
| --- | --- | --- |
| Falstad's [Ripple Tank directions](https://www.falstad.com/ripple/directions.html), sections on source dragging, two sources, dipoles, phased arrays and presets | Position and phase deserve direct and precise controls. Authored setups demonstrate a causal relationship. | An analytical coherent field with printable colour separations; the reference models a tank with propagation, barriers, sources and richer media. |
| OpenStax [University Physics 16.5](https://openstax.org/books/university-physics-volume-1/pages/16-5-interference-of-waves), sinusoidal superposition and figure 16.24 | Equal-phase signals add, and a 180° offset cancels equal-amplitude signals along an equidistant locus. This gives an independent oracle. | Radial phase replaces the one-dimensional propagation coordinate. Output uses the signed instantaneous mean so adding sources keeps ink thresholds comparable. |
| PhET's [Wave Interference learning goals](https://phet.colorado.edu/en/simulations/wave-interference?locale=en) | Creating a two-source pattern and deliberately changing it is a concrete starting task. | Source labels, starting prints, frozen recipes and a PNG make the artifact reusable beyond the screen. |

References were read as documentation, with no claims of executing those simulations. The internal Chladni Sand Lab visualizes plate modes with sand. Here separate point sources can move freely, and deliberate relative phase creates interference nodes.

## Four design directions

| Direction | Composition, typography, surface and interaction | Decision |
| --- | --- | --- |
| Optical bench | Near-black edge-to-edge aperture, bright green traces, condensed numeric labels, minimal margins and floating sliders; drag directly on graph. | Excellent amplitude readout, less representative of ink on paper; floating sliders obscure the composition on narrow screens. |
| Pull a proof | A broad cream sheet beside a slim ruled settings rail; dark serif masthead, red italic accent, numbered plate coordinates, two flat inks. Movable registration pins and a separate print action. | Selected. The composition dominates the editor, and the physical analogy makes the distinction between print and pins apparent. |
| Stage choreography | Wide horizontal time score below an empty coloured stage, off-centre source list in large grotesk, phase handles as beats, continuously moving image. | Motion would dominate the still-print goal; horizontal beat timing also hides the spatial field on phones. |
| Constellation notebook | Small plate studies scattered down a white page, monospaced captions, faint graph grid and side-by-side variations; choose between accumulated frames. | Useful for comparison, but would require stronger version management and a smaller editable surface. |

The selected surface uses cream paper, warm black type, vermilion for editable values and indigo for one of the print inks. Headings are serif with tight tracking. Sliders, coordinate fields and native buttons retain keyboard navigation and a visible focus treatment. Explicit opt-in motion permits a stable initial print for reduced-motion users. Mobile stacks the field, starting plates, then the inspector. Purely algorithmic original imagery gives an exact recipe-to-print link.

The supplied Codex Designer skill, design-methodology and wish-toolkit references were read on 2026-12-01. The repository copy of wish toolkit supplied the procedure for comparing directions, documenting risk, and operating the product on both viewport sizes. Browser testing uses the installed Python Playwright against local Chromium. Native Canvas and hand-authored UI implement the artwork without external assets or a third-party viewer template.
