# Drawing the box before cutting it

Changing the inside width moves the finger boundaries on the four affected panels, updates the sheet bounds and revises the assembled outside size. The difficult assumption was that all three panels at each corner could agree on ownership. See the pretest in evidence/v0-plan.md and the independent spatial reconstruction in tests/solid.mjs.

| Direction | Structure, emphasis, material and tradeoff |
| --- | --- |
| Selected • drawing board | Broad graph-paper cutting sheet and a narrow instrument shelf. Bone paper, spruce ink and one apricot selection keep all six shapes legible. Input fields and outside measurement sit together. Requires a vertical stack on phones. |
| Assembly manual | A vertical procession of exploded layers, with dimensions in the margin like a black-and-white parts manual. Shows the six faces' roles well but requires scrolling to confirm all exported pieces. |
| Dark CAD cockpit | A fullscreen charcoal viewport, cyan dimensions and floating inspectors. Strong focus on geometry, but overlays conceal narrow panels on small displays. |
| Swatch book | A spread of six cream cards with inset joint magnifiers and terracotta trim. Easy to inspect one seam, but card sizing conceals the relative footprint of the six pieces. |

The chosen sheet uses a Georgia title and face names, system sans for controls, system monospace for dimensions. An 8 px rhythm and the restrained gridded canvas separate the displayed preview from the unlabelled exported artwork. Selection has both a colour and a named picker. Keyboard users can reach the picker, numeric values, view toggle, reset and download. The preview changes directly without animation. The complete sheet and assembly share a viewport so switching views retains the controls. Stock footprints and icon paths were drawn in this project. Direction comparison follows the public [Wish design method](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3).

In V3 the stock controls sit directly below the panel inspector. The default view still fits the design itself. Enabling stock adds a dashed material boundary at its actual aspect ratio, physical size fields, rotation control and numbered sheet selector. When a single panel exceeds usable stock, the error reports its name and required dimensions next to those fields. The boundary, annotation and selection colour belong to the preview; the actual output contains the assigned cut contours only.
