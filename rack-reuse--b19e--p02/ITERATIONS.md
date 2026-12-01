# Iterations

| Stage | Goal | Change | Evidence | Remaining |
| --- | --- | --- | --- | --- |
| V0 | Establish whether byte hits can change sign despite identical admission and capacity. | Executable exact-rational four-request pilot and manually derived prefix. | `python3 evidence/v0/probe.py` matches [captured output](evidence/v0/output.txt) and [manual derivation](evidence/v0/witnesses.md). | Direction and prevalence under replicated stochastic loads unknown. |
| V1 | Test both registered hypotheses and make traces independently replayable. | Three policies, exact GD credits, CSV generator and validator, decision logger, 45 paired cells, standalone study and five tests including reference oracle. | [Raw counts](evidence/v1/runs.csv), [seed pairs](evidence/v1/paired.csv), [sample replay](evidence/v1/large-replay.json), [test execution](evidence/v1/tests.txt), [review target checksums](evidence/v1/SHA256SUMS). | Independent literature, implementation and reproduction reviews pending. Direct minimum scan scales with number of residents. Aggregate rates conceal which size classes drive gains. |
