# Margin Anchor

Carry editorial annotations to a revised plain-text edition. Margin Anchor checks the quotation and its original position, finds literal candidates in the new text, then exports confirmed annotations with updated Web Annotation selectors. A JSON ledger keeps every original annotation, the evidence behind each decision, and the SHA-256 digest of both snapshots.

## Try it

Requires Python 3.9+ and its standard library. Run from this directory. No installation or external service is required.

```sh
python3 -B margin_anchor.py compare examples/nicolay.txt examples/hay.txt examples/annotations.json \
  --old-source https://www.loc.gov/exhibits/gettysburg-address/ext/trans-nicolay-copy.html \
  --new-source https://www.loc.gov/exhibits/gettysburg-address/ext/trans-hay-draft.html \
  --out comparison.json

python3 -B margin_anchor.py export comparison.json --out annotations-hay.json
python3 -B verify.py
```

The two excerpts reproduce the first two paragraphs of the Nicolay and Hay transcriptions of Abraham Lincoln's Gettysburg Address. The four editorial annotations are original demonstration data. Two attach successfully. The two-word spelling of “battle field” disappears. Another quoted phrase survives, but the quotation marks specified in its original context disappear. That item stays in review. See the actual [review ledger](evidence/gettysburg.json) and [exported annotation page](evidence/confirmed.json).

## Record an editorial decision and reopen it

In the historical example the equality clause still has exactly one occurrence, at code-point interval [153, 178). Its quotation marks changed. A demonstration editor read both opening sentences and decided the existing note about those marks belongs on the surviving clause. The automatic ledger still records the original contextual conflict.

```sh
python3 -B margin_anchor.py decide comparison.json --item 3 --start 153 \
  --reviewer 'Demonstration editor' \
  --reason 'Both copies contain the complete equality clause in the opening sentence. The missing quotation marks are exactly the change this note tracks.' \
  --out equality-decision.json

python3 -B margin_anchor.py compare examples/nicolay.txt examples/hay.txt examples/annotations.json \
  --old-source https://www.loc.gov/exhibits/gettysburg-address/ext/trans-nicolay-copy.html \
  --new-source https://www.loc.gov/exhibits/gettysburg-address/ext/trans-hay-draft.html \
  --decision equality-decision.json --out reviewed.json

python3 -B margin_anchor.py export reviewed.json --out reviewed-page.json
```

Choose an explicit candidate from a `review` or `ambiguous` row. Both `--item` and `--start` are zero-based. To see candidates beyond the displayed limit, rerun the original comparison with a larger `--candidate-limit` and create the receipt from that evidence. A deleted quotation has no candidate. Replaying a decision never creates a substitute for it.

Keep the original snapshots, annotation input and decision files together. Each receipt records the editor's stated name and reason, candidate interval and context, source IRIs, raw source SHA-256 digests, and a content digest of the automatic comparison. Reopening rebuilds the comparison before accepting a receipt, then reads every exported quote and range against the revised text. If the snapshots or annotation evidence change, inspect the new comparison and make a fresh decision. Duplicate decisions for the same item are rejected. Multiple editors may decide different items by supplying `--decision` more than once. The derived page retains input order.

The digest detects accidental edits. Reviewer identity is self-declared; an audit requiring authenticated authors must verify its records separately. The example keeps two automatic confirmations and one explicit editor confirmation. Its lost quotation remains in the ledger. [Saved editorial receipt](evidence/gettysburg-decision.json) · [Reopened review ledger](evidence/gettysburg-adjudicated.json) · [Exported adjudicated page](evidence/adjudicated-page.json)

## Reading the ledger

| Status | Meaning | Editor's next step |
| --- | --- | --- |
| confirmed | Original target verified. A unique literal in both snapshots agrees with its supplied context, or a contextual witness isolates the same occurrence in both. An unchanged snapshot can reuse its verified position. | Inspect the selected span and use the exported page. |
| editor-confirmed | An editor explicitly chose a verified literal candidate. The row retains its automatic status, evidence, reviewer and reason. | Inspect the decision and export the adjudicated page. |
| review | One literal survives, but identity evidence is insufficient or conflicts with the supplied context. | Compare the original and candidate excerpts. |
| ambiguous | Multiple new occurrences compete. | Compare the candidates and record the intended start with `decide`. |
| lost | The exact old quotation is absent. | Find the revised wording, if any, before attaching anew. |
| ambiguous-origin | A quote-only target identifies several old locations. | Add an old position or discriminating context and rerun. |
| invalid / foreign / unsupported | Invalid original selection, different source, or selector semantics outside this profile. | Inspect the reason and original annotation. |

