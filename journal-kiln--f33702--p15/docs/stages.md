# Development record

## V0 · Is a partially written batch ever visible?

Implemented the transaction envelope, reader and lock-protected append/repair/compaction. The first test invocation failed because the new module did not yet exist. After implementation, `python3 -B -m unittest -v test_kiln` passed three cases in 0.064 s. Within the second batch, every nonempty proper prefix exposed only the first inventory. An altered first payload made all mutators refuse to write. An incomplete last batch could be explicitly removed, followed by a compact and fresh open. This stage covered a small in-process example.

## V1 · Start from a JSON batch and recover after reopening

Added four CLI operations, three original inventory batches, and a temporary-directory demo with separate processes. Introduced a file-size/handwritten-state oracle and exhaustive byte cuts plus bit flips. The process tests added four interleaved writers/compactors and checked a 1.2 MB live snapshot that spans several frames. `python3 -B -m unittest discover -v` passed six cases; `python3 -B demo.py` removed 113 uncommitted bytes and ended with the expected two live keys. `python3 -B campaign.py` passed 303 cuts and 2,416 bit flips. `python3 -B bench.py` recorded five checked repetitions. Retained outputs are under evidence/. The campaign models append prefixes and changes to complete bytes; filesystem ordering and process termination during replacement remain separate questions.
