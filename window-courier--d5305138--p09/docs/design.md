# Window Courier design — restored V1 1.0.1

Project `20261202-d5305138-P09`, owner `/root/p09`, 2026-12-02.
The execution environment was replaced after the first unpushed V1. This is the
same project, reconstructed from the owner's actual implementation history.
It is a new source freeze; old test logs and old hashes are not current evidence.

## Complete workflow

Python standard-library CLI: real input file + link parameters/fault rules →
independent sender/receiver state machines → recovered bytes, full event ledger,
exact wire/decision trace → verify, inspect, replay and SVG render. No real TCP,
network socket, browser or hardware claim. Input <=16 MiB, in memory.

## Wire identity and biggest risk

M=2**seq_bits, 1<=window<=M/2. The default header carries explicit finite epoch
and finite seq. Sequence wraps after M frames; epoch increments and is never
reused within a session. DATA+FIN exceeding M*2**epoch_bits is rejected before
sending. This enlarges the visible identity namespace; it is not indefinitely
safe transport with only b wire bits. The optional seq-only baseline keeps
epoch zero and deliberately exhibits old-DATA and old-ACK aliasing after wrap.

Header: magic(2), version(1), kind(1), uint32 epoch(4), uint16 seq(2), uint16
payload length(2), payload, CRC32(4), big endian. No absolute frame index, tx ID,
attempt number or hidden generation is transported. Config restricts the valid
epoch and sequence bits within the physical fields. Receiver.receive(raw) has
no original source, expected length/hash, sender cursor or channel metadata.

Each run starts an isolated fresh session with an empty channel and both
frontiers at (0,0). No restart, handshake or cross-session injection model.
Channel lifetime L defaults to 100 ticks: delay==L arrives; delay>L expires at
L. ACKs have their own birth times. Epoch-mode safety does not rely on small L,
but eventual completion requires successful needed DATA and ACK deliveries.
CRC32 detects modeled single-bit faults; it is not authentication.

## Modules and semantics

- wire/config: strict finite capacities, actual raw encoding and CRC checks.
- protocol: sender window and independent timer generations; receiver buffers
  current-window frames, re-ACKs recent duplicates, appends only contiguous
  DATA, closes only on contiguous FIN and continues re-ACKing recent frames.
- faults: first matching rule overrides seeded random loss/duplication/jitter/
  corruption. Rules use only visible kind/epoch/seq, observed occurrence or tx.
- simulation: integer event heap, arrivals before expirations before timeouts;
  same-priority ties use insertion order. Full drain observes late copies after
  sender completion. max_time/max_events produce explicit incomplete outcomes.
- oracle: imports neither protocol nor simulator; exact source/output equality,
  independently reconstructed delivery payloads/offsets, closure and file hashes.
- bundle/CLI: fresh output dirs, input.bin/recovered.bin/events.jsonl/
  decisions.json/manifest.json/verification.json. Replay reexecutes state machines
  and verifies each wire packet and send time; no silent RNG fallback.

## Restoration order and acceptance

Restore this design and frozen experiment before core code. Reexecute the V0
modulo-alias assertion and preserve its actual failing output. Restore all
functional components and the 21 semantic/CLI tests, then run fresh 288-condition
matrix, failure and success replays, outside-source installation and actual
render viewing. Source digests exclude mutable metadata/review bookkeeping.
V2 stays pending independent review; V3 witness reduction is proposed only.

CLI is the intended interface, following the previously read Codex Designer
methodology. The trace view is an exact diagram, not a screenshot. A lane ledger
was chosen over circular sequence wheels, progress plots and aggregate heatmaps
because causal old-copy/retransmission order must remain directly inspectable.
