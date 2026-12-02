"""Lecture p.24. Model test by proper-subset minimality, without fixed-point iteration."""
from itertools import combinations
vocab = {"p", "q"}
subsets = [set(c) for n in range(3) for c in combinations(sorted(vocab), n)]
for candidate in subsets:
    # p <- p holds for every interpretation. q is a fact iff p is not assumed.
    reduct_models = [s for s in subsets if "p" in candidate or "q" in s]
    smaller = [s for s in reduct_models if s < candidate]
    print(sorted(candidate), "models reduct:", candidate in reduct_models,
          "proper submodels:", [sorted(s) for s in smaller],
          "stable:", candidate in reduct_models and not smaller)
