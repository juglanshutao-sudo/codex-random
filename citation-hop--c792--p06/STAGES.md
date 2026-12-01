# Development evidence

## V0 — can the parser distinguish intentional use?

The risk was treating every printed at-sign as a use. Ran [the probe](evidence/probe.py) with Pandoc 3.1.11.1. Its [captured result](evidence/v0.txt) shows two parsed citation records for one group, a separate repeat and a real wildcard citation in metadata. A code literal is absent from the results. Numeric CSL IDs were also checked through Pandoc's own CSL reader. This justified a structural audit and a bounded numeric-ID policy. Separate inspection of literal command-line metadata found that `-M nocite=@*` produced MetaString and no wildcard bibliography in a plain citeproc rendering.

## V1 — reconcile a chapter merge end to end

Built the Python CLI, human and machine reports, explicit error exits and atomic new-file output. Pandoc generated the AST shipped with the fictional coastal manuscript. The fixture has a missing report mentioned in both a grouped citation and a footnote, two conflicting transect definitions, an intentionally included protocol and a leftover book. The [recorded session](evidence/v1.txt) includes both error locations, both definition locations, the strict corrected run and nine passing tests in Python 3.12.14. Every emitted location in the sample was dereferenced against its source file. A separate test regenerated the AST from Markdown with a live Pandoc invocation.

## Review and V3 target

V1 handoff to an independent reviewer. Exercise shell exit semantics, duplicate member diagnostics, nested metadata, wildcards, provenance and existing-file protection. The V3 target is a differential integration check using Pandoc's rendered bibliography as an independent oracle across body, note, metadata, wildcard and grouped citations. A clean manuscript-subset export would close the observed gap with the JabRef workflow while preserving the source library and rejecting ambiguous selection. Record actual findings, changes and retests when completed.
