# V0 falsification plan

A query whose radius is smaller than its true pivot distance must still visit the edge at the true distance. With root `aaa`, query `bbb`, radius zero, edge 3 leads to exact match `bbb`. Replacing the pivot distance by `radius + 1` would skip edge 3.

Both ends of the admissible edge interval must be inclusive. With root `aaaa`, query `aabb`, radius 1, edge 1 leads to `aaab`, and edge 3 leads to `abbb`. An exclusive interval would omit both matches.

An actual prune should be observable. With root `aaaa`, query `aabb`, radius 1, edge 4 leads to `bbbb`, which has true query distance 2. The fixture should skip that edge while recovering both boundary hits. Full-matrix scan supplies the expected neighborhood. The two deliberately faulty rules are counterfactuals for this probe only.

Run `node evidence/v0-pruning.mjs` and compare each variant against scan. With the exact rule, any missing hit or zero skipped edges on the second fixture falsifies this probe.
