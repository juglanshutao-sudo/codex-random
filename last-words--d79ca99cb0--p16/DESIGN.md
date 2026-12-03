# Last Words · atelier brief

The poet writes towards a sequence held at the right margin. A proof puts the authored poem next to the line reconstructed from its terminals, retaining source spacing and source stanza breaks even when the poet changes the new poem's stanza divisions.

## Need and precedents

Peter Kahn gives participants a sequence of actions in an actual Young Poets Network challenge. They choose a striking line, credit its writer, place its words vertically and draft into them. Published outcomes and a classroom resource accompany the challenge. This documents an activity with practitioners. It does not establish demand for this particular app. The editable right margin and a visible source credit serve that activity. [Poetry Society workshop](https://ypn.poetrysociety.org.uk/workshop/what-is-a-golden-shovel-with-peter-kahn/)

The Poetry Foundation's glossary highlights the borrowed words in its worked excerpt. That makes the relationship legible to a reader. Here the same typographic distinction remains in the print proof, and each numbered source unit can be inspected in the writing desk. [Poetry Foundation glossary](https://www.poetryfoundation.org/education/glossary/golden-shovel)

The Academy of American Poets compares several interpretations including Kimiko Hahn's change of terminal punctuation in a response to Yosa Buson. Its examples separate an old passage's context from a new poem's voice. The application keeps the original marks in the extraction, while allowing the poet to revise the surface ending. [Academy of American Poets](https://poets.org/glossary/goldenshovel)

The batch lead distinguished Returning Words, a six-word cyclic sestina construction. Here a poet chooses an arbitrary sequence and independently authors one line per unit. These editorial resources do not provide persistent working copies or a selectable Chinese word boundary in the consulted pages. The bundled works and source passages are original compositions for this edition.

## Four designs before implementation

* A theatre teleprompter could expose one large line on black at a time. The poet would lose the pacing of neighbouring lines.
* A map could connect source and surface with coloured arcs. Long works would require panning to write.
* A pile of draggable slips could give each draft independent scale and position. Position would obscure the fixed end-word order.
* A two-column letterpress galley has a cream page, serif manuscript, staggered stanza spacing and a claret terminal margin. An adjacent source slip identifies the text used. The poet can see the fixed sequence and hear the entire stanza. Selected.

Use compact neutral sans-serif for controls, serif for the manuscript, 48–58 px title, 18–22 px lines; narrow screens reflow the source and revision controls in document order. Keep controls reachable by keyboard, show the selected line and its source position, and provide a touch equivalent to keyboard editing.

## Acceptance

The first risk is word-boundary fidelity across alphabets, punctuation, repeated words, empty lines and combining marks. Budget one Node prototype and a repeatable fixture. Stop if explicit boundaries can bisect a grapheme or if an extracted string differs from its unmarked source. V1 must then draft fresh text, transpose line bodies without changing terminal order, change stanza grouping and punctuation, reload a saved file, survive an invalid import and produce both readings in text and a printable page. Exercise the real controls in Chromium on desktop and phone.
