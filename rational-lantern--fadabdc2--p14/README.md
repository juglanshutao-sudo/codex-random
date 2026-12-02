# Rational Lantern · 有理数区间中最小分母

Given an exact interval, find the least denominator of any reduced fraction inside it. A saved certificate shows why no smaller denominator fits. The four bracket combinations work with positive, negative, or mixed-sign endpoints.

## Find and check a fraction

Run in this directory with Python 3.11 or later and its standard library. The recorded runs used CPython 3.12.14 on Linux.

```sh
python3 -B lantern.py solve '(1/3,1/2)'
```

```text
Interval (1/3,1/2)
Minimum denominator 5   Witness 2/5
Farey neighbors 1/3 and 1/2
Their denominators add to the minimum. Only their mediant attains it.
Runs: upper×1  lower×1
```

The endpoints 1/3 and 1/2 have determinant one. Any fraction strictly between them needs denominator at least 3+2. Including the right endpoint changes the answer to 1/2. The exact measurements 0.15 and 0.35 lead to 1/3 when both are included, reproducing the Racket Reference's tolerance example.

```sh
python3 -B lantern.py solve '[0.15,0.35]' --json > my-certificate.json
python3 -B lantern.py check '[0.15,0.35]' my-certificate.json
python3 -B lantern.py check '(1/3,1/2)' evidence/farey-open.json
python3 -B verify.py
```

Supply the original interval independently at checking time. A successful check prints the normalized interval and exits zero. A malformed interval, reversed bounds, unreadable file or invalid certificate exits 2. A genuine empty interval produces a valid empty certificate. Use `-` as the certificate path to read from standard input.

## How far away is the next denominator?

`next` returns every reduced fraction at the **second distinct denominator**. This tells you how high a denominator budget can grow before a competing explanation for the same measurement appears.

```sh
python3 -B lantern.py next '[3.1415925,3.1415935)'
python3 -B lantern.py next '(0,1)' --json > both-branches.json
python3 -B lantern.py check '(0,1)' both-branches.json
```

For the rounded π window the first fraction is 355/113. Below it, the earliest competing fraction is 66363/21124. Above it, 48302/15375 wins. Therefore every denominator budget from 113 through 15374 admits exactly one reduced fraction in the bin. The saved certificate contains the original proof and the proofs for both open branches. [Replay the π certificate](evidence/second-pi.json)

| Interval | First layer | Second layer |
| --- | --- | --- |
| (0,1) | 1/2 | 1/3 and 2/3 |
| [1/3,2/5) | 1/3 | 3/8, with an empty left branch |
| [−3,2.5) | Integers −3 through 2 | −5/2, −3/2, −1/2, 1/2 and 3/2 |
| [−3/7,−3/7] | −3/7 | No further fraction |

The `rational-lantern/next-1` result encodes all winners with a common denominator and an inclusive numerator progression (`first`, `last`, `step`). Even very wide intervals need only constant space for the answer range. A null second result covers both empty intervals and singletons. The `minimum` certificate distinguishes them. The checker reads both certificate formats. [Tied branch example](evidence/second-tied.json) · [Half-integer example](evidence/second-integers.json)

## What the minimum-denominator answer contains

* `result.witness` is a reduced fraction. An interval containing integers has denominator one, and the representative is the winning integer closest to zero.
* `result.numerators` gives the inclusive range of winning numerators at `result.denominator`. For example, `(-4.25,2]` gives every integer from −4 through 2. A nonintegral minimum is unique.
* `proof` supplies the two bounding Farey neighbors when the denominator exceeds one. A closed singleton uses the same construction. Empty intervals and integer minima have their own proofs.
* `runs` lists successive changes to the lower or upper search bracket and the number of single mediant steps replaced. Numbers travel in JSON as strings to preserve precision across consumers.

Quote the interval in the shell. Endpoints accept integers, ordinary decimals and fractions such as `-.125` and `-1/8`. Fraction denominators are positive integers. The exact finite syntax supports up to 1,000 digits per numerator or denominator, up to 1,000 total digits in a decimal, and reduced endpoint components up to 1,000 digits. Supply units, rounding assumptions and uncertainty as part of choosing the endpoints. Infinite bounds and scientific notation are outside this grammar.

## Reproduction and reading

The acceptance script checks small signed windows by enumeration, deep continued fractions, very long jumps, integer ties, altered proofs and saved CLI output. The case file includes each input's origin. The proof and source notes explain the denominator lower bound and the educational workflow.

* [Inputs and expected examples](evidence/cases.json) · [Replayable example certificate](evidence/farey-open.json) · [V1 checks](evidence/acceptance.txt) · [Current acceptance output](evidence/v3-acceptance.txt)
* [Proof and jump derivation](docs/proof.md) · [Source comparisons and terms](docs/sources.md)
* [Charter](docs/charter.md) · [Stage history](docs/stages.md)

The project used Python, exact integer arithmetic, the public reference pages and automated terminal checks. The verification-before-completion skill guided the recorded rerun. No runtime network or package installation is needed.

For a step-by-step teaching example, run `python3 -B lantern.py explain '[3.1415925,3.1415935)'`. The [complete trace](evidence/pi-trace.txt) shows how 21 individual bracket moves fit in two jumps and why the minimum denominator is 113.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
