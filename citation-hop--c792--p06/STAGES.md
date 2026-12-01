# Development evidence

## V0 — can the parser distinguish intentional use?

The risk was treating every printed at-sign as a use. Ran [the probe](evidence/probe.py) with Pandoc 3.1.11.1. Its [captured result](evidence/v0.txt) shows two parsed citation records for one group, a separate repeat and a real wildcard citation in metadata. A code literal is absent from the results. Numeric CSL IDs were also checked through Pandoc's own CSL reader. This justified a structural audit and a bounded numeric-ID policy. Separate inspection of literal command-line metadata found that `-M nocite=@*` produced MetaString and no wildcard bibliography in a plain citeproc rendering.

## V1 — reconcile a chapter merge end to end

Built the Python CLI, human and machine reports, explicit error exits and atomic new-file output. Pandoc generated the AST shipped with the fictional coastal manuscript. The fixture has a missing report mentioned in both a grouped citation and a footnote, two conflicting transect definitions, an intentionally included protocol and a leftover book. The [recorded session](evidence/v1.txt) includes both error locations, both definition locations, the strict corrected run and nine passing tests in Python 3.12.14. Every emitted location in the sample was dereferenced against its source file. A separate test regenerated the AST from Markdown with a live Pandoc invocation.

## V2 — count physical definitions once

Independent reviewer `/root/p02` reproduced a false three-ID collision when the same clean library appeared twice. [Frozen V1 review and retest record](../_lab/batches/20261201-c79237b0b4/reviews/P06-review.md). The reader now checks the device and inode of each open library and retains the first physical occurrence. The regression exercises repeated arguments, a symlink, a hard link and an independent copy with identical bytes. Both genuinely separate files still contribute definitions. [V2 test output](evidence/v2.txt).

## V3 — export a submission subset and compare it with Pandoc

The JabRef comparison raised an editorial question: can the editor take the selected records into the submission process? Added `--format csljson`, preserving complete records, high-precision numbers and source order. Export rejects ambiguous or unresolved audits before publishing. The corrected sample now ships a separate recovered record for combining with the original four-record working library. Three records enter the submitted library, which passes a second strict audit. [Subset](evidence/submission.json) · [Final command and test transcript](evidence/v3.txt).

An independent implementation in Pandoc 3.1.11.1 served as an oracle. Five new manuscript inputs were rendered with citeproc: grouped citations plus a footnote, metadata plus a code literal, explicit nocite, wildcard and a document with zero citations. For each input the exported IDs matched the rendered `csl-entry` bibliography IDs. No upstream schema or renderer code was copied. Thirteen tests passed under CPython 3.12.14, including both live Pandoc integrations. CSL rendering, automatic embedded-reference extraction and Markdown line mapping remain outside the declared scope.
