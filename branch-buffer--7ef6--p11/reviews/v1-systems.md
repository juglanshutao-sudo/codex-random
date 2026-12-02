# P11 · Branch Buffer independent review

Reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P11`, V1, frozen revision `049e542f55b881af4c82c8a9e4d5e806e8b31b24`. I tested the frozen product with Python 3.12.14 and wrote no product files. The independent probes are reproducible from this review directory with `python3 -B review_probe.py 11`.

## Observed evidence

- `python3 -B verify.py` exited 0. It checked 20,657 bidirectional offsets across 1,801 versions, then built 4,096 append pieces at height 13. The prior root had 8,189 nodes, of which 8,178 were shared by identity with the new root.
- The documented `demo.json` save/export produced the UTF-8 bytes for `犬😀\n`, with versions 1 and 2 both parented to version 0. A fresh process loaded the archive, appended `reopen.json`, and exported `猫😀!\n`. The fork's offset 3 gave line 1, column 0 and inverted back to 3.
- A separate trace matched 46 operations against a Python string oracle. It covered leading combining marks, astral scalars, CRLF, ordinary CR, NEL, consecutive LF, whole-buffer deletion to an empty root, insertion into that root, and checkout to edit another branch.
- Appending a valid `text` followed by `{"op":"position","at":true}` exited 1 at command 9. Both existing save and export files kept their exact hashes. The first appended command had already printed one stdout row, so a consumer needs the exit status before treating the JSONL as a complete run.

## Findings

**A save can consume its append file.** In the product directory, make a temporary copy of `reopen.json` as `append.json`. Create `archive.json` with `python3 -B branch.py demo.json --save /tmp/<dir>/archive.json`. Then run `python3 -B branch.py /tmp/<dir>/archive.json --append /tmp/<dir>/append.json --save /tmp/<dir>/append.json`. It succeeds and overwrites the append input array with a combined trace object. Rerunning with the same `--append` fails with `branch: commands must be an array`. The original append file has to be recovered or reconstructed. The existing same-path guard for export and intentional support for saving back to the primary archive make rejecting a save that aliases the append input a targeted improvement.

A trace of `{"initial":"first","initial":"last","commands":[{"op":"text"}]}` prints `last` without a diagnostic. Rejecting duplicate fields would make hand-edited archives safer to replay and preserve the intended exact-field contract.

## Value against precedent

Crowley's piece-table design supplies the underlying span/storage idea, Vim supplies alternate undo branches, and VS Code supplies the line-oriented workload. The meaningful unit here is the combination of retained roots, reproducible archive replay and invertible per-version scalar coordinates. The CLI exercise establishes that a diagnostic on a sibling branch is still addressable after reopening. The append test provides strong evidence for structural sharing on that workload. A single-character insert still makes a piece, and the review did not benchmark editor-scale memory, archive replay or grapheme navigation.

Verdict. The retained-history and Unicode-coordinate workflow works on the tested inputs. The append-path check is the strongest practical improvement before wider use.
