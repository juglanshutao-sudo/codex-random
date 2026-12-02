# Port of Masks · 港口面具巡游

For three people passing one screen, or one printmaker playing all three turns. Each draws a face, coat or gait on a hidden strip. Two chosen seam marks survive each fold. The reveal is an upright harbour figure with an original SVG exhibition sheet. P12 · 20261201-heliograph-4e0021 · /root/printmaker · port-of-masks--4e0021--p12.

## Reference observations, 2026-12-01

- Wendy MacNaughton's workshop describes extending a few lines beyond each fold and concealing the rest. Our inference is to pass two discrete x positions, sufficient to join shapes without disclosing identifiable cutouts. Her lesson addresses paper and people in the same room. [National Gallery of Art](https://www.nga.gov/stories/articles/exquisite-corpse-kerry-james-marshall-and-friends)
- MoMA's object 260.1935, *Nude* (1926–27), is a 35.9 × 22.9 cm composite in ink, pencil and coloured pencil by four collaborators. Its upright sheet informs our portrait format. The museum object establishes the visual premise but offers no editing or digital handoff workflow. No image or artwork was copied. [MoMA](https://www.moma.org/collection/works/35701)
- The digital Exquisite Corpse instructions describe three bands, hint lines, and undo/redo plus pen-size keys. That precedent covers the common game. Our authored harbour cast, opaque same-device handoff, portable drawings and procession broadside supply our own artistic reason for another version. [Exquisite Corpse Art Game](https://www.playexquisitecorpse.com/about)

## Four visual structures

| Direction | First action & visual grammar | Small screen and cost |
|---|---|---|
| Pass-and-fold cabinet | Draw on a cream strip above two dark folded leaves. Large book serif, two-colour relief, vermilion register marks. Negative space leaves room for the pen. | Stage before tools, one opaque surface at handoff. Clear confidentiality and modest rendering work. Selected. |
| Artist's desktop | Pick up a simulated nib from a crowded teal bench, loose sheets viewed from above. Marginal pencil script and fine paper shadows. | Tool tray competes with the drawing area on a phone. Large illustrative overhead. |
| Parade poster wall | Choose from narrow, richly coloured full-height performer posters, tightly set headline capitals. | Attractive portrait carousel, but seeing finished figures first steers new collaborators toward imitation. |
| Live shared drawing board | Pick a lane on an exposed blackboard with grease-pencil strokes and wide empty margins. | Lanes stack neatly but showing simultaneous surfaces undermines handoff. |

The selected gallery is a cycle across one tide: The Dawn Crier, The Net Mender, The Last Lamplighter. Birds, netting, harbour lights and wading feet are drawn from original paths. Nine woodblocks can be recombined, overdrawn or omitted. Desktop gallery uses all three figures; the game always offers a single active band.

## Acceptance set before implementation

1. Closing any band destroys its visible geometry and clears its undo stack in the UI. Reloading a handoff must return to the same closed state. Opening the next fold must expose exactly two upstream coordinates and no previous stroke or plate.
2. User marks stay clipped on all four boundaries in the editing surface and SVG proof. Altering the outgoing pair changes both sides of the revealed join. Undo works for strokes and block changes. A keyboard-only artist can create a real mark, seal, pass and reveal.
3. Complete desktop and narrow three-fold relays. Reject invalid or inconsistent files atomically. Export, reopen JSON at handoff and reveal, and independently render the SVG. Capture actual desktop, phone, keyboard focus and finished work.
4. Ship an authored three-character procession as a second playable/viewable work with its own short performance score and printable sheet. The program works offline without a framework. Compare the digital register marks against a physically folded sample in a later proofing pass; physical print quality will require separate evidence.
