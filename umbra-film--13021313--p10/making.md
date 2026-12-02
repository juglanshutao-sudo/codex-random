# Making 伞骨下的四时

## Commission and success conditions

For a viewer, play a complete wordless short. For an animator, change the editable shot score and render one shot without cutting a movie by hand. A golden bird seeks refuge from the rain, spends a summer on the canopy, leaves, and returns to the familiar umbrella in snow. A silhouette small enough to read on a phone and a sound that lands on the cut are the two risks. Budget six cuts, hand-authored drawing code, synthesized stereo audio, Pillow, NumPy and FFmpeg. Stop when the six-shot arc decodes end-to-end, the shelter holds rain out, edits survive a single-shot rerender, and a fresh viewer has examined the prints. The independent report records how much of the intended story actually reads.

## Four staging ideas

1. A 1:1 overhead puddle would tell the story entirely in reflection. The water would swallow the bird's eye when reduced.
2. A single lateral paper theatre would allow one continuous garment-and-canopy silhouette. It would give the bird the same size for the entire story.
3. A split seasonal quadriptych would place four times on one page. It would reveal the return before the departure had registered.
4. **A widescreen riverbank woodcut** moves from landscape to paired portraits and back out to winter. Preserve a vermilion canopy and a small ochre throat across seasonal inks. Negative space ahead of the bird carries the departure. Close cuts supply changes of scale without explanatory intertitles. Selected for production.

## Reading table · 2026-12-01

- Lucas Seastrom describes the camera's passage from mist to inn sign to harbour and then through the inn. Our scenery moves by depth and occludes figures. A rigid lateral truck has less volumetric depth than the dolly in the original. [Walt Disney Family Museum, 2016](https://www.waltdisney.org/blog/machine-imagination-walt-disneys-pinocchio-and-multiplane-camera)
- Cleveland's description of the 1857 *Sudden Shower* identifies diagonal rain, a remote shore, and figures hurrying across the span. Our rain is legible against light sky and a near-black foreground. Its lines are digital marks with less local variation than carved blocks. [Cleveland Museum of Art, 1985.318](https://www.clevelandart.org/art/1985.318)
- The NFB describes moving optically photographed sound rhythms to the image area of *Synchromy*. We share a shot clock between audible wing impulses and flight poses. The score synthesizes a field of air and distinct small calls and leaves space between them. [National Film Board of Canada](https://www.nfb.ca/film/synchromy/)
- Read the native branch's core, design methodology and Wish toolkit. Used four materially different staging ideas, a small risk test and actual decoded frames for review. The local implementation uses the existing Python and FFmpeg installation. [Codex Designer, native branch](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)

All film imagery, character and bird poses, shapes, music, foley, shot durations and scene choreography originate in this project. The linked works are references only. No third-party stills, performances, samples or source code are included.

## V0 · dry zone

`python evidence/probe.py` generates the triptych `evidence/v0-canopy.png`. A fixed bird coordinate switches from exposed to dry and back as a 64-pixel canopy travels. The assertion passed. It establishes a mechanism; an audience must still recognize the much smaller silhouette in a landscape. Freeze includes this script and its generated plate.

## V1 · first cut

The six-stage score now drives 504 original frames, independent near/middle/far offsets, a passing red umbrella, changes of season and a stereo cue track. Full render and a contact print from the encoded MP4 succeeded. A complete FFmpeg audio/video decode returned zero, with 800 × 450 H.264 and two channels of 44.1 kHz AAC over 25.20 s. Opened the decoded contact print and the shelter frame at 5.95 s. The five malformed-score cases were rejected, and all six paintings repeated deterministically at a fixed instant and differed at the later sample. Commands: `python render.py`, `python evidence/check.py`, `ffmpeg -v error -i film/under-one-red-roof.mp4 -f null -`. See `evidence/v1-probe.json`, `v1-frame.jpg`, `v1-contact.jpg` and the encoded-output hashes. Story legibility and differences of depth across cuts need an independent viewing.

## V2 · shelter, takeoff and seasons

The independent V1 reader saw a floating bird and a cut directly onto the canopy. The second shot now places its claws on the light lip of a textured bank stone. The roof is lower and its hem remains in frame. The bird pushes off, flaps around the exposed edge, then settles above a rib before the summer cut. Spring branches carry small pale catkins with open sky between twigs. Summer branches carry connected, dark crowns. The winter wait, canopy silhouette and final return retain their positions.

Ran `python render.py`, `python evidence/reel.py v2` and a complete FFmpeg null decode. The separately archived encoded-output hashes identify this cut. Opened the five uncaptioned frames at 5.85, 6.20, 6.55, 6.85 and 7.40 s and the two unlabeled grayscale panels, 224 pixels wide apiece. The bird stands on the stone, gains height clear of the red edge and alights. The forked spring crown and filled summer crown remain distinct in monochrome. In this cut, the summer crown still has overly rounded clumps and the contact with the umbrella lacks a distinct audible impact.

## V3 · paper as a sounding surface

To develop the relationship between sound and motion noted in the McLaren reading, the two landings now share a frame clock with an original impulse played through four inharmonic membrane modes. Two brief toe clicks precede the decay. In spring the bare paper rings. In winter higher modes decay faster and the impulse has a lower fundamental. Only the rib under the claws dips and rebounds. The editable airborne interval controls wing strokes and both contacts. To extend the multiplane treatment, a separate summer bough moves past the camera and throws a softened leaf pattern onto the dyed cloth. The summer crown uses groups of tapered leaf blades. The snowy wide hold retains its empty interval.

Rebuilt the whole movie and the shelter shot separately. The latter decoded as 72 picture frames of 3.60 s. The complete cut decoded as 504 frames of 800 × 450 H.264 plus 44.1 kHz stereo AAC, at 3,575,053 bytes. The encoded audio measured −17.7 LUFS integrated and −3.2 dBTP in FFmpeg's EBU R128 meter. Opened the final contact print, uncaptioned flight strip and reduced grayscale seasons. A complete ffplay run used virtual video and audio sinks. The playback and signal tests verify the streams and timing. Subjective loudspeaker listening was unavailable.

The spring landing occurs at frame 143 / 7.15 s and the winter landing at frame 462 / 23.10 s (counting from zero). The 100 ms windows beginning on those frames contained −13.61 and −19.27 dBFS in the respective membrane bands, versus −19.30 and −57.32 in the same windows of V2. This measures the presence of the newly assigned events. It does not establish whether listeners recognize the material. The flex check found both ribs initially still and displaced downwards by over four pixels one frame after the strike.

Reproduce with `python render.py`, `python render.py --shot shelter --output shelter.mp4`, `python evidence/check.py`, `python evidence/reel.py v3`, `python evidence/sync.py` and `ffmpeg -v error -i film/under-one-red-roof.mp4 -f null -`. To repeat the version comparison, export the V2 movie from batch commit `3e781982` and pass its path to `evidence/sync.py --v2`. The V3 hash, stream probe and two frequency-window measurements are in `evidence/v3-*`. The remaining aesthetic limitation is a single stylized side-on riverbank throughout the year.
