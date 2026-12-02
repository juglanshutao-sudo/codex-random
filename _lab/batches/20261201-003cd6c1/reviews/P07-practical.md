# Crate AIs · independent receiving-interface review

Reviewer `/root/review_practical`, 2026-12-02 UTC, V1. Read parser, demo, test cases and both sides of the receiving transcript. Used CPython 3.12.14.

```sh
t=$(mktemp -d)
python3 -B -m unittest -v
python3 -B demo.py | diff - examples/receipt.txt
python3 -B crate_ai.py inspect --require 02,37 '(02)06400001111196(37)36'
python3 -B crate_ai.py encode '(01)09520123456788(10)BCH4(21)07' > "$t/raw"
python3 -B crate_ai.py inspect --year 2026 --require 01,10,21 < "$t/raw" > "$t/result.json"
python3 -B crate_ai.py bracket < "$t/raw"
sha256sum crate_ai.py "$t/raw" "$t/result.json"
```

Seven tests passed. Transcript diff was empty. Reopening the saved 27-byte scan recognized the leading-zero GTIN, BCH4 and serial 07. The separator byte immediately after BCH4 was 0x1D. Bracket output recovered the original input exactly, plus its documented LF terminator. Input bytes 31 30 41 42 FF produced exit 2 with UTF-8 error byte span [4,5).

```text
12a2db8595549ec5ce27bf4f7c9e174e6c223fa84094d8aa507f826f01be17f7  crate_ai.py
8d7e33e04ba808fed6cad5c2798e8e68575bda161131aceef7a51aa9a734b6a8  raw
b5374b1d8d34dd377f691e6b51f51f051a1bfe64bf903e738a700102335dc02e  result.json
```

## Two incompatible lot numbers can pass the required-field check

```sh
python3 -B crate_ai.py inspect --year 2026 --require 01,10 '(01)09520123456788(10)LOT-A(10)LOT-B'
```

V1 returned 0 and warnings was empty. Fields contained LOT-A at [18,27) and LOT-B at [27,36). An adapter seeking one lot now has two contradictory instructions. The GS1 Syntax Engine documents that repeated AIs must have matching values. This check can use the current record alone. Add a source-located diagnostic for disagreement with a previous identical AI, retain access to both spans, test different and identical repetitions, and specify whether encode refuses an ambiguous receipt. Explicitly identify any permissive inspection mode that keeps contradictory field evidence. [GS1 Syntax Engine, RepeatedAIs validation](https://gs1.github.io/gs1-syntax-engine/java/org/gs1encoders/GS1Encoder.Validation.html)

The Dynamics 365 receiving documentation supports the chosen use case and shows that a device may deliver a printable replacement for ASCII GS. The command below exits 2 with a character error at [5,6). That limit matches V1 documentation. A field engineer with such captures needs the precise device mapping to convert them. An explicit configured separator or conversion recipe could cover the cited receiving path. The default should preserve legal literal batch characters. [Dynamics 365 scanner setup and separators](https://learn.microsoft.com/en-us/dynamics365/supply-chain/warehousing/gs1-barcodes)

```sh
python3 -B crate_ai.py inspect --require 21 '10ABC~2107'
```
