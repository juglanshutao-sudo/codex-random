# SeatForge study protocol

Registered locally on 2026-12-01 before running either matching algorithm. The unit of replication is a generated market. Paired comparisons reuse each seed, each student's list length, each student's random permutation, and each school's priority ordering.

## Question and primary decision

Does concentrating first choices on a popular school increase the fraction of students with a strictly profitable unilateral adjacent swap in the truthful Boston mechanism? Use the balanced-capacity condition for the primary test. For each seed, divide the number of students who can benefit by the number whose list has at least two entries. Subtract the diffuse fraction from the concentrated fraction. Hypothesis H1 passes on this finite panel if the arithmetic mean of the 30 differences is at least 0.10. Report the estimate, the sign counts across seeds and a paired percentile bootstrap 95% interval (10,000 resamples of the 30 differences, seed 811). The interval describes sampling over these simulated seeds. The decision uses the estimate alone.

## Markets, comparison and controls

- Python standard library PRNG, seeds 1 through 30. Each market has 24 applicants and six named schools. Each student draws a uniform list length from 1 to 6, a uniformly shuffled order of all schools, and an independent uniform deviate. Diffuse demand uses the original order. For concentrated demand, move school 0 to the front if the deviate is below 0.75, retaining the order of the others. Truncate both lists to the drawn length. School priorities are independent random permutations, fixed across all four conditions of a seed.
- Balanced capacity gives four seats per school, scarce capacity gives three. Fully responsive priorities apply to all students. The outside option follows all listed schools. Unlisted schools are unacceptable. No ties, priority bonuses, walk zones or reserve seats.
- Compare Boston immediate acceptance (IA) and student-proposing deferred acceptance (DA) under truthful reports. Then swap each adjacent pair on each student's list in turn, keep everyone else's truthful report fixed, run the same mechanism, and score only the deviator against their original true list. A student's success counts once regardless of how many swaps benefit them. Separately report all tested reports and the number of beneficial reports.
- Measure first choices and unmatched shares over all students. Report the full assigned-rank histogram, mean rank among matched students and mean outside-inclusive rank, with each student's unmatched outcome at their own list length plus one. These are ordinal summaries using an explicit scoring convention. Count all distinct blocking student-school pairs among listed edges, checking either a spare seat or a lower-priority incumbent. Report opportunities and instability separately.
- Finite sanity conditions H2: across all truthful markets DA has zero blocking pairs and no tested profitable adjacent report. IA assigns at least as many first choices as DA in every market. Any exception fails the applicable condition. The scarce panel is a prespecified sensitivity check. Do not select a seed or capacity regime after running the study.

## Exhaustive check

For three labelled students and two schools with one seat each, enumerate every strict partial student list, including the empty list, and every independent complete priority at each school. There are 5³ × 6² = 4,500 markets. Independently enumerate all feasible seatings, filter to the stable seatings, and verify for every student that DA is as good as every stable alternative. Record failures and exact counts of unstable outcomes and adjacent gains. These counts describe this finite combinatorial population only.

## Follow-up, declared separately

After independent review, compare the adjacent-report diagnostic with the true best Boston unilateral outcome. With other reports fixed, school j is attainable by an applicant exactly when fewer than its seat count of other first-choice applicants outrank them there. Validate against explicit enumeration of reports in small markets and quantify how many opportunities adjacent swaps miss. Report this as a separate study phase.
