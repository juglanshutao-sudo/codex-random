# Development record

| Stage | Goal and change | Check | Remaining issue |
| --- | --- | --- | --- |
| V0 | Determine whether feedback can actually change a ranking. Built a small independent exhaustive splitter with rational weights. | Before feedback, “another” wins at 1/7. After five repetitions, “an other” wins at 56/289. Run `python3 evidence/v0.py`. | Enumeration scales exponentially. |
| V1 | Replaced enumeration with trie-based suffix top-k, log-space partition, character fallback, saved feedback and chapter-held-out evaluation. | Exhaustive boundary-mask oracle agrees with ranked weights and total probability on small ambiguous inputs. CLI replay produces the same model bytes. Book F1 is .863 and greedy F1 is .803. | One book, no context, no calibration. The model reports a score for each complete split but cannot yet indicate which individual boundaries are ambiguous across the whole lattice. |

Independent review is pending. A substantive next experiment would compute exact per-boundary model shares and use them to locate conflicting cuts in a correction queue.
