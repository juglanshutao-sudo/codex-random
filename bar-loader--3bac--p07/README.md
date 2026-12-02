# Bar Loader

Plan a series of barbell totals from the rack actually available. Each attempt has two matching sleeve stacks, an ordered list of changes and a count of the spare pairs. A loader can start from the current bar and replan when an announced weight changes.

For a 20 kg bar, two 2.5 kg collars and requests of 30 → 35 → 45 kg, the free-choice plan uses **four plate-pair moves**. At 35 kg it takes off the 2.5 and adds a 5 to each side. It can then reach 45 by adding a second 5. Choosing the cheapest change at each request takes five moves on this rack. The default fewest-plates policy also costs five because the last request calls for a single 10 on each sleeve. [Worked comparison](evidence/comparisons.txt)

## Run a loading card

Requires Python 3.10 or later, standard library only. Run these commands in this directory.

```sh
python3 -B bar_loader.py examples/chart.json
python3 -B bar_loader.py examples/lookahead.json --json > plan.json
python3 -B bar_loader.py examples/short-rack.json
python3 -B -m unittest -v
python3 -B evidence/reproduce.py
```

The first command starts from a 55 kg loaded bar and prints five announced totals. Read each stack from the bar centre toward the sleeve tip. Perform each listed operation once on **each** side, in order. “Remove 2” means remove one 2-unit plate from each side. A repeated request keeps the same load. The final tally counts paired additions and removals. Handling one pair counts as two individual plate movements. [Loading card](evidence/chart-card.txt) · [JSON plan](evidence/lookahead-plan.json)

An attainable plan exits 0. An unattainable series exits 1 and lists every impossible attempt with exact reachable totals above and below, where available. It emits a diagnostic for the whole series. The operator chooses the replacement request. Malformed input or a rack beyond the search bounds writes a diagnostic to stderr and exits 2. In the pound example, 55 lb falls between 50 and 65, while 75 exceeds the 70 lb rack capacity. [Pound fixture](examples/short-rack.json)

## Enter a session

| Field | Meaning |
| --- | --- |
| `unit` | Use `kg` or `lb` for the entire file. |
| `bar`, `collar_each` | Bare bar mass and mass of **one** of the two collars. Enter zero for clips modeled as weightless. Two collars or clips are fitted in every completed state, including the start. |
| `inventory` | List of `{"plate": 5, "pairs": 2}` records. Here the rack contains four individual 5-unit plates, enough for two on each side. Counts include plates already on the bar. Each face value occurs once. |
| `targets` | Ordered list of complete barbell masses, including collars. Repeats and decreases are supported for session breaks or practice. |
| `start` | Optional list of plates on **one** sleeve, heaviest first, including any outside plates. Defaults to an empty sleeve with its collar fitted. |
| `outside_max` | Largest plate mass placed outside the collar. Zero, the default, puts all plates inside. Set this from the equipment and the local loading instruction. |
| `policy` | `fewest-plates` (default) admits only the minimum plate count per target. `heaviest-first` selects the heaviest exact combination lexicographically, comparing plate masses from the centre outward. `free-choice` admits every exact stack. All three order plates by descending weight. |

Numbers and quoted decimals support up to three fractional digits and seven whole digits. Fractions use a decimal point. All calculations use integer thousandths of the declared unit. Counts must be JSON integers. An explicit rack can contain zero stock and zero-count denominations. Limits are 100 attempts, 20 sizes, 64 pairs and 250,000 combinations of counts, computed as the product of one plus the stock of each size.

The solver minimizes plate-pair movements across the **whole** series, then collar-pair movements among ties. It includes the change from the entered start, ending at the last requested load. Time, effort per kilogram, disc thickness, sleeve clearance, equipment condition and official loading-chart exceptions require local judgment. If the event prescribes a specific stack, check the result against that chart. This is a preplanning and changed-request aid for one bar. It does not manage the lifting order or issue competition decisions.

## Mechanism and acceptance

One bounded count vector represents one physically symmetric plate combination. For each exact target, the planner retains only candidates allowed by its policy. Between consecutive stacks, their common inner prefix stays on the bar. The old suffix must come off from outside inward, and the new suffix goes on from inside outward. This is the shortest physical path between the two stacks. Treating the collar as a distinct item also handles changes that leave it secured.

