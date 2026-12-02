# Workshop observations · 1 December 2026

These observations come from public first-hand instructions and reference documentation read on the date above. No interviews or physical workshop trial were conducted.

| Work and inspected passage | Direct observation | Decision and difference |
| --- | --- | --- |
| T. J. Potter, *Instructions for a 5-strand Flat Braid #2*, both hand passes and the repeat instruction. [Tutorial](https://www.seekyee.com/Slings/howtos/5strand2.htm) | A right-hand pass crosses the nearest cord over and the next under. A mirrored left-hand pass follows. The maker describes difficulty keeping the pattern orderly with some materials. | Transcribe this pair of hand passes to four adjacent generators. The test checks each over/under identity against the stated hand moves, including the transfer of E between hands. |
| Laverne Waddington, *5-strand flat braid*, setup, change of hand grouping and zipper-pull application. [Tutorial](https://backstrapweaving.com/tutorials/tutorial-5-strand-flat-braid/) | The maker gives the five cords different colors while demonstrating, uses changing groups of two and three, and also shows a sample with only four colors. The text notes that doubled ends can be handled together as one cord. | Persistent letter tags accompany yarn-color names on every sheet. A cord may represent a bundle handled as one. Distinct labels allow matching colors without relying on vision alone. |
| Joanna Lewis, Cambridge NRICH, *Plaiting and Braiding*, three-strand setup, periodicity questions and numerical instructions. [Article](https://nrich.maths.org/articles/plaiting-and-braiding) | The exercise asks learners to anchor cords, inspect when the bottom order returns, and pass a written recipe to a friend. Its suggested signed numbers count how many cords one passes. | Carry left-to-right orders across leaves and include human-readable movements. Knotfolio's signed integers identify a pair of adjacent **positions**, so a long physical move expands into several numbers. |
| SageMath, *Braid groups*, signed generator examples and the plot method's orientation, per-strand color and under-crossing gap. [Reference](https://doc.sagemath.org/html/en/reference/groups/sage/groups/braid.html) | The manual exposes word lists, individual strand colors, orientation and a visible gap for underpasses. Its reverse operation explicitly reverses the word order. | Preserve the submitted word on paper; show the interruption around the lower cord. For the undo score, reverse the word **and** change each sign. Per-cord logs and a physical starting arrangement add workshop information. |

## Input provenance

The four symbols in [potter-pass.json](inputs/potter-pass.json) are our numerical transcription of the first two described hand passes in Potter's tutorial. With A–E left to right, E crosses over D, then under C. A crosses over B, then under E. The expected end is B E A C D. Colors, names and the serialization are original. The linked author's words, illustrations and photographs are not embedded.

The [Undertow score](../examples/undertow.json) is an original 28-crossing composition for five labeled cords. Flood advances from both margins, Slack water breaks the rhythm and carries a turn over the page seam, Ebb restores the outer-pass pattern, and Landfall ends off the starting order. The project includes no third-party art, data tables or fonts. PDF readers use fonts embedded by the installed renderer; SVG files request locally available typefaces.


## Recovery comparison

NRICH asks how often the bottom of a plait repeats its appearance. The V3 recovery example gives that question an operational test: the same five labeled ends occur at two distinct positions, with different visible last crossings and different next moves. The finder retains both until the maker supplies another observation. Waddington's four-color, five-strand example motivates tagging the physical identities before using the finder. A software-generated bookmark records the selected state of the score. Actual handling of a partially braided sample was outside the available workspace.
