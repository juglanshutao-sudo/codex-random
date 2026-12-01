# Stage record

| Stage | Goal and change | Check | Remaining work at handoff |
|---|---|---|---|
| V0 | Isolate the direction of a three-agent rotation. Enumerate all permutations of the three initial singleton bundles. | Only successor rotation turns utilities (2,2,2) into (8,8,8). Run `python3 evidence/v0.py`. [Raw output](evidence/v0.txt). | No allocator or verifier in the risk probe. |
| V1 | Build deterministic sequential allocation, a standalone replay checker, exact valuations and an exercised five-agent fixture. | Eight tests cover 729 exhaustive and 200 seeded instances, a four-way exchange, forged traces, witnesses, fractions and file I/O. [Validation](evidence/v1.txt). | A student currently reads the exchange history in JSON. A proposed V3 adds a narrated replay with per-agent before/after bundle values. |

[evidence/v0.sha256](evidence/v0.sha256) and [evidence/v1.sha256](evidence/v1.sha256) identify the versioned artifacts. Their paths are relative to the project root. Recheck with `sha256sum -c evidence/v1.sha256`.
