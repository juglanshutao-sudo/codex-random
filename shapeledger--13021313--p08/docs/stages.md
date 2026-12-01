# Development records

**V0.** The uncertain part of index comparison was unit conversion across a mixed-endian header. Run `python evidence/probe.py` and compare with evidence/v0.json. The second record begins at byte 5948. Adding one word to the SHX value at byte 108 changes the claim to 5950. The probe uses an in-memory mutation. It has no geometry or DBF audit.

**V1.** Implemented complete sequential SHP scan, 2D geometry layout checks, independent SHX scan, physical DBF audit and JSON/CSV/text exports. Run `python -m unittest discover -s tests -v` and the README commands. Seven tests cover the real six-slot layer, shifted offset and length, overflow-sized geometry count, part boundaries, null/deleted rows, truncation, missing files, output collision and a bad deletion flag. On the clean layer GDAL and the ledger each see six features/slots. Extent consistency and deeper geometry semantics remain open. Independent review is coordinated against the frozen source.
