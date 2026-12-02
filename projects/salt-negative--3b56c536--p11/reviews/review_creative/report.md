# P11 · Salt Negative

Independent reviewer `/root/review_creative` · Project `20261201-3b56c536-P11` · commit `f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0` · **CHANGES REQUIRED. Two medium findings.**

## Partial history loses its target

Growing 100 deposits with a budget of five launches yielded two deposits on each plate, returned 2 and clearly labelled the triptych PARTIAL. The standalone replay of that same Fault archive returned 0 and showed “100% / 2”. Its only footer was “Recorded attachments shown, in arrival order”. Neither the saved replay nor its CLI output identified a partial run or its 100-deposit target. The sequence correctly describes fractions of the available events, but a viewer receiving the print alone cannot see why growth stopped. Preserve the record's partial status and the achieved/target counts on standalone replay outputs, including the replay in a partially grown folio.

## An archived mask and its seed can disagree

Changing only `mask` in a genuine Fault archive from `fault` to `shoals` produced a successful replay headed “Shoals / Attachment history”. The recorded geometry remained the Fault line and all 840 parent relationships were untouched. Deliberately bad parent coordinates correctly failed with exit 1. For the three closed named masks, validate the archived seed set against the named geometry before giving the replay that title. This is an accidental-record-integrity check, not an authenticity claim.

## Reproduction and print reading

The first review inspected the full-resolution triptych and five-frame Fault replay without the brief or code. `blind.md` records the three distinguishable silhouettes, four temporal inks and subtle mask thumbnails. In a fresh directory I regenerated all 14 delivered files including manifest and PNGs with identical SHA-256s. Changing only the center mask left the outer archives byte-identical. The new center Shoals history equalled the right Shoals history. I reconstructed the roots of all 2,520 growth events independently, checking uniqueness, in-bounds deposition, previous parent occupancy and Manhattan-distance-one adjacency. The closest occupied cell lay five cells from the edge in Fault, ten in Caldera and nineteen in Shoals. Separate replay invocations on all three archives yielded stages of 0, 210, 420, 630 and 840 deposits. The author's verifier passed.

Linux, CPython 3.12.14, Inkscape 1.4, Pillow 13.0.0. The immutable tree was extracted with `git -C /workspace/20261201-3b56c536 archive f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0 projects/domino-scorebook--3b56c536--p09 projects/pinch-recorder--3b56c536--p10 projects/salt-negative--3b56c536--p11 _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/creative-audit-96` after creating that directory.

```sh
cd /tmp/creative-audit-96/projects/salt-negative--3b56c536--p11
python verify.py
python3 /workspace/scratch/reviews/P11/review_creative/check.py
```

The sibling files `verifier.txt`, `independent.txt` and `check.py` retain the complete commands, fixtures and unedited output.

## Demand and sources

Generative printmakers can hold palette and edition constant, change the seed and compare resulting silhouettes. Seed causality, deposit-history reproduction and regenerated pixels were measured here. Consumer demand, physical ink behavior and scientific scaling exponents were not measured.

- Witten and Sander describe irreversible diffusion-limited attachment and branching structures. The paper does not establish a relationship between these prints and a specific mineral. [Physical Review B](https://journals.aps.org/prb/abstract/10.1103/PhysRevB.27.5686)
- Wilensky's NetLogo model illustrates grid attachment and model-boundary choices. [NetLogo DLA](https://ccl.northwestern.edu/netlogo/models/DLA)
- The Coding Train demonstrates walkers clustering around one seed or a set of seeds and alternatives for visual expression. [DLA coding challenge](https://thecodingtrain.com/challenges/34-diffusion-limited-aggregation)

I opened all three sources independently. They establish relevant physical and teaching precedents without validating demand for an edition or the physical meaning of the finite stencil.
