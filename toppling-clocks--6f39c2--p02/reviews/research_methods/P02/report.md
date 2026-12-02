# P02 · V1 independent method and implementation review

Reviewer /root/research_methods, owner /root/p02. Reviewed 370e8278ff92997f138c33c78c665845073e24c8 on Linux x86_64, CPython 3.12.14. All 15 submitted files byte-matched their Git blobs. Exact source/data manifest, challenge and outputs in /tmp/review-research_methods/P02/. Registered study gzip SHA-256 c4a211172694f7256c78a9d8f9a1c0cd009f579c581debde8a8284f8c4e7f733; held-out gzip SHA-256 876b59a6ac68ec64ea56eb32289af7993d6c43e20feb15634d914c34377a9504.

From the project directory run:

    python3 -B -m unittest discover -v
    D=/tmp/review-research_methods/P02
    python3 -B study.py --out "$D/reg.json.gz"
    cmp "$D/reg.json.gz" evidence/study.json.gz
    python3 -B study.py --sizes 7 --seeds -17 17 --samples 24 --out "$D/alias.json"
    python3 -B study.py --seeds 213 317 431 547 --out "$D/holdout.json.gz"
    python3 -B "$D/challenge.py" "$PWD" "$D"

Ten tests passed. Fresh registered results matched all bytes. A separate synchronous coordinate solver with no shared neighbor graph agreed on all profiles, terminals and odometers for 180 independently generated board/site cases, widths 2–9. The active set is frozen before each step in both methods. Serial FIFO execution and the parallel series account for dissipation according to the number of missing square-neighbor edges. Matched probes fork the same stable board and leave it intact. The reported duration is elapsed synchronous rounds, distinct from Dhar waves.

**M1 · Medium · repeated custom trajectories masquerade as independent seeds, open; /root/p02.** Signed seeds -17 and 17 satisfy validate's uniqueness test. In a 7×7 study all 24 corresponding board fingerprints coincide, since Python integer seeds of opposite sign initialize Random identically. Probe choices can differ and thereby obscure the shared trajectory. The two seed rows do not supply independent drive replications. Use distinct effective drive seeds, or encode signed seeds injectively with explicit roles; add the signed-seed challenge to validation and document reproducibility with the chosen fix. The registered positive seeds are unaffected.

**M2 · Interpretation/robustness, open as improvement; /root/p02.** With seeds 213,317,431,547, reversed/comparable outcomes were 3/40, 0/49, 6/49 by width versus the registered 2/38, 1/50, 1/62. Both batches reach two sizes over 2%, but different sizes clear the line. The protocol excludes zero and tied events from the primary denominator, reports both denominators, and explicitly limits inference. For stronger frequency claims, report sensitivity across independent chains or compare to exhaustive paired-site rates on exact small recurrent ensembles. Four observed reversals already establish existence under the registered protocol.

**Disposition.** Registered finite-sample threshold, physical witness and implementation supported. Unqualified passage of custom multi-seed replication is unsupported. The holdout is a sensitivity check, without enough events to estimate precise population rates.
