# Designing the booth
The game asks a viewer to keep one original three-reel short continuous by choosing the leader, starting the next motor and throwing a coupled picture/sound changeover. The picture and the soundtrack both come from the frame that actually crossed the illuminated gate.

| Direction | Organization, material and action | Decision |
|---|---|---|
| Auditorium | Black field and a single broad silver screen; floating keys disappear during action. | Gives the image room but hides the incoming machine's approach. |
| Projection booth | Warm ink, brass accents, a generous film window, compact side-by-side machine readouts and a working desk to its right. | Selected. The viewer can compare gate position, the original image, and hand controls without changing views. |
| Inspection bench | Cream graph paper, horizontal sprocket ribbons, two movable film strips, an oversized magnifier. | Good for post-show inspection; dragging strips would replace live timing with editing. |
| Theatre programme | Ivory broadside, tall serif names and three stacked poster plates; choose from a contents page. | Makes the films prominent but inserts a selection screen before the first operation. |

The opening screen places the film at left, the threaded leader and first action at right. Large serif headings belong to the theatre, tabular sans-serif numbers to the bench. Amber identifies a hand action. Blue-green belongs to the film and incoming light. One-column layout on a phone puts the gate above the hands. Pausing and manual stepping preserve a playable route for slow input. Reduced-motion preferences hold decorative scenery while leaving the gate counters and cue marks legible. The result belongs to the audience strip. Inspecting a tick shows its exact source or blank and its dialogue line.

Two implementation risks drive the verification: quantizing user actions on the simulation clock despite dropped paint frames, and scoring a genuine splice without assuming every late throw removes the same amount of picture and sound. A 24 Hz integer clock advances all ticks between paints. The motor has a half-speed pickup before reaching synchronous speed. A physical cut takes a few ticks after the second mark. Ink dots last four local source frames. Tests use instrumented manual observations as well as hand-computable miniature reels.