The dynamic program chooses one stack per attempt. An index over shared prefixes finds the cheapest preceding state for each new stack. For any shared prefix, the two branch lengths give a valid route through that prefix. The longest shared prefix gives the exact transition cost. Minimizing over all shared prefixes and all candidate origins therefore computes the same result as checking every pair. Equal-cost paths use stable inventory/candidate order. Repeated requests retain their stack. [Measured comparison](evidence/comparisons.txt)

The tests compare 225 seeded sessions with an independent physical-state graph. That oracle enumerates subsets of the individual pair inventory, then runs Dijkstra over one physical add/remove operation or one accepted request at a time. Each feasible production plan is also replayed on two sleeves to check outermost removal, stock conservation, exact mass and emitted counts. Tests cover malformed input, zero stock, fractional pounds, a loaded start, repeated requests, a real chart excerpt, changed collar policy and JSON export reopened from disk. [Tests](test_bar_loader.py) · [Reproduction script](evidence/reproduce.py)

## Demand and reference work

Examined 2026-12-02. The authors' instructions and product descriptions below document the existing workflow. The potential reduction in volunteer errors or elapsed meet time is an inference. Measurements here concern modeled movements.

- **USA Weightlifting, Hosting a Sanctioned Event (2023).** The sections on procuring equipment and loading the bar describe clubs borrowing plates, providing first-time loaders with a chart and placing plates within clips or non-friction setups. These observations motivate finite rack counts, a readable card and an all-inside default. Its broader equipment and event-management guidance remains outside the planner. [Hosting guide, pp. 8–9](https://assets.contentstack.io/v3/assets/blteb7d012fc7ebef7f/bltd5de9851be8e33a4/6579dadd7cf4a94fa4f5dcba/updated_links_-_hosting_a_usa_weightlifting_sanctioned_event_2023.pdf#page=9)
- **IWF Technical and Competition Rules & Regulations, 1 June 2025 edition.** Inspected §§3.3.3.3–.11, the set composition, §7.5.16 and the men's loading chart in the regulation to §3.3.3.11. The chart fixture uses the ten specified denominations and a 20 kg bar with two 2.5 kg collars. Its 56, 57, 59 and 60 kg inside-collar layouts match those chart rows. The planner can model alternative racks and does not certify every official row or edition. [IWF rules and loading chart](https://iwf.sport/wp-content/uploads/downloads/2025/05/IWF-TCRR-2025-as-of-01-June-2025.pdf)
- **Saskatchewan Weightlifting Association, Bar Loading 101.** Read the written sections on competition flow, equipment and loading rules. Volunteers receive plate/collar guidance on screen, load heaviest first, use the fewest discs, and put change plates below 2.5 kg outside the collar in this workflow. This informed the fewest-plates policy and the comparison using an outside cutoff of 2 kg. Actual boards also receive live scoring information. [Volunteer guide](https://www.saskweightlifting.com/resources-database/bar-loading-101)
- **PlateShift, developer's App Store feature description.** Read the current-bar-to-next-bar solver, inventory customization, nearest-load and color-safe visualization descriptions. Those features informed the one-step baseline and above/below diagnostic. The measured baseline implements the stated local objective on our rack. The app itself was not executed or benchmarked. Its visual plate identification and on-device profiles remain product differences. [Developer description](https://apps.apple.com/la/app/plateshift-barbell-calculator/id6771825682)

## Iteration, tools and origin

| Stage | Goal and change | Check and remaining scope |
| --- | --- | --- |
| V0 | Test whether lookahead can outperform repeated one-target decisions using a finite count-vector prototype. | Enumerating six complete paths in the retained witness gives 4 moves versus 5. This covered only a small rack. |
| V1 | Turn the prototype into a complete CLI with exact units, stock, collar position, a sequence optimizer, change card, JSON export and unreachable neighbors. | The chart and lookahead examples ran end to end. The initial transition search compared all preceding/next stack pairs, leaving a cost on dense racks. |
| V3 | Replace pairwise transition search with a shared-prefix index and add a heaviest-first exact selection policy for chart-oriented sessions. | On the 9-denomination fixture the index agrees on every one of 542 destination costs. It uses 5,680 origin and 5,254 destination prefix visits against 292,138 full comparisons. These are operation counts, not measured timings. Reference-based collar and plate policies were compared on the chart and lookahead fixtures. Individual officially mandated stacks and physical fits still need local verification. |

Project owner P07. Original Python code, fixtures and reports, MIT license. Built using Python 3.12.14, the Python standard library, a shell and source lookup. No external code, copied charts or media are bundled. [License](LICENSE)
