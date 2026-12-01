# Extraction contract

Frame Reliquary is an offline command for an artist or archivist who needs the displayed stills and the author's timing from an APNG. Their work starts with an animation file and ends with transparent, consistently sized PNGs that can be opened in an editor, alongside a JSON manifest that identifies the source file, control rectangles, operations, rational timing, play count and output files. Scope is one playback cycle. Sprite atlas packing arranges independent images spatially. An edit decision list sequences clips. This workflow reconstructs each image from the history of overlapping rectangles.

## Evidence behind the design

The existing APNG Disassembler exports one full-canvas PNG per animation frame. Its documented remux approach demonstrates how a normal static PNG decoder can decode a cropped frame. The project's Node wrapper shows how a production asset script can invoke the executable. These establish a documented workflow, without claiming a user interview. [APNG Disassembler](https://apngdis.sourceforge.net/) · [Node wrapper](https://github.com/vHeemstra/apngdis-bin#usage)

The W3C definition fixes the order of compositing, emitting a frame, and then disposing of the affected rectangle. A zero delay denominator means 100, and a separate IDAT poster supplies no pixels to the animation. These details determine the hand-calculated oracle and the manifest. [PNG Third Edition, animation](https://www.w3.org/TR/png-3/#11acTL)

Pillow returns full displayed canvases and includes a separate default image in its frame count. Its animation iterator alone cannot supply encoded rectangle pixels for a compositor; the implementation can instead use its static PNG decoder on each isolated tile. [Pillow APNG sequences](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#apng-sequences)

FFmpeg's APNG demuxer splits frames at controls and can ignore looping. Decode a single cycle with frame-rate passthrough to compare the resulting RGBA sequence. The independently parsed fcTL fields supply the exact timing in the manifest. [FFmpeg APNG demuxer](https://ffmpeg.org/ffmpeg-formats.html#apng)

## Acceptance and risks

- Exercise the production command against an original artwork and re-open all exported PNGs at full canvas size. Identify each frame and input by SHA-256.
- Use a three-pixel red base, a translucent blue OVER with PREVIOUS, a green replacement with BACKGROUND, and a transparent replacement. Compare bytes against the four manual frames and an independent animation decoder. Repeat with a separate opaque poster, and use a partially filled first frame to detect leaked poster pixels.
- Preserve encoded numerator and denominator, exact cumulative start and cycle length, zero/finite plays, and the source control's byte offset and sequence number. Recover fractional timing exactly after parsing JSON.
- Check chunk boundaries, checksums, frame order and count, and report failures without a partially published directory. An existing output belongs to its caller.
- The two main uncertainties are contamination by the excluded poster and accidental double compositing if a decoding library returns an entire displayed frame. A second implementation and a hand-derived pixel sequence exercise both.

Owner is `/root/p05`, batch `20261201-d87c50`, slot `P05`. This is a demand-driven creative asset tool. The project folder contains all runtime source, fixtures, tests and evidence. The lab coordinator owns batch registration and publication.
