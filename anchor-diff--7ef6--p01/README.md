# Anchor Diff | 文本锚点实验

Compare three patches for the same pair of UTF-8 documents. Inspect how many lines each method inserts or deletes, how much dynamic programming the two LCS methods perform, and whether each patch reproduces the target byte for byte. This command-line experiment is for diff developers investigating revision histories with repeated cues and moved paragraphs.

## Run the example

Use Python 3.10 or newer. The recorded run used CPython 3.12.14 on Linux with only its standard library. Run these commands in this directory.

```sh
python anchor_diff.py compare examples/before.txt examples/after.txt -o /tmp/anchor-report.json
python -m json.tool /tmp/anchor-report.json
python anchor_diff.py replay examples/before.txt /tmp/anchor-report.json --method anchor -o /tmp/anchor-after.txt
cmp /tmp/anchor-after.txt examples/after.txt
python verify.py
```

Substitute any two UTF-8 files for the example. Omitting `-o` from `compare` prints JSON. Use `--method full`, `--method sequence` or `--method anchor` to generate one patch. Use the same method on replay. `extra_edits` is available when the report includes the full baseline. `--max-cells N` caps actual DP score evaluations per method. The default is 20 million. A method that exceeds the budget ends the comparison with exit code 2. SequenceMatcher has no DP budget. Use `compare --help` or `replay --help` for arguments.

`methods.anchor.ops` contains grouped `keep` and `delete` counts and literal arrays of inserted lines. The comparison replays each patch, checks exact line equality and binds the original bytes and target bytes with SHA-256. Replay checks source identity, operation counts, full consumption and target digest before replacing the output. SHA-256 detects inconsistency with the supplied report. Authenticating who supplied a report requires a separate trust mechanism. Newline style, UTF-8 BOM and final terminator participate in equality. CR, LF and CRLF delimit lines. Invalid UTF-8 is an input error. Existing output paths are replaced on success.

## Mechanism and baselines

1. The `anchor` method counts lines on both sides, keeps lines that appear exactly once on each side, then finds a longest increasing subsequence of target positions in source order. Lower target tails win ties. This gives a deterministic, noncrossing anchor chain in O(k log k) time for k pairs.
2. Within each open gap, Hirschberg’s divide-and-conquer LCS returns an exact alignment. It splits the longer initial side of the gap, retains two score rows along the shorter initial dimension, and picks the first best split on a tie. Parent rows are released before recursion. Identical-line weights are one. A replacement costs two unit edits.
3. The `full` baseline uses exactly the same Hirschberg solver on one unconstrained gap. The largest DP frontier row has at most min(n,m)+1 entries, with recursion depth O(log(max(n,m)+1)). Input storage, counters, anchors, the patch and output also occupy memory. Repeat-heavy input can still take quadratic time.
4. The `sequence` baseline calls Python’s `SequenceMatcher(None, a, b, autojunk=False)` and converts its matching blocks using the same patch builder. Disabling the popularity heuristic keeps repeated lines eligible for matching. The standard library does not expose a matching-work counter comparable to DP visits, so `work` is JSON null for this method.

`dp_cells` counts a comparison at each scored DP cell, including each direct base-case probe. Hirschberg may revisit the same pair during traceback reconstruction. `peak_row_width` counts entries in the widest frontier row. Neither metric measures process memory, wall time or the cost of hashing, LIS selection and replay.

## Experiment and results

The V1 contract was frozen in [the measurement plan](evidence/V1-plan.md). There are 12 seeds for each of two line counts, 64 and 240, per generated population. The local case has unique cues every four lines in five and repeated pause cues every fifth line. Each local revision has a deletion, insertion and replacement. All three methods receive the same ordered inputs. The moved-block population uses that same source distribution. Other populations use four repeated speakers or roughly 75% blank lines.

| Population | Cases | Median anchor/full DP visits | Worst anchor/optimal edit ratio | Verified patches |
| --- | ---: | ---: | ---: | ---: |
| Mostly unique, local edits | 24 | 0.186% | 1.00 | 72 |
| Four repeated speakers | 24 | 100.000% | 1.00 | 72 |
| Blank-heavy, local edits | 24 | 3.504% | 1.00 | 72 |
| Moved blocks | 24 | 0.073% | 1.00 | 72 |
| Single crossing anchor | 1 | 0.000% | 3.00 | 3 |

All 24 target cases met the stated 105% quality ceiling. Their median work fraction was below 20%. SequenceMatcher reached the global minimum on every fixture in the measured corpus. Generated local edits make this a narrow result. The corpus supplies no estimate of the frequency of these patterns in real transcripts or the readability of competing alignments.

