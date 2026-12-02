# Independent practical workflow and reference review

Reviewer /root/rv_tools, 2026-12-02 UTC. I did not author any of these four projects. I inspected the design, implementation, actual declared examples and acceptance evidence at frozen commit `91d717c620da68b08ea21956ece2f411a3f29f2f`. The four DESIGN.md histories lead to the preregistration commit `03b2a8d`. I made no changes to the original worktree or Git. These are engineering tests on synthetic and independently constructed inputs. They do not measure field adoption, editorial labor or outcomes for library workers. Python 3.12.14, FFprobe 7.1.5, Debian 13.

I extracted the subject with the command below. Each reviewer Python file takes the path to the corresponding extracted project directory. It drives the public CLI in child processes, constructs its own temporary data, and makes independent assertions. Commands in the project sections are run from that project's extracted directory.

```sh
mkdir -p /tmp/review-tools58
git archive 91d717c -- blorb-atlas--fd6--p05 bead-partition--fd6--p06 anchor-retime--fd6--p07 shelf-return--fd6--p08 | tar -x -C /tmp/review-tools58
```

## P05

**Finding — a story package can pass preflight after losing its portable entry point.** In the fixture, change just the single Exec resource's big-endian 32-bit number at bytes 28–31 from 0 to 1. With the same valid physical ZCOD at 114, catalog and `--lookup Exec 1` return 0, with status resolved and only `exec_number` warning at byte 28. The index now contains no Exec 0, so an interpreter searching the standard boot key cannot find the bundled game. Blorb 2.0.5 §5 specifies 0 for the normal standalone executable, and §5.1's possible multiversion arrangement still gives chunk zero the initial/preferred role. Treat the presence of executable rows without the portable entry as a package error. Keep true resources-only sidecars legal. The reviewer script constructs both cases.

```sh
python3 -B -m unittest -v
python3 -B evidence/v0_probe.py
BLORBTOOL=/tmp/fd6-p05-blorbtool.py DFROTZ=/tmp/fd6-p05-interpreter/usr/games/dfrotz python3 -B /tmp/fd6-reviews/scripts/tools/p05.py "$PWD"
```

All 10 packaged tests passed. The original probe found the ANNO payload at 80, its odd pad at 81, and Fspc → Pict 7 → header 110. I rebuilt both release packages byte for byte. My reader decoded the FORM table and six raw RIdx records from bytes and compared every resource lookup. The eight physical headers were 12, 96, 114, 1290, 1306, 1552, 7206 and 7246. Pict 3 and Pict 9 both mapped to the Rect at 1290, and the frontispiece mapped through Pict 7 to a 48×48 PNG. I cut the AIFF at its nested FORM header, kept its length prefix and FFprobe read 0.350000 seconds of signed 16-bit big-endian mono audio at 8000 Hz. The release SHA-256 was `3a85454b648fe8e604711489efcac74cb1aba696a1250b7519bd096cb4d7a17c`. The broken release reported `payload` at target 1560 and identified the pointer field at 80 (exit 1). A missing Pict 123 exited 3 and a fresh empty-index sidecar exited 0.

