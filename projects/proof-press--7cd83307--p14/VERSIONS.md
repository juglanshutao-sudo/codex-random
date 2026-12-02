# Editions and checks

## V0 — composition and closure probe

Goal: distinguish an active position shuffle from its reverse and bound the size of a physical edition. A five-token oracle moves tokens directly around two overlapping cycles. Reversing the order changes CADBE to DABCE. Moving back through both inverse cycles restores ABCDE. A 39-position stress example closes only after 15,015 complete passes. It established the need to preflight period before printing. The probe did not produce an edition. [Probe](evidence/v0_probe.py) · [Output](evidence/v0.txt)

V0 identity SHA-256 of the standalone probe: `73f6eda9912cb40f11c7f227abf12e08374771d1e4953e37623bbd27e908931c`.

## V1 — Undertow, version 1.0

Added the parser, compiled pass and stage-aware period, paginated vector proofs, editable artwork, CSV rewind and printable inverse key. Eight blocks create sixteen rows over eight passes, and every movement rewinds. Exhaustive five-position canonical notation and inverse checks cover 120 maps. The command tests rebuild both ledger and XML, check the last change, reject a corrupted ledger and preserve an existing output directory. [Five checks](evidence/v1-checks.txt)

The first proof was rasterized in Inkscape at 760 px wide. The outermost channels meet at the tile edges. A paper-coloured halo around each numeral improves its separation from the adjacent engraved channels. The inverse key was separately rasterized and inspected. The numeral uses the renderer’s installed serif font, and a physical printer proof remains untested. [Proof preview](evidence/proof-preview.png)

V1 compiler file hashes (SHA-256):

```
0b7db019d15392450b64a29544d711df2e590766ba517380db806fb0a213eef5  press.py
7f28e717ef9347820efda699365a6200bb6c48bd252f5414bb609d0b443f36d4  score.py
0d5a986eb23e58c915f1bff8db6eb030e4cbbfe64e99c8388143be12486d5f76  artwork.py
```
