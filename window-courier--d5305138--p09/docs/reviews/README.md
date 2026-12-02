# Independent review status

Recovered V1 1.0.1 is **pending independent V2 review**. The owner is `/root/p09`
and cannot approve its own work. The earlier unpushed V1 was lost during the
execution-environment replacement; no old approval or hash binds this source.
Root will provide an immutable commit/tree and its canonical source digest.

Review actual current code and new evidence under `evidence/recovery/`:

1. Brief/README and explicit epoch/TTL/fresh-session contract.
2. wire.py field layout and Receiver.receive(raw) information separation.
3. Full unittest, frozen matrix and both stale DATA/ACK witnesses.
4. Independent oracle mutations, strict missing/extra/altered replay decisions.
5. FIN/final ACK, capacity, same-tick RTO, lifetime and resource budgets.
6. Inspect actual CLI and PNG/SVG. PNG is a rendered event diagram, not screenshot.

No V3 witness reducer is implemented yet. A future reducer must preserve error
class and wire decision matching, and only claim 1-minimality under a specified
reduction neighborhood when actually verified; never a global minimum claim.
