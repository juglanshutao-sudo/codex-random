# When do transpositions change a correction ranking?

## Question

A transcription search ranks candidate labels by unit-cost string edits. When does unrestricted Damerau–Levenshtein (DL) admit a shorter correction than optimal string alignment (OSA), and can its choice between two candidates strictly reverse? OSA permits an adjacent transposition in its local alignment recurrence. DL permits subsequent edits between the symbols that were swapped.

## Inputs, outputs and falsification

Input comprises a query, a finite set of distinct candidate labels, and optional parameters for generating reproducible toy labels. Report both edit scores per candidate and score differences. For each unordered candidate pair, classify its two rankings into unchanged strict preference, unchanged tie, tie created, tie broken, or strict reversal. Compare signs directly. Include every pair in the denominator. Report examples with their original strings and scores.

* H1. Each nonidentity, single-edit transcription has DL = OSA = 1. Enumerate all strings over abc of lengths zero through three and require unrestricted DL to match a literal-edit breadth-first oracle. A single disagreement fails validation.
* H2. For each choice of three distinct symbols, changing xy to yzx yields DL = 2 and OSA = 3. The oracle should return a swap followed by an insertion, or another minimum script. Single substitution, insertion, deletion, and adjacent swap controls should agree.
* H3. Two independent swap-plus-insertion motifs on opposite sides of a preserved separator are predicted to produce a strict rank reversal against a five-substitution distractor. Use query ca####fe, target abc####edf, and distractor xxxxx#fe. The latter has five newly introduced x symbols and therefore exactly five required edits. Predict OSA 6 and DL 4 for the motif target. H3 fails if the reported signs agree or either distance ties.
* Exploratory endpoint. Count ranking outcomes on fixed-seed candidate panels of short synthetic transcription labels, including repeated letters and coincident outcomes. Report zero observed reversals when appropriate. Engineered witnesses establish possibility, and a synthetic sampling fraction describes only its declared sampling scheme.

Difficulty one is the prior-occurrence lookup in unrestricted DL, particularly for repeated symbols, prefixes and the empty string. Independent verification constructs distinct literal neighbors by substitution, insertion, deletion, or transposition and compares its ordering of depths. Difficulty two is distinguishing a true reversal from a tie broken by list ordering. Record both raw scores and all five sign-based categories.

For exhaustive checks use abc as alphabet. A direct edit script gives upper bound max(m,n) using substitutions plus length adjustment. BFS to that depth covers every potentially shorter path. For larger targeted witnesses, an admissible pruning bound is max(total symbol deficit,total symbol surplus), as a single edit can fix at most one unit of either. Restricting inserted/substituted symbols to the endpoint alphabet suffices by mapping outside symbols to one endpoint symbol in a putative optimum, which can only remove edits. Report resource limits explicitly if applied.

## Related work

* F. J. Damerau (1964) used single edit patterns for spelling correction. This provides the one-error controls. [A technique for computer detection and correction of spelling errors](https://doi.org/10.1145/363958.363994)
* R. Lowrance and R. A. Wagner (1975) extend string correction to include transpositions with a dynamic program. Their approach motivates the unrestricted recurrence. [An Extension of the String-to-String Correction Problem](https://doi.org/10.1145/321879.321880)
* C. Zhao and S. Sahni (2019) describe the unrestricted recurrence and give CA to ABC as an explicit two-edit example. We test whether the distance discrepancy changes rankings for multiple candidates. [String correction using the Damerau-Levenshtein distance](https://doi.org/10.1186/s12859-019-2819-0)
