# V3 implementation contract — dated investigation and perimeter cooperation

Owner `/root/p13`; same batch/project, native terminal. This contract is written before the V3 production changes. Parent has authorized implementation without further confirmation. No independent approval is implied. Historical reviewer `/root/review_creative` already knows the old maps; the eventual recheck is not a new first-time blind play.

## Concrete change in player decisions

V1 sends every responding guard toward one old coordinate. V3 makes a reported disturbance create a bounded case: the reporting guard investigates the evidence, while a recipient approaches a distinct corridor/outer post and watches away from the evidence. A coin can draw one guard off a route while the partner still covers a crossing. Waiting for a report to age or closing a sound-blocking door can change which crossing is covered. A fresh local sighting overrides a borrowed assignment. Expired reports cannot restart a search.

No global commander sees the player or all guard beliefs. AI receives only its own state, legally sensed observations, a static blueprint and a geometry-only step callback. Sound recipient selection uses the same physical attenuation as before; report delivery remains two ticks later. A report contains the sender's own dated evidence, its own position, evidence type/strength and expiry. Receiver slots follow the shift's static ID roster, transmitted in the report, never hidden player/guard positions or the live number of recipients. No relay refreshes timestamps.

## State and deterministic rules

Version 1.1.0, rules 2. Each guard has a current case with anchor, source guard, original evidence tick, strength/type, expiry and a receiver slot. The direct witness is investigator; only an actually delivered winning report can assign perimeter duty. Identical-time conflicting reports prefer stronger evidence, then stable sender ID, so two guards hearing the same event can resolve who checks it. Direct sight has priority over reports.

Evidence is fresh for 8 ticks. Perimeter candidates are found using only static walkable blueprint cells (guards cannot use vents): one candidate per branch leaving the evidence, in a 2–3 step band when fresh and a 4–5 step band when aged. Prefer straight two-sided crossings before degree-two boundary corners; avoid the reporting guard's approach branch when another branch exists. At the post, watch outward. At evidence age 8, choose an outer post; this must change actual navigation, not only a label. Sound cases expire after 18 ticks, sight cases after 24. Acceptance rejects reports older than 12 ticks or already expired. An assignment never extends the original expiry. No candidate/unreachable dynamic route means wait/search locally until expiry, never teleport or query the hidden player.

A sighting or new sound can create a new local case and replace perimeter duty. A source arrival triggers finite search. On expiry, clear the assignment and return to the existing patrol. Save/replay serializes cases, role, post, phase, report queue and legally heard reports; invalid input remains atomic.

## Authored encounter and communication

Retain all eight missions, documents, prerequisites and endings. Adjust mission 4's second patrol toward the east passage so the two guards can hear a plausible local incident through/open near its door; no extra omniscient guard or mandatory forced alarm. Provide ordinary-command examples showing a successful evasion and a failure from the same cooperation encounter. Full author campaign is revalidated and repaired only by legal commands if timings change. Old full campaign, capture, retreat, and their replays remain intact as version-1 records.

Player feedback: visible guard modes distinguish investigation/perimeter watch. Only a physically audible report/acknowledgement grants dated case intel, stored as the heard historical message; live hidden roles/locations are not displayed. An `intel` query may show elapsed age and declared expiry from those messages. It does not consult current hidden guard state. Fresh/aged/expired status must be legible without color. Preserve 80-column layout.

## Compatibility and historical preservation

Freeze the unchanged 1.0.1 package as `shutterwatch.legacy_v1` before editing core code. It is the actual old engine, not an oracle for the new behavior. New default saves use a rules-2 filename. Current replay automatically dispatches a verified rules-1 envelope to the frozen legacy reader; new gameplay load refuses a rules-1 save with the exact legacy command to continue it. Do not silently migrate a running case, overwrite an old save, or claim identical maps/digests after changes. The legacy runner can continue old saves and verify old action/state/visible-map records.

## Red/green and falsification protocol

Before implementation, reproduce P13-CR-OBS-001 with legal tutorial commands and assert that extinguished/covered lamps advance the lesson. Add a small corridor case with hand-known posts: evidence (5,1), sender (3,1), listener (11,1) must yield the listener's fresh post (8,1), aged post (10,1), and no task at expiry. The small independent reference model imports no production AI, sound, sight or navigation. It uses a declarative case timeline and independent Bellman–Ford sound distances to test transport, not a call back into the implementation as its oracle.

Additional targeted checks: simultaneous evidence tie; newer local observation wins; stale/duplicate report never refreshes; closed-door communication cutoff; reversed guard iteration doesn't change who sensed the original event; hidden-player counterfactuals for the entire active cooperation interval; save/reopen while reports are in transit and while roles are active; tampered public intel/digest rejected; fail/retreat/restart preserve the documented stock rules. The authentic mission example must use only ordinary commands and reach distinguishable tactical outcomes.

Then execute the complete eight-mission CLI, standalone replay, mid-action-sequence process-boundary save/resume, tutorial/capture/retreat/timeout, actual POSIX PTY (including the repaired light lesson and cooperation intel), and inspect rendered captured text. All new evidence goes under `evidence/v3/`; old raw files stay version-labelled and unchanged. Root freezes the new source; original independent reviewer performs final recheck.
