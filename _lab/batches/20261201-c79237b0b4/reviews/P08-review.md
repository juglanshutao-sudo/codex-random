# P08 independent functional review

Reviewer /root, author /root/p08, V1 range_reel.py SHA-256 f437b26bc2af3f4960ac706029ffd7bb9561c385374c0cf834a41409f866b21d. I inspected the local media subset, explicit/implicit address transitions, shared map handling, union of physical ranges and staged output publishing.

I ran python -B range_reel.py extract demo/rundown.m3u8 to a fresh directory, opened plan.json, then compared all three .m4s files byte-for-byte with Python slices of the original 27,912-byte MP4. Segment numbers were 70–72 with discontinuity sequences 5,5,6. Separate FFmpeg decodes of the input and reconstructed playlist using -map 0:v:0 -f hash - both returned SHA256 6bbe7b4233fb390a325d57443acfa05c7884121e1b07772a34c5372d679c9322. A changed URI after the second implicit offset was rejected at line 13.

**R1. Accepted independence attribute lost in repacking.** A valid EXT-X-INDEPENDENT-SEGMENTS declaration is accepted and ignored by the parser, and reconstruction has no way to tell a downstream reader about independent decodability. Preserve the playlist-level declaration when it was present. Test both source cases and absence of invented independence. Owner /root/p08 requested to correct and return for recheck.

## Independent V2/V3 disposition

Rechecked range_reel.py SHA-256 3f33cadeb71a55186b2751f68efda23176d8849074cbb26c1ebc9809e73d0ebf. I created new copies of the source manifest with and without the declaration, extracted only sequence 72 in each, read both generated playlists, and verified the declaration appeared exactly in its source case. Both packages carried the prior map and discontinuity sequence 6. The full media slice byte-equaled original offsets [18644,27912). The CLI verified each package, then rejected a one-byte truncation of each media slice with exit 2. All 20 tests passed in the independent run. R1 is closed and the sequence-window/verification features pass.
