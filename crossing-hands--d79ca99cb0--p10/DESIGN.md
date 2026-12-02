# Crossing Hands · design and acceptance

A short solo programming puzzle for players who enjoy deducing the consequences of an instruction before running it. On a twelve-stop postal dial, choose a limited sequence of paired moves. Two opposing couriers exchange what they carry whenever their angular positions coincide. The post accepts an item only at a card's endpoint. Some routes require an intermediate stamp. Replaying a plan should reveal why its particular order works.

## Scope agreed before implementation

* Minimum playable result: choose, undo, launch, inspect crossings and delivery, replay the identical program, continue with a harder route. Restore both a draft and a best solution after reopening. No server account or game runtime dependency.
* Highest risk: if only final angles matter, moves commute and all permutations tell the same story. Check every valid prefix of small decks; require at least one useful permutation and one failing permutation of the same cards. Keep hard routes only if the exhaustive minimum is at least five and shortcuts have been checked.
* V0 budget: one mathematical model and one level search over at most seven unique cards. Retain the model only if an independent fractional-step oracle agrees on endpoint/seam/double encounters, and the selected routes exhibit growing minimum solution length. V1 acceptance includes skipped marks, completion, exhaustion, replay, cancellation, malformed storage, native keyboard and phone touch.
* This is entertainment. The design judgement comes from the puzzle mechanics below. No player interviews or adoption data were collected.

## Three primary references actually consulted

* **Lightbot**. Its official curriculum explicitly teaches sequencing. Small readable commands inform the entry route. Our gap is tracking a load whose carrier can change during the instruction. [Lightbot](https://lightbot.com/)
* **7 Billion Humans**. Its official feature list explains simultaneous execution by multiple workers. One card here completely specifies both velocities. The hard part is anticipating a fractional-time intersection and the resulting ownership. [Tomorrow Corporation](https://tomorrowcorporation.com/7billionhumans)
* **Opus Magnum**. Its official list describes physical machinery, alternative solutions and optimization. A best-length dispatch and replay make a compact route comparable. The fixed dial, single-use cards and ordered postage stops provide a different search space. [Zachtronics](https://www.zachtronics.com/opus-magnum/)

## Four directions

| Direction | Composition, material and action | Decision |
|---|---|---|
| Postal drafting table | Warm uncoated stock, large slanted book title, dark blue and vermilion hands. Circular drafting figure beside a stack of narrow dispatch slips. | Selected. Personal cargo stays legible beside geometrically distinct hands. |
| Split-flap departures | Monospaced luminous destinations, black slats, horizontal timeline. | Flaps emphasize endpoints but obscure angular encounters. |
| Blue astronomical planisphere | Pale concentric stars on midnight; type around the rim, actions below. | Attractive angular scan, weaker distinction between decoration and postal marks. |
| Metro transfer strip | Bold geometric sans, lots of white, abstract interlaced strips with station dots. | Strong route ordering but unwrapping the seam hides the continuous dial. |

Use a large editorial title, practical high-contrast labels, paired colors plus named couriers, a physical tick ring, readable metered card values and touch-sized controls. Keep the first route brief. Motion should reveal exchange in time, and a card-by-card trace must also work with reduced motion. All dial graphics, geometry, text and level layouts are original.
