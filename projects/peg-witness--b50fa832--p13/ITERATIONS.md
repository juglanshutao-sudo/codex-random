# Iteration log

## V0 · can we certify a first witness without finishing a length?

Used a small independent tuple interpreter and predicted the three changed strings by inspecting the two seeded rule tables. The empty string and both singletons have identical classifications on both sides. On the binary alphabet, the old grammar additionally accepts "ba", the new grammar additionally accepts "bb", and "ab" changes its named child. Renamed both symbols for a second run. Ran `python3 -B evidence/v0_spike.py`; both searches checked all 127 strings through six code points. A five-case cutoff stopped after "ab", kept the tree witness, and correctly reported only lengths 0 and 1 complete. Committing an ordered choice and detecting a non-advancing loop also passed the spike checks. The spike relies on prepared expression tuples, detects loops only at runtime, and has no reusable regression format. V1 will address those gaps.

## V1 · executable two-revision comparison

Implemented a UTF-8 grammar reader, fixed-point nullable analysis, zero-consumption cycle rejection and a per-input memoized interpreter. Added lookahead, visible-rule projection with promoted children, whole-input classification, deterministic bounded enumeration, partial-search accounting, trace inspection and JSON case replay. Defined repeated/optional constructs as PEG-greedy. Chose a dependency-free CLI because finite search, inspection and replay need to run from a developer's working tree and CI.

Ran the local query pair on four characters through length five. The result contained 68 added, 68 removed and 62 changed-tree inputs. The shortest were "a=a", "a<a" and "a". All three exported expectations replayed successfully. A separately written regular-language oracle checked all 1,365 classifications via aggregate counts and first ranks. The 18-test suite also caught a deliberately changed equality literal via a nonzero replay exit. Static rejection is conservative around predicates, and even a complete run settles only its explicit alphabet and bound. Raw outputs and inputs are linked from the README.
