# EmbossFold independent V1 acceptance

Reviewer task `/root/r_archives`, project `20261201-b50fa832-P04`. Reviewed snapshot `c45fc68c1b258ce35e9cbfa94066a5def71b4a4d`. embossfold.py SHA-256 `716198e4beef76d9433b0d1de1a910aa377701615b9ff243a957a32c115d20a8`. Independent runs on 2026-12-01 18:52–18:55 UTC used Linux x86_64, Python 3.12.14 and lxml 6.1.1. Work copy `/tmp/r-archives-b50/P04`.

**Verdict.** Packing, whole-sheet replacement, original-page crosswalks, row digests, capacity rejection and documented DAISY fixture interoperability passed. A strict-schema-valid annotation lost its namespace binding when its section moved. Request a preservation fix before final acceptance.

| Check | Independent observation | Decision |
|---|---|---|
| Unit suite | `python -m unittest discover -s tests -v` returned `Ran 11 tests in 2.409s` and `OK`. | Pass |
| DAISY fixture interoperability | `python tests/interop.py --inputs /workspace/scratch/pef-samples --schema /tmp/ember-p04/pef.rng` succeeded. All three originals failed strict validation on the known date spelling. Their raw packs retained page and layout signatures. Date-only derivatives and their results passed the pinned schema. | Pass |
| New capacity boundary | For the 50-page / five-section DAISY pef_4.pef, a nine-sheet limit allows each individual five-sheet section, and precludes sharing a volume with its neighbor. Result `5 volume(s), 25 physical sheet(s), 50 source page(s)`. Independently checked 50 page ordinals and recomputed all 50 row-plus-effective-gap SHA-256 values against both PEFs and the sheet CSV. | Pass |
| Replacement from the actual packed file | Requested `5:5`, `2:1-2`, `2:2` in that order. The result contained three distinct sheets in source order, front/back pages (11,12), (13,14), (49,50). Physical sheets were assigned two output volumes. | Pass |
| Capacity error | Limit four exited 2 with `embossfold: source v1/s1: intact section needs 5 sheets, budget is 4`; no rejected output directory existed. | Pass |

The schema was SHA-256 `42530b9834f5fc03968cf00ded306f6fa780b14732e9a135d8aca6b31072f6d0`. The unmodified 50-page source hash was `4404d6b5ad94a33563ea31168011f29260db01c9280b6c0f2c2b0347e075657d`. I also ran the following in the work copy via an independent harness, `/tmp/r-archives-b50/p04-review.py`.

```sh
python embossfold.py pack /workspace/scratch/pef-samples/pef_4.pef --sheets-per-volume 9 --out pef4-budget-nine
python embossfold.py replace pef4-budget-nine/book.pef --sheet 5:5 --sheet 2:1-2 --sheet 2:2 --out pef4-repair
python embossfold.py pack /workspace/scratch/pef-samples/pef_4.pef --sheets-per-volume 4 --out rejected
```

Pack PEF and CSV hashes were `fac95c2ffc57ede2352f6190603114111630b43912ce82257f8e1c9f53d2e289` and `b711d316ba17c0c7a11cbbef0bdf4949f9c5b5fa7959100c1e9d0e940c56ad6d`. Repair PEF and CSV hashes were `393538a5eddbbf007671c99b74ece6b156a0dec2f6422d00854c891b7fa49ebb` and `c1b0e06524ddfbbca1ebf878836335254e012ce7100e8cf539a50d75e5fa2ee7`.

## Finding to retest

**Medium, loss of an inherited namespace used by an extension.** Copy examples/workbook.pef to namespace.pef. Add `xmlns:typ="urn:contraction-table:v1"` to its first volume, then add `xmlns:ed="urn:editorial" ed:table="typ:Literary"` on the first section. The extension uses a qualified name as an attribute value. Run the following.

```sh
python embossfold.py pack namespace.pef --sheets-per-volume 3 --out namespace-job --schema /tmp/ember-p04/pef.rng
```

Both documents passed the official PEF schema, and the command exited 0 with `2 volume(s), 5 physical sheet(s), 7 source page(s)`. On the first input section, lxml's `section.nsmap["typ"]` was `urn:contraction-table:v1`. In namespace-job/book.pef the same section retained `ed:table="typ:Literary"` and had no `typ` binding. An extension consumer cannot resolve the original table name. The general PEF grammar accepts foreign attributes without interpreting their values. Rebuild the copied section with the source element's in-scope namespace map when reparenting, including shadowed prefixes, or explicitly reject extensions whose semantics cannot be preserved. Test this for both pack and replacement. The braille cells in this example remained intact.

Testing used the three published interoperability fixtures and an authored extension example. Physical sheet feeding and embosser output still require equipment testing.
