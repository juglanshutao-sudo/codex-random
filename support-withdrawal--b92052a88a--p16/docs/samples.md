# Sample provenance

The shopping scenario, probe, random generators, protocol and trial outputs are original. The shopping events describe invented purchases and rule toggles. The package example combines real dependency declarations with hypothetical root edits.

The capture command reads the installed wheel metadata via Python's importlib.metadata and extracts Name, Version, License and unconditional Requires-Dist values. The capture reports HTTPX 0.28.1 and HTTPCore 1.0.9. Both releases use BSD-3-Clause. License notices for the fields included in this project accompany this file. Upstream releases are [HTTPX 0.28.1](https://pypi.org/project/httpx/0.28.1/) and [HTTPCore 1.0.9](https://pypi.org/project/httpcore/1.0.9/).

Recreate the projection offline with the first command. On an environment with the same releases installed, use the second command to resample the factual fields.

```sh
python3 -B experiments/manifest.py --from-capture evidence/manifest-fields.json
python3 -B experiments/manifest.py
```

Each selected requirement maps the package name to a dependency name. Version specifiers are retained in the source fields and omitted from the propositional projection. Transitive edges come only from the two observed manifests. Optional extras, version negotiation, installation state and platform markers fall outside this sample. Having both packages as initial direct roots is an explicit scenario assumption. No package payloads or machine-specific paths are included. The core, tests and offline sample replay require only Python's standard library.
