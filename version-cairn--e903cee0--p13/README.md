# Version Cairn

Resolve a local catalog into one release per required component. When the requirements conflict, save a replayable subset of the original requests and inspect which selections become possible after dropping each one. This works for software releases, plugin editions, or recording equipment profiles whose labels carry no numeric ordering.

## Repair an archive transfer session

From this folder, use Python 3.9 or newer with its standard library. The example transfer desk reads stereo tapes. Its operator wants to enable a wide bridge and use a level meter.

~~~sh
python3 cairn.py resolve examples/archive-catalog.json examples/session.json -o conflict.json
python3 cairn.py verify examples/archive-catalog.json examples/session.json conflict.json
python3 cairn.py explain examples/archive-catalog.json examples/session.json conflict.json
~~~

The first command exits 1 and saves the conflict. Verification returns 0. The explanation names the clashing reader requirements. The JSON records the individual deductions. Root indices 1 (transfer desk) and 2 (wide bridge) conflict. The desk requires a stereo reader, which requires the narrow bridge. The wide bridge requires the surround reader. The meter at index 0 has no bearing on the conflict. Under `relaxations`, dropping index 1 permits wide/surround. Dropping index 2 permits the desk with stereo/narrow. Each selection applies to the remaining **core** requests. Other requests outside this core can have separate conflicts.

The archive operator accepts either bridge profile. The revised request changes only the third entry's allowed labels.

~~~sh
python3 cairn.py resolve examples/archive-catalog.json examples/revised-session.json -o session.lock.json
python3 cairn.py verify examples/archive-catalog.json examples/revised-session.json session.lock.json
~~~

The verified selection contains winter, stereo, narrow and needle. The narrow bridge points back to the stereo reader, so the result includes a valid cycle. Inspect the [saved conflict](evidence/conflict.json) and [saved lock](evidence/session.lock.json). Verifying the old conflict against the revised requests returns 2 for a mismatched request digest.

## Define a catalog

A catalog is a UTF-8 JSON object. Each key is a component name. Its value is a list of releases, first choice first. Each release has a unique nonblank string `label` and a `requires` list. Every requirement has exactly `package` and `allow`. For `allow`, use the string `"*"` to allow any label or a list to allow exactly its entries. A literal label named * can be selected with `["*"]`. Multiple requirements for the same name intersect. The roots file is a list in the same requirement format. JSON duplicate keys and unknown fields are rejected. A missing component, empty catalog entry, or empty allowed list makes a requirement on that component unsatisfiable. Unreachable components are excluded from the result.

The input vocabulary is finite. Translate a version-range dialect into allowed labels yourself. Labels are compared exactly, including case. The search branches on the required component with the smallest remaining domain. Ties use the component name, then releases are tried in catalog order. It returns the first feasible assignment under this rule. It makes no global freshness or cost optimality claim.

## Verify and automate

`resolve CATALOG ROOTS` writes JSON to standard output. `-o PATH` atomically replaces the result file. Input paths and existing hard-link aliases are protected. Exit 0 means lock, 1 means conflict, 2 means invalid input or file error. `verify CATALOG ROOTS RESULT` returns 0 for a valid result and 2 for a mismatch. It checks the schema and the digests of both inputs, so whitespace and JSON object-key order can change without breaking a saved result. Array order is significant.

For a lock the verifier traverses every required edge, checks the release at each visit, and rejects missing or unreachable assignments. For a conflict it checks a forced-release deduction when available. If release alternatives require branching, it searches the core again. Both paths verify every saved single-deletion assignment. This establishes subset minimality. Other cores can exist, including smaller ones. Digests bind files together for local replay. Package payloads, signatures and access control are outside the model.

The `explain` command verifies a conflict, then follows its dependency edges from the numbered roots to the first component with no admissible release. Each step cites the original request or the exact dependency of an earlier forced release. When alternatives remain and propagation alone reaches no contradiction, the output explicitly reports that search was needed. V1 artifacts can still be verified, and `explain` reports their lack of a dependency path. [Archive session explanation](evidence/diagnosis.txt)

From another Python file in this directory, import `solve(catalog, roots)`, `resolve(catalog, roots)`, or `verify(catalog, roots, result)` from `cairn`. `solve` returns an assignment or None, `resolve` returns the serializable artifact, and `verify` returns True or raises ValueError on invalid supplied JSON data.

## Reproduce the checks

~~~sh
python3 experiments/cycle_probe.py
python3 -m unittest discover -s tests -v
~~~

The fixed graph family covers 625 two-component catalogs, each with two releases and five possible directed requirement patterns per release. Five different root lists exercise 3,125 cases. The oracle enumerates complete choices including absence, checks their reachable edges and matches each reported deletion assignment. Tests also exercise a 1,051-component chain, lock tampering, empty and duplicate requests, and file replacement/recovery. Adversarial catalogs with many choices can take exponential search time. Reducing an unsatisfiable request set repeats search once per original root plus one solve per core member.

[Design and acceptance](docs/design.md) · [Capability comparisons](docs/references.md) · [V0 probe](docs/iterations/v0.md) · [V1 verification](docs/iterations/v1.md) · [V2 forced-chain measurements](docs/iterations/v2.md) · [V3 checked conflict paths](docs/iterations/v3.md)
