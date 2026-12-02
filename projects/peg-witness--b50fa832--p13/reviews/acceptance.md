# Independent V1 acceptance review · PEG Revision Witness

**Pass.** The tool identified the shortest recognition and projected-tree changes in both supplied and reviewer-authored grammars. Its budgeted result accurately described the unchecked portion. No blocking issue observed.

Reviewer `/root/r_systems` · project `20261201-b50fa832-P13` · Linux x86_64, CPython 3.12.14 · 2026-12-01 18:57–18:59 UTC. Tested a private copy of `projects/peg-witness--b50fa832--p13` from commit `179b458004eac1c00045d50eb4deebabeb96ab02`. `peg.py` SHA-256 `753d635104919abb3deb5492fbd9f6def33dfb29d675c2a2022ce47ab263d33b`, `witness.py` SHA-256 `b36562f76e9a4e4450497e8572c4155e29efe88a7b3f3130678aa227760a7494`.

| Acceptance item | Observed result |
|---|---|
| Documented workflow | Pass. Ran all 18 tests, `compare`, `inspect` and `replay` with the published query pair. Checked 1,365 candidates through length 5. Added 68, removed 68, tree 62. Fresh suite replayed 3 cases with zero mismatches. |
| PEG commitment and full consumption | Pass. On independent `🍂x`, the old rule committed to the single-character arm and stopped at offset 1. The new rule consumed both code points. The old prefix was classified as a rejection. |
| Minimal witnesses in a Unicode alphabet | Pass. Independently enumerated all 15 candidates over sorted `x🍂` through length 3 and compared the reports with the explicit acceptance sets below. Each of the three classes had count 1. First ranks were 1, 3 and 6. |
| Tree projection, cutoffs and recovery | Pass. With `--public ''`, tree count fell to zero while recognition changes stayed. Budget 5 exited 3 after lengths 0 and 1 and two of four length-2 candidates. It reported no added witness at that point. An indirect empty repeat was rejected with exit 2. Rerunning the valid pair completed. |
| Saving a regression | Pass. Replayed the independent three-case suite on its source pair, then moved `Plain` ahead of `Twin` in the new start rule. Replay exited 1 and identified the single affected input `🍂x`. |

## Reproduce

```sh
python3 -B -m unittest -v
python3 -B witness.py compare examples/query.old.peg examples/query.new.peg --alphabet 'ab=<' --max-length 5 --public Query,Name,Bare,Less,Equal --json query.json --cases suite.json
python3 -B witness.py inspect examples/query.old.peg examples/query.new.peg 'a<a' --public Query,Name,Bare,Less,Equal
python3 -B witness.py replay examples/query.old.peg examples/query.new.peg suite.json
```

The independent files called `a` and `b` contained these three and four physical lines, respectively.

```peg
S <- Plain / Twin / ""
Plain <- "🍂"
Twin <- "🍂x" / "x🍂"
```

```peg
S <- Twin / Plain
Plain <- Mark
Mark <- "🍂"
Twin <- "🍂x" / "x🍂"
```

```sh
python3 -B witness.py compare a b --alphabet '🍂x' --max-length 3 --json r --cases c
python3 -B witness.py inspect a b '🍂x'
python3 -B witness.py replay a b c
```

Independent recognition sets were `{ε, 🍂, x🍂}` and `{🍂, x🍂, 🍂x}`. The common `x🍂` kept its tree. The common `🍂` gained `Mark`. The generated report and independent oracle agreed on input, kind, rank and count.

```text
added        1   shortest '🍂x'   (3 shorter checked, 2 earlier at this length)
removed      1   shortest ''   (0 shorter checked, 0 earlier at this length)
tree         1   shortest '🍂'   (1 shorter checked, 1 earlier at this length)
old: prefix   consumed [0, 1]
new: full   consumed [0, 2]
```

Fresh query report SHA-256 `9be473962a54270b916105cfa10d9c9bf5bcfa93eb3d344bb65f33e8c35637f0`. Independent automation at `/tmp/systems-review.sLEbNA/p13_probe.py`. The tested bounds support finite witness and coverage claims. They provide no evidence of unbounded grammar equivalence.
