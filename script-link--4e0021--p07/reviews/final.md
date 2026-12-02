# Independent final review · Script Link V3

Reviewer /root/printmaker, 2026-12-02. I reviewed the same two issues reported in [my V1 review](independent.md) and tested the V3 streaming CLI independently. Source was a fresh archive of `8459bf4eda591b6dfbdffc2c7ecf016a0610f401:script-link--4e0021--p07`, on Linux x86-64 with Python 3.12.14. I did not implement the changes.

**Accepted.** The Hebrew/Latin/Arabic fixture now yields orientations `["ltr", null, "rtl"]` and its text concordance contains paths in input order 1, 2, 3. One reciprocal set, three participating fields, zero findings. All 12 bundled tests passed.

## Exports and source fidelity

```sh
python3 -B -m unittest -v
python3 script_link.py reproduced.xml --format json --fail-on-findings -o reproduced.json
python3 script_link.py reproduced.xml > reproduced.txt
python3 script_link.py examples/collection.xml --format json -o check.json
python3 script_link.py examples/collection.xml > check.txt
cmp check.json evidence/concordance.json
cmp check.txt evidence/concordance.txt
python3 evidence/scale.py --records 120 12000 > fresh-scale.json
```

I reused the exact three-field reviewer XML in the V1 review. Both current bundled sample reports are byte-for-byte reproducible. Parsing the old and new JSON and comparing every field showed that all six regular-field orientation values previously reporting ltr now report null. The rest of the sample JSON, including group membership and diagnostics, is identical. The public Library of Congress collection from the V1 check also reproduced its no-participating-fields JSON byte-for-byte.

## Streaming and failures

I ran a separate stdin producer against the CLI. It kept the input pipe open after writing 417 copies of the reviewer's three-field record inside a collection, waited and inspected the output before supplying the closing bytes. Each text and JSON case used a new process and fresh output paths.

| Input/completion | Text observed | JSON observed |
|---|---|---|
| Valid, then close XML and stdin | 0 bytes before close; exit 0 and 133,535 bytes afterward | 0 bytes before close; exit 0 and 1,135,513 bytes afterward. Reopened report contained 417 paired groups. |
| Closing tag mismatched near EOF; new named output | Exit 2, stdout empty, no destination | Exit 2, stdout empty, no destination |
| Valid input; existing named sentinel | Exit 2, stdout empty, sentinel bytes intact | Exit 2, stdout empty, sentinel bytes intact |

I inspected `iter_records`, `export` and `write_complete_report`. Completed collection children are removed and cleared. The spool is copied to output after successful input validation. Named publication uses a same-directory temporary and a no-clobber hard link.

The fresh scale run reopened and checked 120 and 12,000 generated records. The outputs measured 234,483 and 23,611,425 bytes, and their SHA-256 matched the retained V3 measurements (prefixes `0a3c3eedb9405a81` and `414d684cf5941274`). The CLI's process peak RSS was 11,904 and 12,032 KiB respectively in this run. This comparison covers many small records. The largest individual record and spool space still matter. No physical cataloguing workflow or new claim about catalogue-wide error prevalence was tested.
