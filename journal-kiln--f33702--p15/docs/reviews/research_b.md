# P15 · independent recovery and process-death recheck

Reviewer `/root/research_review_b`, independent of the P15 authors and the first reviewer `/root/p11`. Tested frozen source `d9baa780ffd87c7e226692da13acfb1cd78862f8` on Linux, CPython 3.12.14, on a local filesystem with separate test directories.

I repeated the original two defect cases using [the first reviewer's probe with configurable paths](research_b_probe.py). A zero-length claim in a partial second header returned inspect status 4, valid_end 60 and fault_at 60. A full header followed by the partial operation bytes `[!` returned 4, valid_end 60 and fault_at 84. In both cases repair returned 2 and the prior committed inventory remained visible. The README now describes the granularity of fault_at as a suspect region.

My [wire-format and prefix probe](research_b_prefixes.py) builds every field with struct, JSON and zlib independently of the writer. For 18 new transactions containing control escapes, quotes, Unicode and arbitrary nonempty keys, I checked the preceding state at all 2,019 proper frame prefixes. Every genuine byte cut returned torn_tail with exactly the previous state; each complete independently constructed journal opened successfully via the real CLI. Eight deliberately contradictory partial suffixes included both original defects and checksum-constrained syntax failures with one to four bytes missing. All 24 attempts across the three mutators refused to alter those inputs and retained the exact damaged bytes.

I adapted [the first reviewer's concurrent/process probe](research_b_concurrent.py) to the new immutable version and required real SIGKILL termination status. Thirty-five CLI batch appends from five workers, nine compactions and twelve inspections preserved whole grouped updates. Killing a separate process immediately before and immediately after the actual atomic rename gave the old six-transaction journal and the single compacted transaction, respectively. Both fresh processes observed the same logical state and appended successfully. Damage to a middle payload, deletion of a complete interior frame and a damaged final commit marker all refused three mutators and retained the prior verified bytes. The author campaign independently exercised nine append/compact kill boundaries, including a flushed partial payload; its JSON and demo output matched the checked-in bytes. Eleven tests passed, and the 303-cut/2,416-bit-flip campaign matched its stored result.

Commands, from the frozen project (point REVIEW at the directory containing the attached probes):

```sh
python -B -m unittest discover -q
python -B campaign.py
python -B crash_windows.py
python -B demo.py
python -B "$REVIEW/research_b_probe.py" "$PWD" /tmp/recheck-kiln
python -B "$REVIEW/research_b_concurrent.py" "$PWD" /tmp/recheck-kiln
python -B "$REVIEW/research_b_prefixes.py" "$PWD" /tmp/recheck-kiln-wire
```

**Verdict: pass for the frozen V2/V3 code.** Both first-review defects were repaired and tested. The format explicitly defers whole-payload CRC testing for longer gaps, and the process termination experiments leave the kernel and device cache running. These checks provide no physical-power-loss result.
