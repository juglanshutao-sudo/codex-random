# Independent offline packaging and relocation review

2026-12-01, `/root/transit`, independent of the author. Reviewed `symbol-shelf--4e0021--p05` at `0263ec1a382e73855c00d04cd15ab464d64acc3e` (tree `d70dac3b8be05db9810659e0a55980a851aa3325`). Used `git -C /workspace/heliograph archive '0263ec1a382e73855c00d04cd15ab464d64acc3e:symbol-shelf--4e0021--p05' | tar x -C /tmp/transit-p05-lrykW7`. Linux x86-64, Python 3.12.14, Debian GCC 14.2.0 and GNU Binutils 2.44. Inspected `shelf.py`, `elfinfo.py`, tests, dependencies and provenance. Only my own tiny C programs and locally installed programs were used as test inputs. Upstream GNU documents the full-file CRC and build-ID directory structure against which the chosen layout was checked. [GDB separate debug files](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Separate-Debug-Files.html)

## Independent corpus and normal workflow

`python -B run_review.py` in the fresh archive executed the commands below in a fresh `repro` subdirectory. The review driver was outside the product tree. `julian.c` defined `convert(int x)` on line 1, returned `x * 5 + 3` on line 2, and called `convert(4)` from `main` on line 4. The second program `distinct.c` used 6 in place of 5. Commands below use `name` for each source stem.

```sh
cc -O0 -g -no-pie -fdebug-prefix-map="$PWD"=/review "$name.c" -o "$name"
objcopy --only-keep-debug "$name" "$name.raw"
objcopy --compress-debug-sections=zlib-gnu "$name.raw" "$name.dbg"
strip --strip-all "$name"
objcopy --add-gnu-debuglink="$name.dbg" "$name"
nm -n julian.dbg
./julian
mv julian.dbg renamed
cp renamed alias
addr2line -fe julian 0000000000401106
python ../shelf.py pack --binary julian --candidate renamed alias changed distinct.dbg --out shelf
mv shelf moved
rm renamed alias julian.raw
python ../shelf.py resolve --shelf moved --binary julian 0000000000401106 0
```

`changed` was the exact `renamed` bytes followed by ASCII `altered`. `readelf -SW` confirmed `.zdebug_line` in the selected companion. Stripped-only lookup was `??` and `??:0`. The program returned 0. The manifest reported `match` for both byte-identical aliases, `debuglink CRC differs` for `changed`, and `build ID differs` for `distinct.dbg`. I compared stored bytes to the exact original before removing the original/aliases. The chosen member was `.build-id/4f/c47b9e16efc60e9c5eddd27bcbf638c0999ea0.debug`. After relocation the CLI returned `convert`, `/review/julian.c:1`, alongside unresolved `0x0`, and exited 1 as documented. `DEBUGINFOD_URLS` was empty for all runs. A multi-target pack with only `changed` and `distinct.dbg` left no destination; resolving `distinct` against the first shelf returned 2 `release fingerprint absent from shelf`. Appending a byte to the moved member yielded exit 2 `shelf member failed integrity check`. `python -B -m unittest -v test_shelf` independently ran all seven bundled tests successfully.

## Finding and disposition

**Repair requested for batch input diagnostics.** Give `pack --binary julian --candidate junk moved/.build-id/4f/c47b9e16efc60e9c5eddd27bcbf638c0999ea0.debug --out bad` a `junk` file containing eight ASCII bytes `bad file` and the still-valid member. It exits 2 with only `symbol-shelf: truncated ELF identification`, no file name, no candidate report and no destination. Declining the batch is a reasonable policy for an unreadable artifact, but the operator cannot identify which of many explicitly supplied inputs caused this error. Document the malformed-input policy and include the offending input path (ideally one diagnostic per failed candidate). Repeat this mixed valid/invalid run and check both CLI streams and exit status after the fix. Retain the successful relocation and integrity checks.

Pass on compiled line mapping, duplicate aliases, release identity, reported mismatches, post-copy verification and fail-closed all-or-nothing shelf behavior. I tested a real local x86-64 executable, not a cross-architecture linker or a running process's ASLR load map. The documentation limits the resolver to link-time virtual addresses and names the build prerequisites. The user-supplied C sample, generation recipe, and locally generated companion keep third-party binaries out of the repository.
