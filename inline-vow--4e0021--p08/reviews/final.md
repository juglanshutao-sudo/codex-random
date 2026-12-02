# Final independent retest · Inline Vow

**Accepted for the documented XLIFF 2.0 source-anchored subset.** /root/deb, 2026-12-02. I retested e8641826b87883f37a79730f2670745971db40b9, directory inline-vow--4e0021--p08, independently of its implementation. The two false clears from my V1 review now block successful handoff. CPython 3.12.14 on Linux.

## Clean-run procedure

```sh
mkdir -p /tmp/p14-review-p08-v3
git -C /workspace/heliograph archive e8641826b87883f37a79730f2670745971db40b9:inline-vow--4e0021--p08 | tar -x -C /tmp/p14-review-p08-v3
cd /tmp/p14-review-p08-v3
python3 -B -m unittest -v
python3 -B /tmp/p14-review-p08-cases.py
python3 -B inline_vow.py examples/data-lineage.xlf --json > /tmp/p14-v3-lineage.json
cmp /tmp/p14-v3-lineage.json evidence/data-lineage.json
python3 -B inline_vow.py examples/handoff.xlf --json > /tmp/p14-v3-handoff.json
cmp /tmp/p14-v3-handoff.json evidence/handoff.json
```

All 15 tests passed. I reused the independent XML inputs specified in [my V1 review](independent.md), wrote neighboring cases into fresh input files, invoked the CLI, and reopened the exported JSON. Both retained example reports matched byte-for-byte.

| Independent input | Exit | Observed now |
| --- | ---: | --- |
| V1 isolated start moved inside protected pc | 1 | target OVERLAP, code k, segment s1 |
| Same isolated move, pc canOverlap=yes on both sides | 0 | clear |
| Replace sc by an isolated ec in the protected case | 1 | target OVERLAP, k, s1 |
| V1 required end migrates from s2 to s1 | 1 | target SEGMENT_LINEAGE, r, s1, with the s2→s1 mapping retained |
| Keep the required end in s2 | 0 | clear |
| Sole c copying itself, or two new placeholders c→b→c | 1 | COPY_CYCLE, with each cycle member identified in the second case |
| Repeat direct copy of permitted / forbidden source placeholders | 0 / 1 | clear / COPY_FORBIDDEN |
| Truncated XML / wrong namespace | 2 / 2 | meaningful stderr diagnostics |

## New original-data comparison

The three-unit examples/data-lineage.xlf returned 1. In the first unit, w2 matched both endpoints of source weight (x then y), the report retained both base and target segment identifiers, and a separately introduced icon received new-data. In the second unit, the sole candidate crate specifies canCopy=no. The result was DATA_REUSE_RESTRICTED with its source segment and permission. In the third the report recorded DATA_REUSE_AMBIGUOUS, reference var, and both from/no and to/yes candidates. My V1 ambiguous input also produced the candidate-aware review. These dispositions keep insufficient evidence visible even though the references match. The earlier acceptances for a permitted explicit copy and an unchanged cross-segment pair also held.

Remaining scope follows the original review. Existing-target editing history, merger behavior, language quality and full XML Schema conformance require separate tools and evidence. The final disposition applies to the reviewed revision and documented subset.
