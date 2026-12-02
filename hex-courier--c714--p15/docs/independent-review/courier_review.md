# Hex Courier independent release review

## Blind visual notes

I inspected desktop.png, mobile.png and certified.png before the reviewer brief, source, or author's notes. The sailboat, matching envelope/flag, dashed C2 outline and the letter's B3/C7 addresses made the first move and first assignment legible. The forecast and numbered shoals suggest a tide-dependent path. I could not infer whether legal landings use the current or next tide, whether a flooded departure is allowed, or how the seven-turn certificate can be checked. The certified screenshot clearly shows delivery and all three turn counts, but preserves the introductory instructions in the manifest. The mobile composition keeps map and controls together and moves the manifest/forecast below them. Cell addresses and the small legend look particularly hard to read on the mobile screenshot. The paper, ink, map stippling and postal seals give the screen a consistent nautical character. No obvious cropped controls or overlapping text.

## Independent test of 454b9dfe8e59cd3affa959847f0942fd2d70b547

Reviewer: courier_review, a separately assigned agent. I did not author, edit, or test this implementation before this review. I read the supplied portable HTML/JS, README, demo, references, iteration diary and original tests after writing the blind notes. I tested one baseline release and will record an independent retest when the next frozen revision appears.

I ran `node tests/rules.js` in the frozen project and `python -u /tmp/c714-courier-independent/verify.py <frozen-project>` against a loopback server with Chromium 156.0.8078.79 and Python 3.12.14. The author fixtures passed. My Python program took only the five level definitions from JS. It constructs an axial-coordinate graph with a three-valued letter status, independently explores BFS frontiers, counts fresh states by depth, and replays both exported witnesses and its own. I compared all 70 pre-goal layer sizes with the exported evidence. The five shortest lengths were 7, 8, 15, 14, 26, exhausting respectively 81, 100, 525, 401, 3531 states below the goal depth. All five independently produced witnesses differed from the author's export, were accepted by the importer, and finished through ordinary keyboard actions. A slower 11-turn Saltmere completion retained the 7-turn best and correctly omitted the shortest-route claim.

I played through all charts with Space and Enter, opened the chart index, exported current routes, reopened partial and full routes, undid completion, restarted, and reloaded. Ten malformed / inconsistent file cases (including post-completion moves, wrong minimum, wrong layers and a legal-length nonwinning witness) were rejected. Tested rejected certificates kept the previous chart, turn, best and progress. Touch moves, help and reload worked on 320×844 and 390×844, without horizontal overflow or desktop script errors.

Open usability findings on this version:
- Moderate: at 390×844 the Hint button ends at y=488 and the feedback starts at y=955, over a full screen below the initial top. The hint appears to do nothing without scrolling. Same issue at 320×844 (y=471 and 958). Place action feedback beside the control or make it visible when activated.
- Minor: selecting a JSON file containing only null correctly rejects it but displays the JavaScript message “Cannot read properties of null (reading 'chart')”. Prefer an actionable invalid-file message. This did not damage the run.
- Minor: in the completed state the manifest still contains instructions to take the delivered letter to its flag. The completion log and score are accurate.

A second exhaustive comparison, `python /tmp/c714-courier-independent/all-transitions.py <frozen-project>`, checked each of seven actions in every reachable state, including terminal states. Independent expected next states or illegal-action results agreed with the JS engine for 1,120 / 1,260 / 6,650 / 6,538 / 31,710 transitions on the five charts. These cover phases and mail-order combinations beyond the shortest paths. No reachable non-goal state lacked all legal actions.

## Final independent retest of dc18af6fdaba062ec0ce28e42252c3b4bff23cfa

**Verdict: PASS for release.** Source was the exact P15 path in /workspace/c714-snapshots.json. I reviewed the new desktop, mobile, certified and replay screenshots, then retested the changed six-chart build independently in actual Chromium. I made no project changes. This retest supersedes the earlier open findings.

| Chart | Minimum turns | States at earlier depths | Reachable states | Legal and illegal transitions checked |
|---|---:|---:|---:|---:|
| Saltmere Sound | 7 | 81 | 160 | 1,120 |
| Sill Crossing | 8 | 100 | 180 | 1,260 |
| Turnstone Reach | 15 | 525 | 950 | 6,650 |
| Needle Passage | 14 | 401 | 934 | 6,538 |
| Tern Archipelago | 26 | 3,531 | 4,530 | 31,710 |
| Last Post Strait | 17 | 354 | 620 | 4,340 |

- **Independent proof check.** I reran both reviewer programs against the new frozen directory. All 51,618 rule transitions and all 87 pre-goal layer sizes agreed. My search found a different optimal witness for each chart and the browser accepted every one. Last Post's independent layer vector was [1, 3, 5, 10, 15, 19, 25, 25, 23, 18, 13, 13, 14, 24, 40, 50, 56]. I finished all six with keyboard actions and compared generated packets. Initial Tab navigation from the top of the document reached the legal destination on the third Tab. I also reran the shipped Node rules, checker comparison and Python CLI demo. They passed.
- **One-way route and recovery.** I computed reverse reachability from all delivered Last Post states in my independently generated directed graph. Of the 620 reachable states, 321 allow a win and 299 strand undelivered mail. I played a different six-turn safe prefix, WAIT, WAIT, SE, SW, E, E. The next E entered the no-return region. I continued E, E, E and waited six times for a total of 16 turns. Both a page reload and reimporting the stranded file offered recovery. Each rewind produced the original six actions, the latest solvable prefix. From this position I used my search to find a continuation and completed in 23 turns.
- **Route review and saves.** I checked every displayed frame of five replays: a two-turn partial route, slower player routes on Saltmere and Last Post, and their shortest witnesses. Position, phase and the separate parcel statuses matched my own replay. I tested slider endpoints, forward/back, disabled map actions, export during review, and Return to game. The route packet before, during and after inspection was identical. Reload, partial and full opens, undo and restart also passed.
- **Feedback and error handling.** At 320×844 Hint feedback occupied y=473–492 and at 390×844 it occupied y=471–491, above the button in both viewports. Touch travel worked with no horizontal overflow. Completed charts now say “Every dispatch is stamped.” JSON null shows “Expected a Hex Courier route object.” Truncated JSON, wrong witness, altered minimum/layers, illegal play, post-finish action, missing proof and oversized files were rejected. Previous run and best remained intact in the state-preservation checks.
- **Remaining observations.** Small map addresses on the phone remain visually subordinate, but tested touch targets measured 40–48 px wide for the first legal landing. I found no release-blocking issue in the tested Chromium desktop or emulated touch configurations. Native iOS Safari, screen-reader output and physical-device touch were outside this review.

Commands included `node tests/rules.js`, `python -B tests/checker.py`, `python -B verify.py demo/saltmere.json` and the reviewer-written `verify.py`, `all-transitions.py`, and `v3.py` in /tmp/c714-courier-independent, each passed the absolute frozen project path. I ran the browser workflows via a loopback server in network-enabled execution under Python 3.12.14 and Chromium 156.0.8078.79. The independent programs used only chart constants from the project for rules/search. The original author's separate Python implementation is additional evidence.

I additionally ran the shipped `tests/browser.py` on a private copy of the frozen tree under /tmp to preserve the submitted images and demo. It exited 0 after asserting “6 / 6 charts delivered · 6 shortest”, opening the final six-entry campaign index and exercising the shipped desktop and touch flows.
