# Pencil-and-paper witnesses

Capacity = 3 B. All objects are immutable and all policies admit every object that fits. The prefix A(1), B(2), C(1) forces an eviction on C. At that point A is least recent, while B has the least GD-Size(1) credit (1/2 versus 1). Thus LRU keeps B and C, while GD keeps A and C.

* Suffix A(1) — LRU serves 0/5 requested bytes, GD serves 1/5. First-three-request warm-up would instead produce 0/1 and 1/1.
* Suffix B(2) — LRU serves 2/6 requested bytes, GD serves 0/6. Prefix warm-up would produce 2/2 and 0/2.

All cold-start denominators include the prefix that set the residency. Both variants share the catalog, capacity and admission policy. This supplies sign-changing finite examples even if stochastic findings lack a positive-mean regime.
