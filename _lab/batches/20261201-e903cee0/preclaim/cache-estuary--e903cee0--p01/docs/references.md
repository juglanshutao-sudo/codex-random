# Design sources

Consulted 2026-12-01. The project implements a small independent experiment in Python.

| Work consulted | Detail observed | Design consequence and gap |
| --- | --- | --- |
| [Caffeine, FrequencySketch.java](https://github.com/ben-manes/caffeine/blob/master/caffeine/src/main/java/com/github/benmanes/caffeine/cache/FrequencySketch.java) | The class documents four-bit counters, four probes and periodic halving. It emphasizes how popularity history responds to change and how layout affects real CPU cost. | Measure a phase change explicitly. Use a simple exact key history so its bound and failure modes can be enumerated. This benchmark does not reproduce TinyLFU or Caffeine throughput. |
| [HashiCorp golang-lru, 2q.go](https://github.com/hashicorp/golang-lru/blob/main/2q.go) | The implementation has recent and frequent resident queues and a separate recent-eviction history. Recent hits promote, and new keys enter recent storage. | Compare first-touch treatment directly while keeping one resident LRU shared by both policies. Our bounded history holds rejected keys. It is a different algorithm from 2Q. |
| [libCacheSim, cachesim quickstart](https://github.com/1a1a11a/libCacheSim/blob/develop/doc/quickstart_cachesim.md) | One trace can be replayed across policies and capacities. Object counts and byte capacities are separate options. The guide warns about comparing algorithms on tiny sample traces. | Give each policy identical ordered requests, multiple seeds, and fixed object slots. Report phase-specific effects and a hand-checkable trace. This study has no production workload or object sizes. |

The external check uses a fourth artifact, [libCacheSim's example CloudPhysics CSV at commit 4b66d97](https://github.com/1a1a11a/libCacheSim/blob/4b66d9779f93ca9a9ead72b484fdaf754cbfd809/data/cloudPhysicsIO.csv). Inspection found 48,974 distinct starting LBNs, 118 distinct request sizes, 66,898 records with operation 2a and 46,974 with operation 28. Order is meaningful. Using only the starting LBN deliberately discards size and operation, so the resulting occupancy experiment has units of distinct request starts.
