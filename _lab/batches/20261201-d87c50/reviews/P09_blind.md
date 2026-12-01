# P09 · Latch Garden

## Blind visual read

I opened all three supplied PNGs at their native framing before reading the charter, source, or project documentation. The task supplied to the observer was to guide the keeper across a garden by flipping gates.

| View | What I could identify | Where reading slows |
| --- | --- | --- |
| Desktop, First Bloom | The hat and lantern locate the keeper near the lower center. A rose plate lies to the left, a hedge of red thorns blocks the right approach, and a luminous pale flower sits beyond it. The title and one-sentence goal lead directly to a three-picture key. The moon and mountain silhouette frame the garden without obscuring it. | The keyboard instructions sit below the dark steps bar in small, muted type. Having found the route visually, I had to look below the board to find out how to start. |
| Mobile, First Bloom | Title, goal, inline three-symbol key, board, step count and direction pad all fit the (390 × 844) portrait frame. The text “Rose gates flipped.” explains the four-step state. The blue-highlighted left control stands apart from the other arrows. | The keeper covers the plate and the open gate reads as two small red stakes. Using just the image, the status line is my strongest clue to what changed. |
| Desktop, Briar Knot | The keeper is on the right, the golden flower at lower left, and both red and violet thorn groups occur on the board. Open stakes and filled thorn barriers appear concurrently. The six-step counter and unlocked chamber path read as a replay. | The key labels Iris plate, Thorn gate and Moonflower. It depicts only the violet family. The red plate and the symbols for the open state must be matched by inference or by opening the guide. |

The most useful revision is to let the field key show each family present in this chamber and pair an open-stakes icon with a closed-thorns icon. On the first successful mobile flip, naming the new state alongside “flipped” would explain the change even while the keeper covers the switch.

## Independent play after reading the charter

I searched the supplied chamber layouts directly, using a breadth-first queue of (stone, three toggle bits). Search terminated on first reaching the flower. Move order was down, right, up, left. I then pressed the resulting arrows through the shipped page in Chromium 156.0.8078.79. All six routes reached a visible clear dialog at the independently calculated count. The first five displayed “In bloom.” and the sixth displayed “The garden blooms.” The fourth chamber's live field key contained exactly “Iris plate”, “Thorn gate”, “Moonflower”.

| Chamber | Steps | Replay, one arrow per letter |
| --- | ---: | --- |
| First Bloom | 14 | `LUULDRDRRRUURR` |
| Divided Bed | 26 | `LLDLLULLUURRUURRDDRRDDLLLU` |
| Iris Walk | 29 | `RRDDRDDLLRRUULUULLLLDDLDDRRRU` |
| Briar Knot | 29 | `RDDLRUULULLULLRRDRRDRDDLLLLLD` |
| Reed Hollow | 33 | `URLLLDURRDDRDRDDLRUULULUULLDLDDRD` |
| Night Orchard | 31 | `DRRUDLLLLRRRRUULULLULLRRDDLDDLD` |

To reproduce, start `python -m http.server 8080 --bind 127.0.0.1` in the project, open the root URL with a fresh browser profile and choose Next chamber after each clear. I also reran `python checks/browser.py --out /tmp/blind-review-garden`. At 390 × 844 the touchscreen test tapped an adjacent stone, flipped the rose group, reloaded, undid, replayed and cleared. It reported zero horizontal overflow and no runtime errors. The desktop run cleared all six and restored progress after reload. I used touch emulation on Chromium.