Candidate offsets are ordered as they occur in the text. Supply `--candidate-limit N` to change the number of excerpts per annotation (default 12). Counts cover all occurrences, including overlapping ones. The selected span appears separately even when outside the displayed window. Automatic decisions use literal and contextual evidence in both versions. Equal evidence never gets resolved by choosing the closest old offset.

The bundle contains independent `old` and `new` source identities and raw byte hashes, status totals, one review record per input item, and an exportable page. The page ID is deterministic for the confirmed payload. An empty confirmed set produces a null page. The export command explains this condition. Omit `--out` to stream JSON to stdout. Summaries and errors go to stderr. Exit 0 means the comparison ran, including when items need review. Exit 2 indicates a command, input, or I/O error. Named outputs are created only as new files.

## Input profile

- Supply one Annotation, a JSON array of Annotations, or an AnnotationPage. Each supported annotation has an absolute IRI id and a single SpecificResource target with a source IRI. A missing context implies the standard compact vocabulary in this local input profile. Explicit contexts must use the standard W3C context. Source identifiers are supplied by the operator and must agree exactly with the original targets.
- A target may have a TextQuoteSelector with a nonempty exact string and optional prefix/suffix, a TextPositionSelector, or one of each. For position-only input, the original snapshot supplies the literal. With both selectors, all of the original evidence must agree. Additional selector types, target identities, scope, state, refinements or multiple targets require separate handling. The tool leaves these items in the ledger.
- Use UTF-8 plain text in logical order. A leading UTF-8 BOM is removed and CRLF/CR become LF before indexing. Offsets count Unicode code points from zero, with the end exclusive. Combining marks count individually. Canonical composition, markup removal, HTML entity decoding, case folding and PDF extraction must already match how the producer generated its plain text. The program performs no grapheme segmentation.
- Confirmed records keep authored metadata, IDs, and bodies. Each new target contains both the position and fresh contextual quotation. The output is a standalone AnnotationPage with a content-derived IRI. The JSON ledger contains the original annotations, including bodies and their original selectors.
- When identically worded passages survive with identical context, textual evidence alone cannot distinguish a replacement from a move. There is no inference for paraphrases. Each annotation currently scans both in-memory snapshots, which suits articles and chapters. Repeated short quotations can have many occurrences.

## Evidence and sources

- [Engineering charter](docs/charter.md), [stage record](docs/stages.md), and [verification code](verify.py).
- The W3C specifies code-point positions, an exclusive end and retention of multiple indistinguishable matches. The implementation tests Examples 23 and the alphabet example in §4.2.5. [W3C Web Annotation Data Model](https://www.w3.org/TR/annotation-model/)
- Hypothesis combines location, context and fuzzy quoting. A report from its issue tracker shows a surviving duplicate can receive an annotation for deleted text. Another reproduces a repeated prefix requiring the suffix for disambiguation. These are observed failure modes. The decision to export only verified exact targets is our editorial design choice. [Hypothesis design](https://web.hypothes.is/blog/fuzzy-anchoring/) · [Lookalike report](https://github.com/hypothesis/client/issues/7571) · [Suffix disambiguation](https://github.com/hypothesis/product-backlog/issues/1022)
- Apache Annotator describes separate selector generation and matching. Every exported selector is read back against the new snapshot, and the tests check the positions a second time using plain string slicing. [Apache Annotator, fixed revision](https://apache.googlesource.com/incubator-annotator/%2B/ae3c0c9471e02e4186d38325a3d8ef6363d06bda/README.md)
- The two historical speech excerpts are from the public-domain work of Abraham Lincoln, transcribed by the Library of Congress. Examples retain the exhibit's displayed punctuation, join paragraphs with a blank line, and end with LF. Source IRIs identify the exhibited transcriptions; the local inputs are identified precisely by their byte hashes. The HTML pages themselves are outside the input profile. Examples 23 and the alphabet test are drawn from the W3C recommendation and credited there. The remaining test data is original. [Nicolay transcription](https://www.loc.gov/exhibits/gettysburg-address/ext/trans-nicolay-copy.html) · [Hay transcription](https://www.loc.gov/exhibits/gettysburg-address/ext/trans-hay-draft.html) · [W3C document license](https://www.w3.org/copyright/document-license/)
- Sources checked 2026-12-01. Research used the brainstorming workflow and primary documents. Implementation and verification used Python's standard library and the native shell.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
