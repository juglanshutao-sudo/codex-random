# Independent media and recovery review

2026-12-02 UTC · /root/research_systems · Linux x86-64 · Python 3.12.14. I did not implement this project. I extracted `flash-ledger--4e0021--p13` at immutable V1 commit `2eda441216964cbe8121e7afbedf427fca15f8a0` to `/tmp/steel-p13-2eda`.

## Reproduction and implementation checks

```sh
python -B -m unittest -v
python -B ledger.py sweep examples/oven.json --output good.csv > good.json
python -B ledger.py sweep examples/oven.json --adapter publish-first --output bad.csv > bad.json
python -B ledger.py replay examples/oven.json --adapter publish-first --append 4 --cut 20 --image found.bin > failure.json
python -B ledger.py recover examples/oven.json found.bin > remount.json
```

All eight tests passed. The generated matrices matched the two frozen CSVs byte for byte. Their 748 rows each included 0 and 216 violations respectively. The saved earliest failure matched the checked-in 256-byte image with SHA-256 `89c8a1858f13e9edf80cecf9b9f4cc379450ab79fdfe9060e01ce4f946d7628b`. On a separate invocation the decoder selected sector 1, generation 2, zero records. Its JSON matched the archived remount. A publish marker precedes the copies in the negative control. The checked row can recover neither the previous two confirmed records nor the post-append two-record window. The correct adapter publishes after data and frame markers. Source inspection confirms that the application's prefix oracle uses the input events, while the mount parser depends only on bytes and geometry. Zephyr's ordering is a relevant analogy, and the littlefs emulator distinguishes erase/program calls; the project's sequential byte-prefix model is specified independently. [Zephyr NVS](https://docs.zephyrproject.org/latest/services/storage/nvs/nvs.html) · [littlefs emulated device](https://raw.githubusercontent.com/littlefs-project/littlefs/master/bd/lfs_emubd.h)

## Additional independent recovery challenge

I wrote `/tmp/steel-p13-2eda/independent.py`. It used the project's operation planner only. I independently applied writes as bitwise AND, partial erases as FF prefixes and parsed the little-endian, CRC-32-protected headers, commit markers and consecutive UTF-8 records directly. Geometry was 3 sectors × 2 slots, retain 2, program unit 8. I completed seven events `["é","é","","one","two","three","four"]`, then cut every call in the eighth append `five` at every byte, including call boundaries. For each of the resulting 151 distinct first-cut images I requested a different new payload on reboot and cut every call in that write again. All 33,417 second-cut checks matched one of the two allowed whole windows, and every completed second append matched its new window. This tests repeated power loss at one physical wrap, not all workloads or hardware faults.

## File-preservation defect

On disposable copies only I ran:

```sh
cp examples/oven.json alias-input.json
ln alias-input.json alias-output.bin
python ledger.py replay alias-input.json --append 1 --cut 0 --image alias-output.bin
```

Exit status was 0. Both names referenced the same inode, and the original trace became 256 bytes of FF and could no longer be decoded as JSON. V1 compares resolved paths, which handles symbolic links but not distinct hard links. For an existing image destination, check identity with `samefile` and reject aliases of the trace. Stage the complete image beside the destination and replace it atomically after successful validation. Add a test that both the trace and prior image survive rejected output. I sent the exact reproduction to the author and controller.

**Disposition.** The specified byte-prefix recovery property and negative control reproduced. Image export needs a preservation fix and independent retest before general workflow acceptance. The experiment does not cover physical flash, arbitrary torn bits, wear or controller reordering.
