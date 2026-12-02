# 电台文字校样 · RDS Typesetter

An offline copy desk for editors auditing RadioText from decoded FM RDS groups. Find a programme by PI, replay a capture up to a suspect line, trace each printed character to a block byte, and publish selected messages with their evidence.

Run in this directory with Python 3.10+ and its standard library. The example commands use Python 3.12.

```sh
python -B desk.py list examples/shift.hex
python -B desk.py replay examples/shift.hex --pi A501
python -B desk.py show examples/shift.hex A501.1 --at 3
python -B desk.py show examples/shift.hex A501.2
python -B desk.py export examples/shift.hex A501.1 B702.1 -o shift-edition.json
python -B desk.py verify examples/shift.hex shift-edition.json
```

At line 3 the suffix ` PM` and its carriage return have arrived. At line 6 the first segment fills the gap and the copy reads `NEWS PM`. On lines 9 and 10 the same station sends `OPEN` and `OVEN` for the same address and flag. Inspect offset 1 to see `50 @ 9 / 56 @ 10`. PI B702 stays independently readable as `HI`. [Recorded inventory](evidence/shift-list.txt) · [Per-byte proof](evidence/conflict.txt) · [Example edition](examples/edition.json)

## Capture and replay

The input is UTF-8, one complete group per line, with A/B/C/D in transmission order. Write four four-digit hex words or sixteen contiguous digits. Whitespace, blank lines, and `#` comments are accepted. Line numbers include comments. Malformed entries report their physical line; correct the input and rerun. The parser accepts plain group lines, including Redsea-style hex words. Container headers, timestamped records, erasures, raw RF, MPX, block CRC and correction data require upstream conversion. Other group types are logged and ignored by assembly.

`list` inventories epochs. `replay` shows every group with address and raw payload. Both accept `--pi HEX` and a physical-line cursor `--at LINE`. `show CAPTURE ID --json` includes cell offsets, segment numbers, block lanes, competing raw bytes, and all witness lines. Text evidence ends at the first unambiguous CR; the ledger retains later padding and all raw words. A 2B C′/PI mismatch appears in the ledger and leaves the two D data bytes usable.

Each PI has its own active epoch. An A/B flag change or 2A/2B width change closes it. A repeated address never discards earlier evidence. A missing address shows `·`, competing bytes show `×`, and unsupported controls show `�`. An unambiguous CR plus a fully covered prefix, or all 16 addresses at full width, permits export. Capacity-complete copy trims trailing space padding; the proof retains its exact bytes. Short messages without CR remain partial. A group stream with a lost flag transition and disjoint segment addresses can look coherent: compare observations with the transmitter log before editorial selection.

## When the station leaves its flag unchanged

A conflicting address alone cannot tell you which spelling the station intended. When your editorial evidence places a new message at a particular group, supply its PI, the physical line, and your reason. In the constructed shift exercise, model a fresh start at line 10:

```sh
python -B desk.py list examples/shift.hex --split 'A501@10=Exercise: begin the second spelling at its first observation'
python -B desk.py replay examples/shift.hex --pi A501 --split 'A501@10=Exercise: begin the second spelling at its first observation'
python -B desk.py export examples/shift.hex A501.3 -o revised-edition.json --split 'A501@10=Exercise: begin the second spelling at its first observation'
python -B desk.py verify examples/shift.hex revised-edition.json
```

With this interpretation the earlier `OPEN` loses its claim to the following CR and remains partial. `OVEN` has its own bytes on line 10 and CR on line 11. The capture stays byte-for-byte identical. A split restarts just the specified PI, so later epoch IDs for that PI change. Use the same split options when inspecting and exporting. The verifier reads these decisions from the edition itself. Anchors must be existing 2A/2B groups of the specified PI strictly inside an epoch. Multiple anchors are allowed; two decisions at the same line are rejected. A replay cursor only considers anchors through its current line.

[Revised example edition](examples/revised-edition.json) · [Before and after, with source ledger](evidence/v3.txt)

## Editions

`export` requires explicit message IDs in publication order. Every selected epoch must be ready at the end of the capture. The new JSON file contains the UTF-8 copy, every character witness including CR or padding, and SHA-256 of the exact capture bytes. Existing files are preserved. `verify` reopens the edition and reconstructs its selected IDs against the original input. It checks consistency against the recorded editorial interpretation. The format has no author signature, and an editorial reason remains a human assertion. Keep both files. Editions without a manual boundary retain the original edition-1 format.

## Reproduce

```sh
python -B tests/spike.py
python -B -m unittest discover -s tests -v
python -B desk.py list examples/jack.hex
python -B desk.py list examples/krka.hex
python -B desk.py list examples/vega.hex
python -B desk.py verify examples/shift.hex examples/edition.json
```

The suite includes real station excerpts, every permutation of a three-group capture, conflicting terminators, interleaved PIs, repeated observations, toggling back to a previously used flag, cursor-based truncation and failed export. [Iteration record](docs/iterations.md) · [Sources, comparisons and rights](docs/references.md)

[独立审查、反例与复验记录](docs/independent-review/README.md)
