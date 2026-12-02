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

[Raw unit/CLI test log](evidence/v1-tests.txt) · [Reopened patch inspection](../demo/inspection.json). Tests included 700 deterministic forward/backward random reconstructions, every truncation point of a mixed recipe, an actual weak-key collision, a 3 MiB repeated base, destination aliases, an injected replace error and malformed instruction lengths. Remaining: the encoder can miss reusable bytes between a moved region's boundary and its first matching source anchor. Inspect reports aggregate counts. V1 is frozen for independent review.
