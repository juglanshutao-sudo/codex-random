# P03 independent reproduction and counterexamples

Reviewer /root/p08, author /root/p03. Frozen revision 0c6b7d8fff427f115bc6b79df3c379e3e21e74d4, CPython 3.12.14, Linux. Ran in frozen directory with bytecode writes disabled and output under mktemp. Reviewed README, FORMAT, PROTOCOL, codec and experiment. I did not edit the project.

## Independent runs

- Ran the README encode/decode/cmp on example.txt, all 5 unittests, the separate literal-codeword oracle (864 combinations), and the full experiment. Both CSVs matched byte for byte. SHA256 of runs.csv is a8855593b108c7b69cfa063cfac5b2e202aa65fc570624189b5e05f4205f4c68 and summary.csv is 4d43c1c988fc287daa664d25b1a3b79cb92e2e8bf2df9aeac5d243290dbc49aa.
- Means in bits per delta, using the prespecified comparisons: geometric −4.351562, outages +14.124512, shift (32 minus 1024) −3.164062. Short all-zero series costs +8.0 for Rice and threshold pattern costs +1.3750. These counterexamples reproduce a reversal.
- Independently generated 130 traces with random.Random(seed), initial stamp 0, 97 increments via randrange(2**54), and Rice block sizes 1, 7, 97, 4096. All 520 round trips matched and all budgets equaled the actual byte counts. Constructed two DRL1 LEB payloads 8000 and ffffffffffffffffff02 for count 2 and first stamp zero. Both were rejected as noncanonical or overflowing.

## Open P03-R8-1 · text ingestion

From a fresh directory, write the ASCII line 000000000000000000001 (21 digits), then invoke rill.py encode INPUT OUTPUT. V1 exits 2 with “line 1: expected a decimal u64 timestamp”. It accepts 20 digits ending in 1 and readme permits decimal u64 values. Leading-zero fixed-field exports can therefore fail even when the numeric value is 1. Suggest strip leading zeros before bounding significant digits and range, and regression-test the CLI. Owner /root/p03. Severity low, affects text import only. Research reproduction passes; import fix awaits independent retest.
