# P05 · V1 independent ordinary project review

Reviewer /root/research_methods, owner /root/p05. Reviewed 370e8278ff92997f138c33c78c665845073e24c8, Linux x86_64, CPython 3.12.14. All 11 submitted files matched Git blobs. The evidence directory /tmp/review-research_methods/P05/ contains the manifest, error artifacts, original edge fixtures and sample output. Public MakeMusic MXL SHA-256 1f78314a90f8c6dfbd516663264a4db004970129996b8f686e5bb5ab6e5479b7; demo CSV SHA-256 79322fa72ecfa77dd5522df927aeff7051159afd35c6fa8a8e02bc23a296c8cc.

From the project directory run:

    D=/tmp/review-research_methods/P05
    python3 -B -m unittest discover -v
    python3 -B evidence/check_public.py /tmp/lab-r05/ActorPreludeSample.mxl
    python3 -B score_cues.py examples/duo.musicxml -o "$D/demo.csv"
    cmp "$D/demo.csv" examples/entrances.csv
    python3 -B score_cues.py "$D/sparse.musicxml"
    python3 -B score_cues.py "$D/unknown-encoding.musicxml"

Eight tests passed. Real compressed 22-part input yielded all 44 archived rows byte-for-byte. Checked the rehearsal entries for oboe (25+0, six complete silent bars) and first violin (23+0, four silent bars) using the public checker. The ordinary exported demo CSV matched. The parser uses exact rational offsets, deduplicates marks before part filtering, excludes tied continuations and cue notes from attacks, and performs output replacement only after successful analysis. MusicXML is the structural reference, and Dorico/MuseScore establish relevant rehearsal navigation; neither furnished a user validation study.

**M1 · Medium · sparse metered measure, open; /root/p05.** The challenge has a 4/4 regular first bar with divisions=1, a rehearsal A at offset 2 and no note/forward. A whole-note C starts bar 2. The CLI exits 2 with “排练号 'A' 超过小节 1 范围” because all part extents are zero. The bar carries explicit meter and the marker lies inside it. To accept scores that omit explicit silence, recover the time signature in regular empty bars, while preserving actual pickup extents and explicit alternative meters. If sparse measures fall outside the intended timing model, disclose that representation boundary with a targeted diagnostic. Outcome expected for this fixture: section A begins bar 1 at quarter 2, next new attack bar 2 at quarter 0, zero complete silent bars.

**M2 · Low · error contract, open; /root/p05.** Change the demo XML declaration's encoding to NoSuchScoreEncoding. ElementTree raises LookupError, returns status 1 and prints a Python traceback. The documented CLI contract requires a concise stderr diagnostic and status 2. Translate unknown encodings to a user-facing error in the shared XML reader and check both plain XML and MXL parsing; retain an existing output file.

**Disposition.** Published demo, public-sample acceptance and demonstrated failure-safe export supported. Unqualified passage is unsupported for the two independently observed cases. The sparse fixture was checked against parser behavior; a full MusicXML XSD validation is outside this review. Actual orchestra rehearsal usability remains unmeasured.
