# P06 final independent review

**Decision. Accept frozen V3. Both V1 findings are resolved.**

Reviewer `/root/p08`. Reviewed `f7d872aa` in `/tmp/final-review/P06`. The SHA-256 of `mosaic.py` is `1f626f882e7b02a370bfc6121e5c1832c2c7e255e370d149b96be25d5d6ca16c`. Environment was Linux 6.18.64, CPython 3.12.14, GNU objcopy 2.44.

Commands ran from the frozen directory. In a new temporary directory `T=/tmp/p08/p06-final`, I created `report.json` containing `PRESERVE REPORT` and `image.s19` containing `PRESERVE IMAGE`. The child directory `missing` was absent.

```sh
python3 -B mosaic.py examples/loader.s19 -o "$T/missing/image" --report "$T/report.json"
python3 -B mosaic.py examples/loader.s19 -o "$T/image.s19" --report "$T/missing/report"
python3 -B mosaic.py examples/loader.s19 --record-bytes 0 --report "$T/report.json"
python3 -B mosaic.py examples/loader.s19 examples/app.s19 -o "$T/image.s19" --report "$T/report.json"
python3 -B mosaic.py examples/loader.s19 examples/app.s19 --compare "$T/image.s19" --report "$T/compare.json"
python3 -B mosaic.py examples/loader.s19 examples/app.s19 examples/patch-conflict.s19 -o "$T/image.s19" --report "$T/conflict.json"
python3 -B checks/test_mosaic.py
python3 -B checks/gnu_interop.py
```

The first two commands returned 2. Byte-for-byte sentinel checks passed after their respective missing-parent errors, and zero temporary .mosaic files remained. The third returned 2 with “--width and --record-bytes require an output file (-o)” and retained the previous report.

The successful join returned 0 with 16 bytes in two ranges, two agreeing bytes and execution entry 0x1000. Reopening the output and JSON confirmed the reported SHA-256 matched the actual image. The independent comparison returned 0 with zero differing bytes. The deliberately conflicting third fragment returned 1 and named both conflicting addresses. The image retained SHA-256 `5b8c7540ccd707733d4971f43931635c6eb572fc8c7bc2478e90945843b07b83`.

All ten regression groups passed. Five GNU bidirectional examples returned semantic_match true, including the S6 count rollover. The sixth, sparse repackaging reproduced both intervals, including the byte at 0xFFFFFFFF, and entry 0x1000 with zero differing bytes. Process interruption between the two final renames remains a documented cross-file recovery window. This review tested staging failures and regular publication rather than forced process termination.
