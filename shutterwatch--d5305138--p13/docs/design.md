# 闭馆之后 · Shutterwatch — design contract

Owner `/root/p13`, batch `20261202-d5305138`, P13. Native terminal, Python 3.11+ standard library, original levels and prose. Recovered version 1.0.1 retains the original design below. The original working files disappeared in an environment replacement; this document is restored from the same owner's earlier conversation/code history, not newly invented scope. Independent V2/V3 remain pending.

## Experience and complete scope

You are the last night archivist of the Municipal Memory House. At dawn a clearing crew will pulp the collection. Retrieve records without harming its guards. Another testimony may be worth the extra time, noise and equipment needed tomorrow. A separate guided tutorial and seven authored operations use different decision structures:

0. 最后一课: movement, a light, a door, taking evidence and extraction.
1. 借阅清单: quiet perimeter versus lit metal shortcut; optional names build support.
2. 回声库房: choose two of three bundles; metallic sound paths and acoustic doors.
3. 临时停电: lights and extraction shutter share power; restore it or prepare a separate escape.
4. 两人夜班: local reports draw a partner to old evidence; loop around the investigation.
5. 最后一班车: a 70–179 tick vehicle window versus a prepared mechanical lift.
6. 沉重的证词: a heavy ledger cannot fit back through the arrival vent; prepare the return gate, or drop/retrieve it.
7. 永不清空: copy two databases, restore power, transmit, then escape before a 120 tick lockdown. Earlier support can open a side exit and changes the epilogue.

After 1, operations 2 and 3 may be completed in either order; then 4; then 5 and 6 in either order; then 7. Practice uses a separate profile and unlocks every operation.

## Rules and interfaces

Four-way movement. Coordinates `(x,y)` start at the upper left, zero-based. Creep costs 3 ticks, walk 2, run 1. Guards usually move every 2 ticks. Heavy evidence adds time/noise and forbids vents. Inspection never spends time; invalid commands are atomic. The command prompt is an unlimited pause.

`perception.py` owns supercover corner-blocking sight, 90-degree directional cones, light and smoke, and Dijkstra sound propagation. Every entered tile absorbs energy: stone 2, carpet 4, metal 1, glass 2, vent 4; a closed door adds 7. Walls block. Movement emission separately depends on surface and stance.

`ai.decide(guard, observation, navigation, tick)` never receives the player or session. The navigation callback contains only geometry, doors and other guard occupancy. Direct sight, heard sound and dated received reports update each guard's own memory. A heard noise cannot independently establish visual pursuit. Reports are local and delivered two ticks later; stale reports expire. Lost contact leads to checking the last evidence coordinate, an 8-tick search and patrol return. No global homing.

The player sees a known floor plan, currently visible guards, remembered old positions, visible cones and only physically audible events. Unknown guard/door changes do not become live map knowledge. Costs and latest exposure reasons are readable without color/audio. `peek` changes the observation origin for one frame while the body remains put.

`Session.command(text)` is authoritative for both interfaces. Accepted commands record a full-state SHA-256 plus a public summary including the actual visible/remembered map. Replays re-execute the initial seed/config and every command, rejecting the first digest/visible-summary discrepancy. JSON saves include current state, history, content/rules version and integrity checksum; atomic replacement keeps a previous valid backup. Reopening checks the state against re-executed actions, not just deserialized positions.

Four limited tools: coin creates remote sound, smoke temporarily cuts sight, cloth covers one lamp, wedge delays a shut door. Supplies carry between missions; optional evidence grants support and limited credits. Completed operations cannot be farmed. Retreat preserves consumed stock but unlocks nothing. Restart explicitly rewinds the current entry checkpoint, including stock/rewards. Mandatory goals are solvable without consumables.

## Four terminal design directions

| Direction | Organization | Assessment |
|---|---|---|
| Dispatch transcript | Scrolling narrative without a map | Accessible but makes spatial inference opaque. |
| Museum plan | Calm monochrome plan with labels outside | Clear architecture but weaker live/remembered danger distinction. |
| CRT wall | Several panels and scan effects | Atmosphere at the cost of redraw and information noise. |
| Field notebook — chosen | Compact ASCII plan, evidence strip, contextual objectives | Connects actions to observed causes without audio or color dependence. |

Single-width ASCII map glyphs, Chinese explanation outside. An 80-column terminal stacks sections; narrower windows reduce map spacing. No realtime animation. Help remains accessible. First screen is playable, not marketing. PNG evidence is a rendering of captured terminal output and must not be called a browser or desktop screenshot.

## V0 recovery protocol

Restore the original known-answer test before implementation and execute it again; preserve the current missing-module failure. A loudness-10 corridor sound reaches beyond an open door but not a closed one. Diagonal rays cannot slip through a corner wall. The AI interface contains no player/session parameter. Follow with dynamic hidden-position equivalence, local delayed report integration and end-to-end play.

## Acceptance

Run current real CLI tutorial, whole campaign, capture and retreat. Save mid-mission, terminate the process, reopen and continue; compare full action stream/digest with uninterrupted play. Exercise actual POSIX keys via PTY and inspect terminal renders. Freeze current source before independent README-first blind play. Original 1.0.0's 33 tests / 723 commands / old digests are historical facts, not recovered-run evidence.
