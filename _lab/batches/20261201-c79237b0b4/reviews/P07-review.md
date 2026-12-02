# P07 independent functional review

Reviewer /root, author /root/p07. V1 splits.py SHA-256 8d45313233ee6d16ec97fef864cd4502692ff71c6e961bb4ef2ce06c5bd21421, Python 3.12.14. I inspected IOF's example ResultList XML and schema, course-group selection, the earliest/latest subsequence alignment, timing checks and per-leg rank computation. Official example SHA-256 400f0c71930d6304f1afcc0e2fd2fcbd638391a1c7b35337070a313f0f2490ef.

I ran the CLI on the original example with --list and --group 1 --json. It separated all three class/course groups and preserved three visits to 31. Independently subtracting cumulative seconds 0,501,720,818,1136,1593,2001 gives the six displayed legs 501,219,98,318,457,408. In Pine Hollow the two 50 s first splits tied for rank 1 and the 55 s split received rank 3. Missing punches excluded both adjacent legs without disqualifying independently timed later ones.

**R1. Incomplete updates misrepresented as standings.** Changing the Pine Hollow root status to Delta and running the same command produced ordinary ranks. In IOF 3.0 a Delta contains only records changed since the last transmission. A runner shown in first place can actually trail an absent runner. Owner requested to reject a delta without accumulated state, propagate snapshot vs complete explicitly, and test the XML defaults. This issue blocks acceptance until a revised run.

## Independent V2/V3 disposition

splits.py SHA-256 24bdaaf9c61563de26af9a4a0f3d03c749f7a96aac6a24e7f3a9c2d1586f2b08. Wrote four fresh XML variants using ElementTree. Delta and an unrecognized status returned 2; Snapshot and Complete each returned 0 with the correct status in the JSON. In the default-status sample the human report labeled the field as complete. For --duel C1/P3/R1 C1/P1/R1 I checked the original split readings against the output: intervals differ by +20, −5, 0 and −5 seconds and sum to the 10-second final gap. Only three of five legs are directly comparable. The 20-second difference spans two legs and receives no individual attribution. Independently ran all 23 tests. R1 closed and the reviewed comparison and partial-coverage semantics pass.
