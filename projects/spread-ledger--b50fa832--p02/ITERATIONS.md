## V0 — ambiguity spike (1 December 2026)

A single traceback can assign a supplement to the wrong physical leaf. The six-line synthetic problem in evidence/v0.py exhausts the small alignment space. Running it returned two optimal assignments for the single S.1 delivery. The source-missing row and the optional blank had no counterpart. The reproduced output is in evidence/v0.txt. Enumerating every best path grows exponentially, so V1 will recover all optimal edges from dynamic-programming prefix and suffix scores.

Inspection of the unmodified National Tribune issue revealed that its sole structMap is untyped and its page divs have no IDs or ORDER. The first page's sequence number is 1, its reel sequence number is 529, its master filename starts 0528 and its MODS contains no printed page number. These are independent fields. Generic page numbering from a filename or the extent would fabricate evidence.

## Report design

Four candidate structures: a facsimile-centered contact sheet needs scans; a two-pane source and delivery comparison can falsely imply a single pairing; an exception-first queue hides clean pages and source context; a collation ledger can keep physical record order with expandable delivery evidence. Chose the ledger. A ruled paper register, dark navy type and restrained rust warning text distinguish evidence from decisions. Labels express each state in words. Native disclosures, visible focus, flexible stacking, and tabular digits support keyboard and narrow displays. Reporting stays offline. CSV carries the machine-readable crosswalk.

## V1 — two issue-level runs

Built a namespace-aware reader, a weighted monotone alignment using prefix/suffix scores, a long-form CSV and an offline HTML register. Generated both bundled reports from fresh output directories. The real XML resolved eight pages and 32 file records with zero issue notices. The training sheet anchored all eight by reel/frame. The defect example produced one certain match, one unplaced source, one source gap, one optional blank omission and two ambiguous source rows sharing one delivery. Position 2 also retained its unresolved FILEID.

Nine tests passed, including exhaustive comparison against every binary-label sequence of lengths 1–3 on both sides (196 pairs). Browser verification loaded the actual emitted HTML into Chromium, expanded a candidate, followed its inventory link, read the orphan pointer warning and used Enter to collapse the evidence at both 1280×820 and 390×844. Reviewed both captured images: the narrow register wraps into two columns, all status labels remain readable and no horizontal overflow occurred. File presence, byte content and the physical source of the historical issue remain unverified; only the training fixture's local-asset test exercises existence checks.

## V2 — ambiguity language and labels

The independent review found that the two ambiguous rows appeared to confirm the same page. Changed summaries to “Possible delivery 2”; the detail now says whether the source can be unpaired and names the other competing source IDs. Added desktop column headings, explicit narrow-screen labels, wrapping for long accession IDs and print styles for the register. Re-generated the six-row report in a fresh output directory, found exactly two possible-delivery labels, inspected L5's exclusion of L6 and re-ran the nine pre-existing tests. Results are in evidence/ambiguity-v2.txt and evidence/tests-v2.txt. Row-level information still cannot tell a reviewer which candidates from different pages can coexist.

## V3 — complete assignments beside the source register

A list of possible partners for each leaf still left an accession reviewer to guess which pairings can coexist. The updated solver walks only optimal continuations, choosing a delivery position or leaving each source unpaired. Distinct orders of skipping pages give the same assignment and appear once. Each expandable option lists all pairs, unpaired sources and extra deliveries. A ninth distinct assignment sets the truncation flag. Per-source and per-delivery candidate lists still cover the full solution space. The JSON and offline HTML carry the same examples.

The 196 small exhaustive oracle cases now compare the complete set of actual assignments as well as individual candidates. Additional cases check truncation and a frame anchor that outweighs two crossed weak matches. Ten tests passed. Both bundled reports were regenerated. The National Tribune's eight input-derived pairs have one optimal assignment. The defect report has two, differing only in whether L5 or L6 takes position 2. See [solver output](evidence/tests-v3.txt) and [raw report checks and hashes](evidence/mappings-v3.txt).

Chromium 156 loaded freshly generated reports from a loopback server, opened both options, tested keyboard disclosure and a candidate fragment link, and examined frame 529 and the missing first printed label in the historical report. At 390 pixels, touch opened the candidate and a 130-character accession ID wrapped without page overflow. I opened both final captures. The two alternatives fit on the phone with the competing leaf and the unpaired source list visible together. [Browser log](evidence/browser-v3.txt) · [Desktop](evidence/desktop-v3.webp) · [Phone](evidence/small-v3.webp).
