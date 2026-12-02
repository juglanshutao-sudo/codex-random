# Pre-freeze V3 workflow, preserved actual execution

This directory is the first actual 34-process V3 workflow. It is retained as
development history. `summary.json` originally named the immutable witness
binding hash `source_sha256`; that field is a naming error, **not** a payload or
production source digest. The original witness itself has the correct separate
input/config/binding hashes. The helper now names the field
`witness_binding_sha256`.

The first actual `reduction-preview.png` also exposed a clipped left label.
Its layout was corrected. The entire workflow was then actually rerun into
`../workflow/`, and the corrected PNG was generated and opened there. Use that
directory as the final V3 CLI/visual evidence. No prior stdout was copied to
pretend that the later run had happened.