The four-line counterexample places `x` before three copies of `a` in the source and after them in the target. Anchoring `x` forces six edits. Keeping all three `a` lines and moving `x` by deletion and insertion costs two. At the other extreme, the four-speaker population had no useful unique anchors and saved no DP work. Inspect the 97 raw rows in [evidence/v1.csv](evidence/v1.csv).

## Evidence trail

| Stage | Goal and change | Observed result | Remaining issue |
| --- | --- | --- | --- |
| V0 | Freeze thresholds, test the mechanism using a full matrix inside each gap. | All 16 local patches replayed with optimal edit count. Median rectangular gap area was zero. Crossing required 6 edits against 2. | All local lines were unique. Full gap matrices consumed quadratic space. [Plan](evidence/V0-plan.md) · [Raw JSON](evidence/v0.json) |
| V1 | Add linear-space exact reconstruction, certified replay, work budget, two baselines and broader fixtures. | 291 experiment patches replayed. Independent enumeration of all common subsequences checked exact optimum across 3,969 ordered binary sequence pairs of length 0–5. Repeated inputs in both 96×384 orientations produced a 97-entry widest row. | The global anchor rule can force arbitrarily poor edit quality. Synthetic validation does not establish production workload speed. |

```sh
python v0_probe.py
python experiment.py
python verify.py
```

The verifier regenerates both raw experiment files, regenerates the committed example report, exercises normal CLI comparison and replay on mixed text terminators, rejects corruption, and checks exact-small oracle agreement. V0 rectangular areas and V1 cell visits use different definitions and should be read within their own experiment.

## Reference inspection and provenance

Inspected on 2026-12-01 UTC. The project compares with these sources as an experimental instrument for measuring editing cost. It does not produce unified diff hunks or submit patches to Git.

- Python’s `difflib` documentation describes matching blocks, worst-case quadratic behavior, and its automatic popularity heuristic on long inputs. This experiment executes the installed Python implementation as a baseline. The documentation and standard library have their respective Python Software Foundation licensing terms. [SequenceMatcher](https://docs.python.org/3/library/difflib.html)
- Git v2.48.0’s option documentation lists Myers, minimal, patience and histogram. Its stated goal for `minimal` is a smallest diff at extra computational cost. Anchor Diff exposes an exact unit-cost LCS oracle and counts its DP visits on the same input. The registered git-scm option URL returned HTTP 403 in this environment, so inspection used the pinned upstream manual. The Git project distributes its sources under GPL-2.0 with separately licensed components. [Versioned diff options](https://github.com/git/git/blob/v2.48.0/Documentation/diff-options.txt#L194-L208) · [Registered option reference](https://git-scm.com/docs/diff-algorithm-option)
- Git’s `xpatience.c` describes recursively finding unique lines in smaller ranges, extending common boundaries and falling back to Myers. Anchor Diff uses globally unique anchors once, then solves gaps with Hirschberg. Its reports therefore measure a related algorithm with different alignment behavior. The inspected file declares LGPL-2.1-or-later. [Pinned Git patience implementation](https://github.com/git/git/blob/v2.48.0/xdiff/xpatience.c#L24-L39)

All sample dialogues and generated sequences are original project fixtures. The solver and probe were written for this experiment. No third-party corpus, source excerpt or vendored package is included.

## Review and follow-up experiments

V2 addressed the reviewers' denominator and comparator questions. The 24 primary local-edit cases use **two distinct source texts**, each edited at twelve seeds. The registered result is supported in that cohort. The new regression guard independently pins a SequenceMatcher failure (four edits on `aaaa → abaa`, against optimum two) and the growing cost of choosing a displaced unique marker as an anchor (512 edits versus two with 256 repeats).

V3 crosses five proportions of individually named lines with twelve separately generated source documents at each proportion. Each revision relocates a 12-line block and replaces a short passage. Two actual code changes from the same batch extend the experiment beyond generated texts. The plain-text fixtures preserve source lines from the direction estimator's V1 and resumed angle correction, and from the bracket solver's V1 and callback-failure fix. The full LCS solver provides the optimum throughout. Two examples do not characterize software history in general. Run `python postreview.py` to regenerate the 69 comparative rows; all three methods replay every target. The ratio counts DP visits only. [Per-case results](evidence/v3.csv) · [Counts by family](evidence/v3.json) · [Independent reviews](reviews/)
