# Reading the Rook

The first policy ranked bids principally by their likelihood of being true from its own hand. An always-vouch player could exploit that selection bias. The second policy first samples a target for how likely the bid should be. It picks a plausible legal quantity and face near that target. Guildmaster reduces the target truth rate when the rival has repeatedly vouched, and increases it after challenges. Apprentice uses a fixed mix and noisier decisions. Guildmaster's response to a claim accounts for its own dice, inspected opposing dice, and prior public claims and settlements. Neither strategy receives unseen rival dice or the generator that deals them.

## Paired scripted comparison

Each cell is player match wins out of the same 1,000 seeds, `bench-0` through `bench-999`. Every player opens with two of the best-supported face in its own hand, breaking ties by lowest face. Players answer a rival claim immediately except when the inspection strategy spends a seal. The coin responder uses a separate deterministic stream. The hand responder vouches when the exact fair-dice baseline reaches one half. Its inspection variant spends a remaining seal when that baseline is between 20% and 80%, then reevaluates. The bot can raise, inspect or make either verdict throughout.

| Response strategy | V1 Apprentice | V2 Apprentice | V1 Guildmaster | V2 Guildmaster |
|---|---:|---:|---:|---:|
| Always vouch | 970 | 496 | 1,000 | 219 |
| Always challenge | 19 | 482 | 0 | 271 |
| Coin flip | 472 | 461 | 433 | 415 |
| Use own hand | 882 | 824 | 777 | 691 |
| Inspect and use own hand | 766 | 842 | 654 | 776 |

The inspection-aware player won 85 additional Guildmaster matches compared with the hand-only player under the revised policy. Both constant verdicts finished below 30% against Guildmaster. The fixed budget changes which claim receives that extra information. These deterministic fixtures compare these five players and their fixed opening convention. Other policies can exploit the opponent differently. Difficulty for human players has not been measured.

Reproduce all 20,000 matches with `node tests/balance.cjs`. [Machine-readable counts](evidence/strategy.csv) include every denominator, verdict count, correct verdict count and inspection total. The separate engine test plays 400 complete matches using the current game policy in both seats, regenerates them to exact equality, and substitutes unobserved dice to check the policy boundary.
