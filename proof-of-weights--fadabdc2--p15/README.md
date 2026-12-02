# Proof of Weights

A single-player deduction game in three hearings. The harbour town of Mere sends three wards to council with sealed rankings. Ask two wards to compare two public works. You hear their combined vote, never who cast which ballot. File one binding allocation per hearing and see which wards sign it.

![The opening hearing on the desktop](evidence/desktop-hearing.png)

## Play

Serve this directory using any static HTTP server. Python provides one directly.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the council room](http://127.0.0.1:8000/). The opening folio is 3179. To play another reproducible deal, open a URL such as [folio 16073](http://127.0.0.1:8000/?folio=16073). Use a whole seed from 0 through 4294967295. The three hearings and their public works are scripted. A seed changes the hidden rankings. The final archive offers both a fresh deal and an exact replay.

1. Read the latest division, or open **Evidence book** for the opening minutes and remaining profiles. The first hearing provides two free public comparisons.
2. On **Hearing floor**, select two wards and two works, then call the vote. For example, a 0–2 Ferry / Crane vote by Quay and Rise proves they both prefer Crane to Ferry. A 1–1 split leaves both assignments of those votes possible.
3. In **Draft charter**, assign one different work to each ward. A change swaps the two affected allocations. Review the filing, then file it. A ward signs for its first or second choice. Three signatures and at least two first choices make a strong charter. Each hearing has one filing.
4. Before filing, **Challenge this draft** opens a comparison against the record. Inspect a specific profile that would defeat your allocation and check its predicted votes against the minutes. When both outcomes remain possible, try a comparison on this counterexample and one supporting profile. **Prepare this comparison** selects it on the floor. **Call the vote** spends the motion.
5. Read the unsealed ballots. A strong filing that would hold under *every* remaining profile earns a proof. After the final assembly, save the minutes as JSON or replay.

The browser saves one current folio in local storage. Opening a different explicit seed starts that folio. Reopening the original origin without a seed resumes the current one. A browser that blocks storage can still play in memory. Progress is local to that browser and origin.

## What can be proved

Each of three wards can hold any of six strict rankings, giving 216 potential council profiles. The public feasibility rule admits 156 of them. Each admits at least one strong charter. Each pair of wards can be asked about each pair of works, yielding nine legal observations. The evidence book enumerates the complete joint profiles that match the record. Its per-ward counts are counts across profiles, not independent choices or estimated voting probabilities.

In the third hearing seven paid questions suffice even with no opening minutes. The exhaustive check establishes existence of a public strategy for every admissible profile. A player can spend motions on less informative comparisons and face a genuine risk on filing. The game models a fictional unanimous allocation rule with honest fixed rankings. It has no hidden diplomacy rolls, multiplayer seats or real election data.

## Run the checks

```sh
python3 -B spike.py
python3 -B verify.py
python3 -B verify_challenges.py
```

The first command computes a worst-case decision tree. The second compares all 1,404 browser tallies and 936 allocation outcomes with independent Python enumeration, checks campaign state transitions, and plays the guaranteed strategy against every possible council at each hearing. The third command compares the identities of all supporting and defeating profiles for 8,874 draft/record combinations. [Council enumeration](evidence/exhaustive.json) · [Draft challenge enumeration](evidence/revisions/counterexample-enumeration.json)

| Hearing | Opening counts | Motion limit | Worst case for a proven strong filing |
| --- | ---: | ---: | ---: |
| Ferry | 2 | 6 | 5 |
| High water | 1 | 6 | 6 |
| Assembly | 0 | 7 | 7 |

For a fresh pair of real Chromium journeys, use the optional Python Playwright package and system Chromium. The test starts an ephemeral loopback server, interacts with native controls, exports the browser's minutes and writes screenshots to the chosen directory. No remote service is contacted.

```sh
mkdir -p /tmp/proof-weights-replay
python3 -B browser_journey.py --output /tmp/proof-weights-replay > /tmp/proof-weights-replay/journeys.json
python3 -B revision_checks.py --output /tmp/proof-weights-replay
```

The game itself uses plain JavaScript, Canvas, CSS and system fonts. Validation used Python 3.12.14, Node 24.22.3, Playwright 1.62.0 and Chromium 156.0.8078.79. The browser check covers desktop and touch-sized Chromium. Safari, Firefox and physical touch hardware have not been tested.

## Evidence and credit

- The [opening spike](evidence/v0.json), [browser journeys](evidence/journeys.json), [desktop minutes](evidence/desktop-minutes.json) and [phone minutes](evidence/mobile-minutes.json) record the model and the actual playthroughs. The default desktop folio and alternate mobile folio use different hidden deals.
- The [project charter](docs/charter.md), [four interface directions](docs/design.md), [reference observations](docs/references.md) and [stage record](docs/stages.md) document the work.
- Original scenes, code and canvas plates are provided under [the MIT License](LICENSE). All externally referenced works retain their authors’ rights. No third-party art, fonts or code are bundled.
- The production workflow used the local Codex Designer guidance, including its methodology and wish toolkit, for the four-way design comparison and the screenshot inspection. Superpowers brainstorming and verification guidance informed the uncertainty spike and acceptance checks. Playwright drove actual Chromium; the Python and Node scripts verified the model separately.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
