# Development record

Batch 20261201-993475da, P09, game. A solo player chooses a temporary loan and a position each month. The central difficulty is the interaction between a desirable neighbor and its remaining display time. Unlike the batch’s connected orchard, this wall continuously loses pieces at contract deadlines. The deliverable is a finite, seeded twelve-month game with a reproducible final register.

## References inspected

- Flatout Games describes the double spatial decision of drafting and fitting a piece in Cascadia. Here, every contract competes for one installation per month, with a visible function of the resulting board. The original’s varied species scoring gives it a greater diversity of spatial patterns. [Cascadia](https://www.flatout.games/cascadia)
- Dire Wolf’s Sagrada description pairs an individual die choice with placement restrictions and patron scoring. Museum of Loans uses a single work per position and quarterly briefs. Its score proof exposes each component before a choice is committed. [Sagrada](https://www.direwolfdigital.com/sagrada/)
- The Barnes describes wall ensembles that reveal formal relationships across items, including paintings and everyday objects. Here the physical wall, juxtaposed original prints and identifying labels make adjacency visible. A family match is a deliberately small playable rule for that richer curatorial practice. [Barnes Collection](https://www.barnesfoundation.org/whats-on/collection)

These comparisons used the linked primary-source pages. No claim of attending the physical exhibit or completing a reference game's campaign.

## Four visual structures considered

| Direction | Composition and materials | Consequence for play |
|---|---|---|
| Registrar’s daybook | Fine ruled rows on ivory paper, narrow monospaced dates, a single inset floor plan | Excellent date lookup, weak awareness of visual neighbors |
| Architectural section | A continuous axonometric building with clay-colored walls and exhibition bays | Strong sense of place, small screens obscure the distinction between orthogonal spaces |
| Circular season dial | Twelve concentric arcs of brass and charcoal, radial contract bands, selected work in the center | Good comparison of duration, crowded artwork and awkward placement |
| Gallery wall and loan desk | Front-facing plum gallery with framed original prints, adjacent paper loan slips, serif calendar heading | Board and market stay equally legible, works carry a face label and the decision proof is visible before committing |

Selected the last structure. Serif headings identify editorial elements, compact sans-serif labels carry rules and dates. The gallery uses horizontal and vertical edges only. On mobile the board and desk stack; all controls remain native buttons and no gesture or animation is required.

## V0 · substantive implementation

**Question.** Can a duration-sensitive choice improve on maximizing this month's score? Can paying for an early return ever change a reasonable strategy?

Implemented the deterministic market, immutable score preview, fixed first hang, automatic returns, then replayed two independent policies. The immediate policy maximizes current net prestige. The alternative discounts three future months of the candidate hang, ages contracts and advances the quarterly brief. Both enumerate the same pass and every legal replacement. Future offers are unknown to both. The first six sampled editions had no early returns with the first rules (four-point fee; maximum six months). Adjusted a longest loan to eight months and reduced the replacement fee to two before adding the edition-7 counterexample.

The final seven fixed editions contain higher lookahead scores in six cases and one tie. Edition 7 produced two early returns under lookahead. The sample includes an edition deliberately selected to exercise that branch. It cannot establish a population advantage. The finite seed list and complete action traces are in [strategies.json](../evidence/strategies.json).

## V1 · substantive implementation

Expanded the model into twelve illustrated works, three families, four quarterly briefs and twelve consecutive shows. Implemented click, keyboard and touch drafting, occupied-slot previews, a return forecast, explicit commit or pass, saved drafts and endings, a rewindable month register and seed replay. The engine checks legality during restoration. All comparison and browser data can be regenerated from the public test commands.

Author QA ran Node assertion checks, then Playwright Chromium at 1330×880 and 380×790. Captured the initial, proof and terminal states. The browser test replaced an occupied position using the keyboard, reloaded the draft, completed all twelve months including passes, reloaded the ending, opened the register, stepped back a month, restarted the edition, started edition 7, and placed a loan on a touch viewport. The initial visual inspection found the wall texture competing with small plaques and the desk uninformative about imminent returns. Reduced the grain, added short date rows and marked matching edges, then repeated the captures and tests. Browser evidence is [browser.json](../evidence/browser.json), rules output is [rules.txt](../evidence/rules.txt).

V1 is ready for independent visual and functional review. No player study or exhaustive optimal-play solver was run.

## V2 · phone placement and archive presentation

Independent visual and functional reviews of 611022b confirmed the complete season, with two observed usability issues. The phone plaques measured 9 px for titles and 8 px for their terms. Confirmation followed the loan desk, requiring the player to travel back down after placement. V2 increased the respective sizes to 12 and 11 px and reserved room for a second title line. On a phone the confirmation section now sits directly under the wall in document and tab order. Selecting an offer transfers focus to the first available position. Closing exhibition vacancies render as static outlined spaces marked Empty, without plus signs or controls.

A 380 × 790 touch run selected a loan and targeted a position, then verified the commit button was entirely on screen before tapping it. A 12-month desktop run verified the archived wall contained zero buttons and zero plus signs. See [phone proof](../evidence/v2/mobile-proof.png), [archived wall](../evidence/v2/ending.png) and [V2 browser output](../evidence/v2/browser.json). The original V1 captures and both independent review records are retained.

## V3 · the cost of changing a hang

The proof now gives the monthly keep score alongside the draft score. The comparison dialog advances two independent copies of the exhibition for up to three scoring months, following the selected draft or keeping the old hang. Both branches pass on all later offers. It prints monthly gains, differences, cumulative opportunity cost and each branch’s returns. The original draft and committed season remain intact. Future decisions can depart from either scenario.

A concrete tactical choice occurs after passing January in edition 0. Replacing Evening Estuary with Earthen Bowl at A1 costs two prestige in February compared with keeping it. After the March return and April brief, the new work produces four extra points that April. This changes a 2-point immediate loss into a 2-point cumulative gain. The browser independently verified the values on screen, restored the saved uncommitted decision after reload, and confirmed that February then added exactly 3. The comparison code also ran against 648 three-month or year-end-truncated branches, checked return labels, immutable state, and reproduction from an existing save. [Raw comparison](../evidence/v3/forecast.json) · [Browser checks](../evidence/v3/browser.json) · [Phone comparison](../evidence/v3/comparison.png)

Author inspected the real phone wall, proof, and comparison, plus the desktop midseason and archived hangs. V1–V3 validation uses emulated Chromium viewports. Final independent retest is handled by the batch owner.
