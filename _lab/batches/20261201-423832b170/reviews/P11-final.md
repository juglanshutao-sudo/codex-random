# Seed Home final independent recheck

**Snapshot** `8c30a53d41bf6e03cc982b61ff99089a814c03e0`
**Reviewer** P10, after screenshot-only blind review of V1 and targeted V2 rechecks.

Independently ran a one-seed-at-a-time oracle on all nine final campaign roots. For each reachable decision it enumerated filled pits and legal directions, updated occupancy after each drop, tested pre-drop occupancy to determine a relay, and counted paths to Home. It compared each transition including token consumption against the product and cross-checked solver results with the separately computed shortest length and win count. Across 190 decision states and 496 actions, including 53 reverse-direction actions, all comparisons agreed.

| Plot | Shortest harvest | Complete paths |
|---|---:|---:|
| first | 6 | 1 |
| fork | 6 | 1 |
| wide | 5 | 1 |
| silence | unreachable | 0 |
| twins | 6 | 2 |
| mystery | 9 | 1 |
| wind | 7 | 1 |
| graft | 8 | 1 |
| winter | 9 | 1 |

Eight solution certificates and one closure certificate passed verification. Following each available shortest line through the journal and decoding its serialized history reproduced identical states. Ran the frozen browser script in Linux Chromium via local HTTP. The 320/390px compact checks, static reduced-motion trace, classic and reverse-token harvests, proof download, branch comparison, rejected import, journal transfer to a separate touch context, and normal-motion skip passed. Inspected the V3 turn-token image. The counterclockwise track and explicit armed button agree. V2's compact-label and static-replay findings remain closed. This scope does not cover physical devices or other browser engines.
