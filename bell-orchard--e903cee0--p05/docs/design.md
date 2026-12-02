# Bell Orchard · temporal puzzle brief

**Project owner** P05 lead. **Path** bell-orchard--e903cee0--p05. **Player** a logic puzzler who enjoys making a short musical phrase. Program at most one bell strike per beat. Bells produce a direct pitch and a delayed echo on a second pitch lane, and recover for several beats after use. Reconstruct a target score, including note multiplicities, then listen to the result and progress to the next grove. Audio is optional.

The pre-registration Lights Out variant was dropped after the coordinator identified a competing modular-press claim. Its feasibility probe is retained under preclaim. The selected game reasons over time, delayed consequences, resource availability and a requested score.

## Consulted works

| Work and material read | Detail observed | Product decision |
| --- | --- | --- |
| [Ableton, Learning Music: Make beats](https://learningmusic.ableton.com/make-beats/make-beats.html), lesson text | A visible time grid lets players add and delete notes and read the pattern directly. | Use aligned pitch and strike rows. Our player places causes and reconstructs a specified output across these rows. |
| [Zachtronics, Opus Magnum](https://www.zachtronics.com/opus-magnum/), studio's feature description | Program a machine to meet a goal, then observe the working solution. | Make input programming, result comparison and replay one continuous activity. Only one short instrument schedule is in scope. |
| [Hexcells Infinite](https://store.steampowered.com/app/304410/Hexcells_Infinite/), publisher's description | Combines a handcrafted progression with generated puzzles. | Six lesson-like groves; V3 target is reproducible encore scores with an independently checked solution. |
| [Nicholas Rougeux, Making of The Color Printer](https://c82.net/blog/making-of-the-color-printer), design essay | Neighboring reference figures and engravings of varying line density. | Place timing specifications beside their playable bells and develop an illustrated specimen plate. |
| [USDA Pomological Watercolor Collection](https://archivesspace.nal.usda.gov/repositories/4/resources/651), archival description | Individual botanical specimens carry identifying information. | Named trees function as instrument identities in both the illustration and beat strip. |

The comparison scope is the material described above. No reference artwork, game instances or source code is included.

## Visual direction

| Approach | Layout, color, typography, material and interaction |
| --- | --- |
| Botanical woodcut · selected | Dark pine orchard specimen plate on warm oat paper. Hatching, curved cast bells, spacious editorial serif, small engraved captions. The three bells can be selected directly, then recorded on a shared score below. |
| Drafting workshop | Full-bleed blueprints of machinery, concise geometric sans and orthographic projections, calibration-strip timeline. Precise but metaphorically distant from pitch. |
| Nocturne | Midnight ground, pinpoint stars and dispersed constellations. Circular sequencing and slender sans favor soundscape over time indexing. |
| Music-roll loom | Continuous tan paper strip, squared slab type, honeycomb punches and an advancing playhead. Clear time axis but three delayed-response kernels compete for space. |

## Hypothesis and acceptance

An incremental solver that finalizes one beat at a time can support exact hints even when two bells have the same direct pitch. Baseline: enumerate complete schedules, reject illegal strikes, compare final three-lane counts. Variable: length and partial known placements. Reject the incremental solver on any difference. On 5/6/7 beats, 70/218/688 legal schedules agreed, with both unrestricted and beat-locked searches. Follow this V0 probe with executable engine tests and full campaign browser replay.

Accept when a player can choose a bell, schedule, correct a mismatch, hear or visually replay, resume and finish six groves. Test onset, tail and cooldown boundaries, doubled pitches, impossible partial schedules, persisted completion and exact suggestions. Browser JavaScript plus a static HTTP server are sufficient for normal play. This is an exploratory puzzle project; no commercial-demand claim is made.
