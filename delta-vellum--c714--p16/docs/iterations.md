# Iterations and evidence

## V0 · wire and matching spike

Goal: demonstrate that adding a short prefix still allows a source-offset COPY. Built the rolling matcher, fixed-width encoding and base/target hash checks. Ran the vector below under Python 3.12.14.

```python
from delta_vellum import *
old = bytes(range(128))
new = b'XYZ' + old[32:96]
patch = make(old, new)
print(len(patch), patch[HEADER.size:].hex())
out, stats = process(patch, old)
print(out == new, stats['operations'])
```

Observed output:

```text
93 410000000358595a430000002000000040
True {'COPY': 1, 'ADD': 1}
```

Remaining at spike: CLI, malformed-input rejection tests, output preservation, fixtures and usage documentation.

## V1 · build, inspect, verify and apply

Added bounded reads, exact parser boundaries, both digest checks, same-directory atomic output, fixture generator and a self-contained decoder reference. Ran the commands below. The reopened target compared equal byte-for-byte. The demo includes the patch, independent expected target, reopened inspection JSON and actual rebuilt binary.

```sh
python3 -B demo/build_sample.py
python3 -B delta_vellum.py make demo/baseline.bin demo/revision.bin demo/update.vlm
python3 -B delta_vellum.py inspect demo/update.vlm
python3 -B delta_vellum.py verify demo/baseline.bin demo/update.vlm
python3 -B delta_vellum.py apply demo/baseline.bin demo/update.vlm demo/rebuilt.bin
cmp demo/revision.bin demo/rebuilt.bin
python3 -B -m unittest discover -s tests -v
```

[Raw unit/CLI test log](evidence/v1-tests.txt) · [Frozen V1 patch inspection](evidence/v1-inspection.json). Tests included 700 deterministic forward/backward random reconstructions, every truncation point of a mixed recipe, an actual weak-key collision, a 3 MiB repeated base, destination aliases, an injected replace error and malformed instruction lengths. Remaining: the encoder can miss reusable bytes between a moved region's boundary and its first matching source anchor. Inspect reports aggregate counts. V1 is frozen for independent review.

## V3 · smaller moved-page deltas, byte lineage and rollback

Goal: recover bytes between a shifted source region's start and its first anchor, explain their origin, and allow a storage learner to build a rollback using the base and patch. Added backward extension over pending literals, bounded half-open range inspection and the invert command. The decoder still accepts the [frozen V1 binary](../tests/fixtures/v1-update.vlm).

| Same fixture | V1 | V3 |
| --- | ---: | ---: |
| Forward patch bytes | 201 | 130 |
| Literal bytes | 83 | 22 |
| Payload copied from base | 3,780 | 3,841 |
| COPY + ADD count | 3 + 3 | 3 + 1 |

The 23-byte note shares its final byte with the source just before a moved page. Measuring by opcode therefore yields 22 literal bytes. The 362-byte rollback retains the dropped material and reconstructs the original 4,096 bytes. Neither direction changes the VLM1 grammar.

```sh
python3 -B delta_vellum.py make demo/baseline.bin demo/revision.bin demo/update.vlm
python3 -B delta_vellum.py inspect demo/update.vlm --range 14 34
python3 -B delta_vellum.py invert demo/baseline.bin demo/update.vlm demo/rollback.vlm
python3 -B delta_vellum.py apply demo/baseline.bin demo/update.vlm demo/rebuilt.bin
cmp demo/rebuilt.bin demo/revision.bin
python3 -B delta_vellum.py apply demo/rebuilt.bin demo/rollback.vlm demo/restored.bin
cmp demo/restored.bin demo/baseline.bin
python3 -B -m unittest discover -s tests -v
```

Both comparisons exited 0. [Range output](../demo/transition.json), [forward](evidence/v3-forward.json), [rollback](evidence/v3-rollback.json) and [16-test log](evidence/v3-tests.txt) capture the results. Bounded matching remains heuristic. A one-way patch and its target alone cannot recover deleted bytes. The frozen baseline is independently reviewable. This file records author verification.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `f6130fd710bc9f822ce0a40ddfa2e24e3f0d99ff`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
