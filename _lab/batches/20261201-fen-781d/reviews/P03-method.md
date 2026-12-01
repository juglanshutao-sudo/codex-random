# P03 independent methods review

Reviewer: /root/p05. Author: /root/p03. Reviewed immutable V1 snapshot 0c6b7d8fff427f115bc6b79df3c379e3e21e74d4, project delta-rill--fen--p03. No implementation edits. Python 3.12.14, Linux, 2026-12-01 UTC. Separate same-model reviewer using the shared workspace.

**Finding.** All three registered directional claims are supported on the stipulated synthetic traces. The location of the outages within the file is a material condition on H2. Its effect can reverse the result even at identical density, gap magnitudes and total elapsed time.

## Independent execution

In the frozen project directory, ran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` (5/5). Ran `python3 experiment.py --out /tmp/fen-p05-p03-run`; both `evidence/runs.csv` and `evidence/summary.csv` compared byte-for-byte equal with the regenerated files. The three registered comparisons averaged −4.351562, +14.124512 and −3.164062 bits per delta and each had 16 identical directions.

Separately calculated all 255 recorded budgets directly from `experiment.sequence`, without calling the codec's parameter/length routines. LEB uses max(1, ceil(bitlength/7)) bytes per delta. For each Rice block independently enumerate all 64 parameters, count unary zeros + terminator + remainder bits, round that block up to whole bytes, add one tag byte, then add the per-file 2-byte configuration. Add the common 17-byte header for these nonempty samples. Matched every file size, payload, padding, tag and configuration byte column. Independently packed each regenerated source timestamp into eight big-endian bytes and checked all recorded source SHA-256 values. The RNG and input generation are author code. The second computation independently checks the encoding accounting. It does not replicate field measurements.

Checked the RFC's d=38, k=3 bit-order vector, the WebAssembly unsigned little-endian base-128 specification (including its permitted non-shortest forms), and the different minimum-delta/block-packing procedure actually used by Parquet. The design's common-header and shortest-LEB comparison is appropriate for the stated custom file format. [RFC 9639 §9.2.7.2](https://www.rfc-editor.org/rfc/rfc9639.html#section-9.2.7.2) · [WebAssembly binary integers](https://webassembly.github.io/spec/core/binary/values.html#integers) · [Parquet encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)

## Reproducible issue and requested follow-up

H2 uses exactly one extreme in each aligned block of 32 samples. The headline term “稀有长断连” can also describe clustered events, with a very different storage cost. The body of the README specifies the alignment. Keep the qualifier in the headline as well. Under V2/V3, add a labeled follow-up holding the entire multiset constant while changing just its arrangement. Show the LEB and Rice sizes to make the effect attributable to locality. This leaves the registered H2 intact.

```python
from itertools import accumulate
from experiment import sequence
from rill import encode

src = sequence("outage", 0)
gaps = [y - x for x, y in zip(src, src[1:])]
for order in [gaps, sorted(gaps, key=lambda d: d >= 2**25)]:
    x = list(accumulate(order, initial=src[0]))
    print(len(encode(x, "leb")[0]), len(encode(x, "rice", 32)[0]))
```

Observed `1137 2948` and `1137 580`, equivalent to +14.1484375 and −4.3515625 bits/delta. P03 author and batch owner notified. Follow-up reproduction against the next frozen version remains pending.
