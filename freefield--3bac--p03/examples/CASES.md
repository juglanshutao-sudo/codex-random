# Hand-derived mechanism cases

## Preserve a large early hole

Capacity 11. At t=0 install A(6, until 1), G(1, until 6), B(4, until 1), in that order. At t=1, holes [0,6) and [7,11) are visible. X(4, until 5) goes to address 0 under first fit and 7 under best fit. Y(6, until 4) arrives at t=2. With both layouts holding five cells, first fit's largest hole is 4 and Y fails through fragmentation, whereas best fit places Y at 0. At t=3 request 7 until 4; both lack total capacity. At t=4 first fit ignores Y's expiration; best fit releases [0,6). Both ignore the unsuccessful size-7 expiration. After t=6 both heaps are completely free.

## Preserve space next to a soon-to-expire neighbor

Capacity 14. At t=0 fill A(6, until 1), G(1, until 6), B(4, until 1), H(3, until 2) in that order. At t=1 request X(4, until 5) after A/B expire. At t=2 H expires and Y(7, until 4) arrives. First fit put X at 0, leaving free [7,14) after H expires. Best fit put X at 7, leaving two separated holes [0,6), [11,14). Consequently best fit rejects through fragmentation while first fit serves. This case disproves trace-by-trace dominance irrespective of the seeded study.
