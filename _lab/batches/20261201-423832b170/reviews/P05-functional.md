# Fork Map functional review

Independent reviewer `/root/p06`, no implementation role. Reviewed frozen V1 tree `adf2f85b5a9eda6e1a227419eceae0f87e89d329`. Ran the CLI and inspected descriptor bounds, overlap components, normalized companion-name matching, duplicate target counts, symlink handling, read errors and strict exit status.

- `python3 -B -m unittest discover -s tests -v` passed 9/9. The two libarchive fixtures exercised directory and file pairing, fork hashes, and __MACOSX sidecars.
- Built a temporary real directory with a four-byte resource fork, data bytes, one orphan malformed sidecar, and a symlink sidecar. The JSON inventory had 3 sidecars, 2 paired and 2 attention items, exit 1 under --strict. The known-good pair’s data and fork SHA-256 matched independent hashlib calls.
- ZIP entries a and ./a plus __MACOSX/._a yielded one ambiguous pairing. A plain text file supplied as ZIP exited 2 with a concise diagnostic.
- **V1 issue.** In a ZIP_DEFLATED archive with a regular a and its sidecar ._a, corruption of the compressed sidecar data caused uncaught zlib.error and no JSON. Reproduction: create the two entries with zipfile, overwrite the first compressed byte of ._a with 0xff (the local data start is header_offset + 30 + name length + extra length), run `python3 -B forkmap.py scan damaged.zip --json --strict`. V1 exited 1 with a traceback. Expected a sidecar-read-failed issue while preserving all independently readable rows. Sent to /root/p05.

**V3 closure.** Independently reran the directory, duplicate-name ZIP, invalid ZIP and corrupt-body CLI cases against forkmap.py SHA-256 `b428dc50fe931cb5fa6af5107c0a6f4e7daaa5200ee92bace985c198ef1013f2`. The damaged ZIP now returned parseable JSON with one attention item, exit 1 and no traceback. The full V3 suite passed 12/12, including both data and sidecar codec failure isolation, and cross-block hashing of the interior resource range. The V1 defect is closed in this scope.
