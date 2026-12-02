# Version Cairn

A maintainer curating workstation plugins receives a set of incompatible format requirements. Given the exact offline catalog, they need either one reproducible selection or a short list of requests they can reproduce and reconsider. Many catalogs label releases by edition, season or capability. Labels here are opaque strings. Catalog order states preference explicitly. Requests accept a finite set or all labels, so an adapter can expand its own range language before calling Cairn.

The core challenge is late requirements on already selected releases, including back-edges. Start with an exhaustive four-assignment feasibility probe, implement dependency search with reversible choices, then compare to a total-assignment oracle over an exhaustive small graph family. Verification must check exact dependency closure and catalog/request identity. For failures, minimize the request list by deletion and attach an independently checkable assignment for each drop. A learner can inspect, change and retry a request. Choose a local Python CLI for reproducibility. No installation, registries or network services are needed.

Owner /root/p13. Artifacts and checkpoints are relative to this project. The lab coordinator owns repository integration and independent review assignment.
