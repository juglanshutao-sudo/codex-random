# Independent release audit · 20261201-3b56c536

Audited the immutable project trees at `8519457ef84e354da043ab9f6e57ade8b876d4cb` and the added verification receipts at `6e7b26813298fe3892774e9eed0258c69daf41e9`. The latter commit changes only batch handoff and verification files. At these revisions 15 project manifests record completion. P13 records pending review of its mobile interaction.

## Links, versions and independent review

- 16 project IDs, slots and directories correspond to 16 briefs. All 294 occurrences of local metadata targets, verification scripts and required project READMEs resolve.
- Across 121 project Markdown files, 453 relative file/directory links were inspected. Fifteen pointed to verification receipts missing at the original revision. All 15 resolve at `6e7b268`. The remaining 438 resolved at both revisions.
- All 16 stored receipts report exit code 0 and name a Git project tree that matches the receipt’s recorded source commit. For the 15 completed projects, changes since the manifest’s verified commit are confined to project metadata and review records. P01–P04 each link three reviewer directories, and each of the other 11 completed projects links a reviewer directory and a retest. P13’s existing receipt predates the requested mobile recheck.
- The local canonical catalog contains all 16 batch paths and all 63 original project paths. Each batch row agrees with its project manifest’s SHA-256 and status. The 15 completed rows carry a demo and review target. The integration checkout’s root README links to the canonical catalog. This audit covers the local catalog snapshot of 759 rows; remote inclusion is a separate release check.

## Provenance and project differences

Each project README contains at least three external sources. The briefs document 58 reference entries overall. P11 uses the DOI resolver in the README and the APS publisher URL for the identical DOI in its brief. Counts below are the brief’s references or workflow records, with comparable named methods, products or workflows checked in project documentation.

| Slot | Sources | Distinguishing operation or result |
|---|---:|---|
| P01 | 3 | Compare exact Kemeny optima after reweighting groups of correlated voters. |
| P02 | 3 | Compare squared and bounded losses as contamination duration changes within an offline segmentation. |
| P03 | 3 | Measure median-interval coverage against instrument and latent targets after quantization. |
| P04 | 3 | Measure terminal-pair stretch across Wilson and breadth-first routing trees; enumerate the small grid. |
| P05 | 4 | Prove which gettext translation classes can migrate between two selectors. Plural Press checks placeholder signatures; 复数见证 emits count witnesses for one selector. |
| P06 | 5 | Match darks and flats to lights using explicit acquisition tolerances. HDU Ledger checks FITS transfer integrity. |
| P07 | 5 | Choose caption placement over protected regions and measure native player output. 字幕时钟拼接 joins timestamps. |
| P08 | 5 | Allocate disjoint subsets of signed postings to lump-sum deposits and replay a human choice. |
| P09 | 4 | A placement burns its neighbor in a circular domino rack. Twist Domino uses paired lanes and a twisted seam. |
| P10 | 3 | Convert PCM audio into cutting-geometry proofs with adjacent-turn clearance bounds. |
| P11 | 3 | Grow and replay a seeded diffusion-limited pigment edition using recorded attachments. |
| P12 | 5 | Fit a sparse-stroke pixel classifier and evaluate revision on held-out plates. Three technical references accompany a museum object record and its image. |
| P13 | 3 | Retrieve simultaneous L-system rewrite ancestry for a selected stroke. The close comparator turtle-stack traces affine fragment calls. Final mobile retest pending. |
| P14 | 3 | Measure missed quadrature transitions and single-pending-interrupt losses against known edge truth. |
| P15 | 3 | Infer concealed mirror layouts through boundary queries and minimax hints. |
| P16 | 3 | Find a minimum font subset covering specified Unicode scalars. 字模点验 checks individual bitmap metrics and clipping. |

All four practical software briefs record a source URL, access date, observation and limitation for each demand or workflow reference. P05 cites Django ticket 30439 on plural migrations. P06 cites the Astropy dark-frame selection example and ASTAP’s incompatible-frame diagnostic history. P07 cites DCMP placement guidance and FCC caption-quality requirements. P08 cites GnuCash’s match picker, Adyen batch settlement and Microsoft reconciliation procedures. These establish reported failures, professional obligations or existing operator tasks. Adoption and demand frequency remain unmeasured.

The 16 mechanisms are distinct within the batch, and no batch title exactly duplicates another local canonical title. Nearby catalog comparisons above were based on recorded user actions and mechanisms. This review checked provenance and cross-links from saved records. It did not re-execute the experiments or retest the external publishers’ availability.
