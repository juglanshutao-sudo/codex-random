# Instrument and software comparisons

Sources opened and read on 2026-12-01. Each documents a piece of the workflow. The intended user and the value of a per-frame ledger are design inferences. No composer interviews or listening-panel evaluations have been conducted.

| Source | Direct observation | Decision and remaining difference |
|---|---|---|
| [Yamaha Innovation Road, Tabletop Organ](https://www.yamaha.com/en/about/experience/innovation-road/collection/detail/1005/) | Its 25-key tabletop organ uses a hand-operated rod to force air through reeds. | Write the pump line as a single sequence of nonoverlapping hand strokes. The score accepts a wider pitch range and arbitrary polyphony. It has no fingering or return-stroke biomechanics. |
| [Metropolitan Museum of Art, Kaufmann & Sohn harmonium](https://www.metmuseum.org/art/collection/search/505026) | The catalog describes bellows, a brass free-reed set, keytail pallet valves and hand-operated controls. The forte stops open slots over the windchest. | Use independent key and registration events. Our invented stops switch voiced ranks and change total demand. The museum instrument's forte shutters and expression mechanism are different. |
| [Mason J. Matthews, US209496A, description and drawing](https://patents.google.com/patent/US209496A/en) | Matthews distinguishes a reservoir from feeders and remarks that the number of sounding reeds changes resistance. His design couples auxiliary bellows and springs for expression. | Every open key/rank pair shares a budget. The model retains an explicit exhausted state but supplies no calibrated compliance curve, shutters or expression bypass. |
| [Csound manual, GEN10](https://csound.com/manual/scoregens/gen10/) | The documented tables build different spectra from weighted harmonic partials. | Three weighted spectra give the ranks separate colors. Our signal generator adds Nyquist filtering, articulation and pressure-dependent amplitude. The Csound recipe alone has no pump notation, depletion record or synchronized cue cuts. |

The practical task is revising the timing of a stroke against a sustained chord and hearing the same cue again. Yamaha documents the required performer action and the museum documents key/stop coordination. The score-to-WAV-and-ledger editing loop is this project's proposal for that task.
