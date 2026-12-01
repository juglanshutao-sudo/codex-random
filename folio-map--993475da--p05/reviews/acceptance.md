# Independent acceptance · Folio Map

**Reviewer** `/root/practical_review`, distinct from implementer `/root/p05`. Reviewed frozen V1 `1a97304`, 2026-12-01 UTC. **Outcome: changes requested.**

The Society of Indexers article “PDF Page Numbers” (April 2016, p. 10) describes the offset between print and viewer page numbers. W3C PDF17 illustrates Roman front matter and Arabic main matter. The qpdf CLI reference documents an alternative page-label writer. I read the references and project README, inspected the label parser, number-tree traversal, incremental writer, CLI dispatch and tests. The task under review was handing a reader a navigable PDF with intact content and an editable map. [Indexers](https://www.indexers.org.uk/wp-content/uploads/2017/03/SIdeligths-2016-2-April.pdf#page=10) · [PDF17](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF17) · [qpdf](https://qpdf.readthedocs.io/en/stable/cli.html#option-set-page-labels)

## Fresh execution

- Ran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`. All 8 passed in 0.026s.
- Starting from the 12-page original, used pypdf incremental writer to add an indirect number tree with two internal children and three leaves. Its zero-based starts were 0 (literal 封面), 2 (decimal), and 6 (literal 封面), including matching leaf/branch limits. In a temporary directory I used the real CLI to extract, look up, apply the supplied tide map, re-extract the fresh PDF and query it. The nested input returned 8 matches for 封面 at [1,2] and [7,12]. The exported PDF returned 2 matches for 1 at [4,4] and [12,12].
- Reopened the newly written PDF with Poppler GLib. All 12 reported labels in order were Cover, i, ii, 1, 2, 3, Plate, Plate, App-Z, App-AA, App-BB, 1. The new PDF began with every byte of its input. Running `pdftoppm -r 60` on both inputs produced 12 identical PPM pairs. SHA-256 of their concatenated per-page ASCII SHA-256 hex digests was `45d5d0f3f639902b7ccf6785f399d07f4969612d042b533ede3d9b5477180c79`.
- Duplicate PDF index 0 in a leaf gave exit 2 and “range pages must increase strictly within the PDF page count.” Duplicate JSON key format gave exit 2 and “duplicate JSON key 'format'.” Neither requested destination appeared. Session reproduction script and inputs are under `/tmp/lab993-pr-review/r05.py`.

## Open findings and closure

1. **Published result cannot be queried.** With a 12-page map, set page 1 to upper Roman starting at 8 and prefix consisting of 4,093 ASCII x characters. Start a decimal range on page 3. `folio.py apply examples/north-inlet.pdf oversize.json -o oversize.pdf` exited 0 (12 pages, two ranges). `folio.py lookup oversize.pdf --page 1` exited 2 with “page label exceeds the 4096-character limit.” VIII reaches 4,097 characters before IX contracts to 4,095. Close when map acceptance checks the documented limit throughout Roman ranges and rejects this input without publishing. Include a near-limit valid control.
2. **An existing incremental revision triggered parser recovery.** Reopening the successful nested-tree export with the project's own strict reader logged “Previous trailer cannot be read: ('Overwriting cache for 0 58',)” and a series of object-recovery diagnostics. Inspection found both successive xref stream headers named 58 0 obj. The external visual and label checks above passed. Close when two successive real edits can be reopened without these diagnostics, including page links/outlines from the original, or the tool clearly rejects unsupported input before publication. Verify with an independently opened fresh output.

V1 completes the demonstrated scan-to-reader workflow. The two independent reproductions above remain open at this revision.
