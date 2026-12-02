# The dispatch desk

The player tests whether a courier's claim about two sealed pouches can be true. Four private dice apiece, two inspection seals per match and three marks of standing per side keep the match short. Accepting a true claim earns the round just as challenging a false claim does. A raise transfers that decision to the other seat. A losing seat surrenders one mark.

The two hardest problems are hiding the unobserved hand from the policy and reproducing a complete match after a reload. Store seed, rules version, difficulty and human decisions. Regenerate all dice, actions and settlements. Pass only a redacted view and an independent policy random stream to the computer. An interchangeable human hand consistent with that view must yield the same decision.

The uncertain design assumption is whether scarce evidence can change a sensible answer. In the V0 fixture, a nonmatching inspection leaves 16/216 ways for three fives to exist. A matching inspection gives 91/216. Run `node tests/v0.cjs`. A distinct decision boundary, complete matches with bounded moves, legal bid upper limit and identical replays are the acceptance criteria. Browser checks cover one full match, inspection, seed entry, reload, record navigation and damaged data.

| Direction | Composition and material | Decision |
|---|---|---|
| Dispatch desk | Broad ivory engraved dispatch over oxblood desk, formal serif claim, plum bid controls, numbered seal register | Choose. Public statement, private hand and response stay separate at a glance. |
| Telegraph exchange | Graphite ticker columns, yellow narrow mono print and vertical chronological slots | Transcript would dominate the hand. |
| Tavern circle | Green felt, overhead radial seating, heavy tumbling dice, brass chips | Empty opposing seat would use half the screen. |
| Street semaphore | Blue sky, tall mast, colored flags, signal-in-place gesture controls | Each bid would require learning an additional notation. |

Oxblood frames the desk, cream highlights live game data, dark red marks the affirmative primary action. Dice use pips and accessible face labels. Native buttons and dialogs support keyboard and touch. Artwork is drawn specifically for this game. The main type pair is the local Georgia-style serif and system sans. Browser runtime is dependency-free. Technical dependencies for checks are Node, Python Playwright and Chromium.
