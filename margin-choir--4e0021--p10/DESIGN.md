# Authoring brief · 2026-12-01

Margin Choir, P10, /root/narration, margin-choir--4e0021--p10. For a local film educator or describer who has a source movie, captions and recordings. Deliver a reproducible standalone alternate cut, timed captions and a frame/sample ledger. The original short **Second Light** follows a boat past a dark lighthouse and a reply from the water. Its two voices, bell, light and recurring boat silhouette carry the narrative.

The author chooses an interval in source frames and permits either inline speech or a hold when speech overflows. Co-located holds follow sheet order. A hold duplicates the last presented image and delays subsequent source action and sound. Captions, plus any additional protected ranges, protect existing material against narration. Captions that begin exactly at a hold resume after it. Publish the descriptions as captions as well. Preserve stereo and reject unsupported inputs explicitly.

## Prior practice and scope

Sources inspected on 2026-12-01. The equipment purchase or adoption rate for an offline compiler is unknown.

- W3C WAI describes creating a separate video when descriptions do not fit: record speech, combine audio and leave a static image when a longer shot is unavailable. The guidance identifies the edit but leaves its timing and production tools to authors. [W3C, Description of Visual Information](https://www.w3.org/WAI/media/av/description/)
- Perkins School for the Blind publishes Veronica Lewis's account of describing a music video with her brother. They reviewed smaller sections, chose inline narration to preserve musical flow, and retried timing takes. This documents one actual workflow. Our local tool makes repeat takes interchangeable independently of their timing sheet. [Perkins workflow](https://www.perkins.org/resource/creating-audio-descriptions-music-videos-youdescribe/)
- Able Player's extended-description demo switches to a separately edited video and assigns its own caption and chapter tracks because the durations differ. We create the edition and corresponding caption file for such a player. [Able Player, extended video swap](https://ableplayer.github.io/ableplayer/demos/desc4.html)

## Acceptance criteria

Decode a known marked reel, follow every source frame through adjacent and co-located holds with at most one frame error, and reopen the exported caption track. Preserve protected source audio through two holds. Detect attempted overlap. Supply a watchable original film with distinguishable spoken narration, protected original sound, timing proof, source captions, remixable picture/score/voice scripts, and a self-contained render command. Reject timing mistakes before publishing an incomplete output. V0 isolates true frame duplication. V1 adds all inputs, editor and film. Compare transition behavior on fractional frame rates in the next deeper investigation.
