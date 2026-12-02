# Stage evidence · 2026-12-01

## V0 — local choices versus exhaustive branches

Goal: falsify whether selecting the best branch at each OR of a conjunctive expression can change its attainable outcome. Built an explicit Cartesian-product oracle for a conjunction of three two-way choices. Enumerated every assignment of the three statuses to the six leaves.

`python3 evidence/v0_probe.py` reported 729 policies, 8 assignments each, with perfect agreement. Forty independent pairs would have 1,099,511,627,776 assignments. Storing all 40 local OR decisions is sufficient for a deterministic choice. This experiment isolates aggregates. Syntax, spans and SBOM ingestion were outside the prototype.

## V1 — real release gate

Implemented the expression parser with source spans and precedence, exact WITH policy matching, n-ary proof nodes, a deterministic witness, duplicate/invalid rule detection, single-expression and SPDX JSON/gzip CLI modes, batch record preservation, text and JSON output and CI exit codes.

| Reproduction from project root | Observed |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` | 11 tests pass, including 54 nested truth checks, precision of 9 diagnostics, 100 independent ORs, exact WITH handling, real release, both SBOM fields and continuing after invalid records |
| `python3 licensefork.py expr 'MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)' --policy examples/policy.json --explain` | allow, witness at [0,3) and [25,55), OR chooses child 1 |
| `python3 licensefork.py sbom examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json` | exit 1, CPython allowed via PSF-2.0, 24 other packages await review |
| Same release with `--field licenseDeclared --json` | exit 1, all 25 fields absent, every row carries its field pointer |

Original source SHA-256 before local transformations:

| Upstream file | SHA-256 |
|---|---|
| [CPython release SPDX JSON, CC0-1.0](https://www.python.org/ftp/python/3.13.2/Python-3.13.2.tgz.spdx.json) | 2ad0a9f240f8c94f3bb44d9053d3b04f1b6644d27a39bf37d8517d9ff47853bc |
| [SPDX v3.26.0 licenses.json](https://raw.githubusercontent.com/spdx/license-list-data/v3.26.0/json/licenses.json) | 1a220bf78a5e9de811e1f45efba0bdf0f72454ac05ef84c035e2dbb540496d80 |
| [SPDX v3.26.0 exceptions.json](https://raw.githubusercontent.com/spdx/license-list-data/v3.26.0/json/exceptions.json) | 0e087a8e8a525cc09239f1a839225f8183d052c8905730be7a1d73199f2339f8 |

Limits: one policy per invocation, no dependency diff or artifact/license-text inspection. Custom LicenseRef policy rules are scoped operationally by the caller; SPDX 3 documents and tag:value input are outside this version.

## V2 — close reviewer findings on package and policy identity (2026-12-02)

Reproduced both findings before editing: two contradictory extracted definitions in different namespaces, a nameless row and two duplicated SPDXIDs all received allow. Added two-pass identifier counts across the document, packages, files and snippets; invalid entities are reported separately with original field pointers. Added namespace and extracted UTF-8 text hashes to custom policy bindings, and attached document, raw policy and effective policy digests to the JSON receipt. Original official ID and compound selection semantics are preserved. All unresolvable or unbound custom IDs are review, including external references and standalone expression input.

Regression command: `python3 -B -m unittest -v` — 15/15 passed. `python3 -B -m unittest -v test_provenance` separately exercises eight package records, all seven binding cases including modified text in the same namespace, exact WITH policy on a custom reference, raw and effective policy hashes, and the published source hash. The ordinary published 25-package output remains 1 allow and 24 review. The V1 mixed-field fixture now supplies valid package identities so its original field errors remain independently exercised. External documents are not fetched; unresolved references explicitly return review. Full SPDX schema validation is outside this identity audit.

## V3 — review impact of a proposed policy on one release

Reference gap: dependency review workflows examine changes before a release decision. The V1 CLI required manual matching of two complete reports to explain the effects of a policy edit. Added compare mode: the same parsed document and field are evaluated with a baseline and proposal, then corresponding proof nodes are paired by their source structure. Detects changed status, selected branch, alternate branches and changed leaf reasons even when overall status is stable. Rule array order alone produces no changed package. Invalid packages remain visible in a separate list. The exit code reflects all packages under the candidate policy.

Published CPython run: `python3 -B licensefork.py compare examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json --candidate-policy examples/proposed-policy.json --json` yields exit 1. The two policies are illustrative; the SBOM is the complete upstream release. Of 25 packages, CPython alone changes from allow to review at /packages/5/licenseConcluded. The PSF-2.0 leaf points to /allow/2 then /review/2. Full output stored as release-policy-comparison.json; tests require byte-for-byte reproduction. Baseline and proposed effective digests are recorded alongside the source hash.

`python3 -B -m unittest -v test_comparison`: 4 tests pass. A controlled case also moves the chosen branch of PSF-2.0 OR (MIT AND BSD-3-Clause) from child 0 to 1, a different case loses one unselected option, and two invalid records remain visible while valid rows are compared. `python3 -B -m unittest -v`: 19 tests pass. Comparison examines only the chosen field of one fixed release, and policy changes on atoms absent from it cause no package changes. No claim about legal compatibility is made.