I ran the maintainer's cached blorbtool (SHA-256 `9ebc588b5606f8db33da549d0764c8322bc56f321a7da6a15d54d18c58ce1850`) against the frozen package. Its complete list/index stdout matched the two stored transcripts byte for byte. I entered both choices in the separate dfrotz interpreter and saw the two different endings. Audio decoding was measured independently; interactive audio playback was not listened to. The preflight's diagnostic of the pointer's *location* goes beyond blorbtool's catalog and addresses the usage/number lookup an interpreter actually performs. It is scoped to directory validation. [Blorb 2.0.5 §§1, 3, 5](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [maintainer's tool](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md) · [reviewer probe](scripts/tools/p05.py)

## P06

**Finding — Python literal syntax passes malformed GRO fields.** In the supplied coordinate file's first particle record, replace the five-column atom serial with `  1_2`. The ordinary `inspect examples/beads.ndx --gro badserial.gro` succeeds and issues a normal topology receipt. Replacing the residue number the same way or writing the box as `1_0.0 1.0 1.0` also succeeds. The baseline fixture and all three malformed controls exited 0. The promised format is a standard fixed-column single-frame GRO, whose integer fields and printed box entries are file-format numbers. Python's `int` and `float` accept underscore-separated Python literals. Report invalid syntax and the source row before trusting the file's domain. Maintain valid wrapped/repeated serial semantics and ordinary signed or exponent forms appropriate to the field.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/probe.py
python3 -B /tmp/fd6-reviews/scripts/tools/p06.py "$PWD"
```

All 10 packaged tests passed. I ran inspect, audit, strict audit, derive with a fresh file, and reopened the file using inspect. The 8-bead audit counted 3 uncovered, 4 singly assigned and 1 doubly assigned. The trace for excluded bead 2 included A lines [4,4] and B line [6]. The selected bead 3 had neither line. The derived file was exactly `[ Unassigned ]\n3 6 7\n` (SHA-256 `3b94311d99ff35edbaa6f1ed97d1b243c9813f4bec54172b3f4a477e5bf8d745`), and the source bytes stayed intact. Strict partition enforcement exited 1. In a separate seed-8806 fixture, 257 IDs were distributed nonexclusively across three artificial particle groups, with reversed source order, repeated records, a two-word name and 13 entries per line. Four mixed expressions using names, ordinals, complement, xor, differences, intersections and union yielded exactly 64, 83, 172 and 257 members. I parsed every exported number and compared it to Python sets, then reopened all four outputs. The independent membership-count histogram was [(0,46),(1,114),(2,86),(3,11)]. At maximum domain 2,147,483,647 the complement had 2,147,483,644 members in [3,4] and [6,2147483647]. An attempted default-limit export exited 2 and left no file.

The make_ndx Boolean editing, gmx select static index output and one-based MDAnalysis exchange are appropriate comparisons. This project adds source occurrence witnesses and an explicit universe. The review exercised the interchange format with an independent integer parser. Native GROMACS was not installed or claimed to have run. [GROMACS file formats](https://manual.gromacs.org/current/reference-manual/file-formats.html#gro) · [make_ndx](https://manual.gromacs.org/current/onlinehelp/gmx-make_ndx.html) · [gmx select](https://manual.gromacs.org/current/onlinehelp/gmx-select.html) · [MDAnalysis writer](https://docs.mdanalysis.org/stable/_modules/MDAnalysis/selections/gromacs.html) · [reviewer probe](scripts/tools/p06.py)

## P07

**Finding — publishing via --replace discards the previous target's permissions and accepts a named pipe as a replaceable file.** I gave an existing regular release mode 0644, applied the valid example with `--replace`, and measured success with mode 0600. A group or Web server that could read the old delivery loses read access. A second private fixture used `os.mkfifo('pipeline.vtt')`; the same command exited 0 and replaced the FIFO itself with a 0600 regular file. No data was sent to the pipe. This surprises callers using a named output pipeline. Check the type of an existing destination and preserve ordinary read/write/execution permission bits on replacement of a regular file. Keep input-alias and symlink protection. The reviewer script creates these filesystem cases in its own temporary directory.

```sh
python3 -B -m unittest -v
python3 -B evidence/probe.py
python3 -B evidence/browser_probe.py
python3 -B /tmp/fd6-reviews/scripts/tools/p07.py "$PWD"
```

All 13 packaged tests passed. A fresh check and apply agreed on every report field other than mode. The new output matched the frozen VTT bytes. I used FFprobe to demux the release and observed four (start, duration) pairs in milliseconds, [(1000,4500),(6000,5100),(10500,2500),(13000,1500)]. Chromium 156.0.8078.79 loaded both source and output as native tracks. The second cue preserved ID `over-the-cut`, start alignment and position 12, and exposed three distinct inline time nodes at 7500, 8500 and 9900 ms. Running Chromium needed the sandbox's additional socket permission for its startup; the probe used data URIs. Chromium and FFprobe evaluated separate interpretations of the WebVTT bytes.

My second original subtitle contained BOM, CRLF, no final newline, an unchanged NOTE timestamp lookalike, a voice tag, an entity, overlapping lines and a mid-cue cut. With knots (0,75), (1000,1575), (3000,3575), the expected cues [100,2100] → [225,2675], [2000,3000] → [2575,3575] and inline 1000 → 1575 were reproduced byte for byte. FFprobe independently returned the same cue boundaries. An overcompressed replacement raised `collision`, exit 2, and preserved the previous release content. The registered holdout at source 9000 yielded errors −1500, −375 and 0 ms for fixed shift, single line and piecewise respectively. These are results on a constructed example. Subtitle Edit already supports multiple points; the demonstrated difference is a replayable CSV transform including WebVTT inline tokens, with a per-segment timing report. Aegisub provides an appropriate global-shift comparison. [WebVTT](https://www.w3.org/TR/webvtt1/) · [Subtitle Edit point sync](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync.md) · [Aegisub shift times](https://aegisub.org/docs/latest/shift_times/) · [reviewer probe](scripts/tools/p07.py)

## P08

**Finding — the UTF-8 contract depends on whether the catalog comes from a path or stdin.** I appended the unscanned record `zz_bad_utf8,QA10 .A1` with an invalid byte 0xff before the newline of examples/catalog.csv. The file path rejected byte 241 (exit 2, 0 bytes on stdout), while identical bytes sent to `--catalog -` produced the entire 311-byte, three-instruction plan (exit 0). The pipe's surrogateescape accepted the invalid byte and the unused label was skipped in the join. The tool promises UTF-8 input and no plan on a source-format failure. Decode stdin with the same strict UTF-8 treatment as a regular file, while continuing to preserve valid unused catalog records. The reviewer probe has a clean CRLF path/pipe control.

```sh
python3 -B -m unittest -v test_shelf
python3 -B evidence/probe.py
python3 -B /tmp/fd6-reviews/scripts/tools/p08.py "$PWD"
```

All 15 packaged tests passed, including six-volume shortest-path enumeration. Both public workflows (direct scan, barcode-only scan with a catalog) named the same three relocations: D-032 before D-150, D-102 before D-088, D-023 before D-014. The replayed CSV matched the archived records, and a second plan returned zero moves. The blocked sample exited 2 and emitted no partial plan. The V0 probe reached its stable target on 3280 short shelves.

I generated another 42-volume scanner run, seed 8808, with leading zeros in barcodes, embedded CRLF in spine labels, equal decimal representations, 4+ class decimal places, very close fractions and dated/undated volumes. Using independently constructed Fraction-valued keys and an O(n²) longest-subsequence oracle, the largest retainable set had 18 books. The program returned the same exact rational filing order and 24 lifts. Applying each instruction to a plain Python list reached the target, and the CLI replay preserved every barcode and original multilined label. Replanning required zero lifts. File and stdin outputs were equal on the valid fixture.

Yale gives the decimal Cutter sequence and multiple Cutter nesting, Kent State teaches split spine-label ordering, and OCLC documents the three-position class decimal normalizer with fallback behavior. The tested decimal order is explicit for the supported filing subset. A barcode-level minimal physical lift list is a distinct output. The review did not claim compatibility with every local classification rule, run WorldShare or time a library worker. [Yale shelflist order](https://web.library.yale.edu/book/export/html/820) · [Kent State tutorial](https://www.library.kent.edu/university-libraries/library-congress-tutorial-call-number-and-shelving) · [OCLC WMS sort](https://help-it.oclc.org/Metadata_Services/WorldShare_Record_Manager/Additional_resources_for_WorldShare_Record_Manager/How_call_number_sorting_works_in_WMS) · [reviewer probe](scripts/tools/p08.py)
