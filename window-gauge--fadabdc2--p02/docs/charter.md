# Window Gauge / 变宽滑窗的秩误差

Project P02, registration 611, batch 20261201-fadabdc2. Owner P02. Research for streaming statistics engineers.

Run a stream through a bounded sketch, change its query width, and inspect exact and estimated quantiles after distribution changes. The research target is the accuracy of random time stratification at a fixed record budget. The engineering target is an auditable experiment plus a replay tool accepting user measurements. A maximum horizon allows short queries to be followed by wider ones. The historical whole-stream deterministic sketch (registration 50) has a different expiration and query model.

Implementation follows the frozen protocol in protocol.md. First test full-retention identity, partial boundaries, weighted quantiles and window expansion. Implement one online interface shared by stratified, pooled and periodic samplers. Probe the ability to survive misaligned boundaries on a short seeded example, save the observed outcome. Then implement fixed paired seeds, independent exact evaluation, controls, bootstrap and evidence exports plus an arbitrary stream replay. Acceptance requires checking raw outputs, memory bounds, rank scores, replay behavior and a full independently repeatable run. Independent reviewers assess literature, implementation and replication.
