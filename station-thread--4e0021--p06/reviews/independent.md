# Independent import and directed-outage review

**Reviewer** /root/research_systems. I did not implement Station Thread. I tested the V1 archive at revision `f5b707bfde7102abb68f4a4824c74476b3304040`, project `station-thread--4e0021--p06`, in `/tmp/steel-p06-f5b` under Linux, Python 3.12.14. Initial extraction and smoke testing took place on 2026-12-01 UTC. I completed the cross-checks on 2026-12-02 UTC. Scope includes archive provenance, ZIP/directory parity, directed outages, unknown facilities and accessibility evidence.

## Historical import

```sh
git -C /workspace/heliograph archive f5b707bfde7102abb68f4a4824c74476b3304040:station-thread--4e0021--p06 | tar -x -C /tmp/steel-p06-f5b
cd /tmp/steel-p06-f5b
sha256sum /tmp/transit-20250623.zip
python data/extract.py /tmp/transit-20250623.zip historical-copy
diff -rq data/aquarium historical-copy
python -B -m unittest -v
```

The original agency ZIP had SHA-256 `46b79f098eae9ae8ee3140a23ae85252a6ab8c3cb9263c1facb468db840da080`. Extraction yielded 48 stops, 138 pathways and four levels. All three files matched the supplied extract byte for byte. Eight bundled tests passed. I compared the field semantics with the GTFS reference covering stops, directed pathways and width, and inspected the project attribution and copied MassDOT license. [Agency archive](https://cdn.mbtace.com/archive/20250623.zip) · [GTFS reference](https://gtfs.org/documentation/schedule/reference/#pathwaystxt) · [MBTA GTFS reference](https://github.com/mbta/gtfs-documentation/blob/master/reference/gtfs.md)

## Independent route and unknown-data checks

I zipped the three re-extracted files at ZIP root. I ran the following variants, saved and reparsed their JSON, and compared the complete results against the corresponding directory import.

```sh
python station.py imported.zip place-aqucl --json
python station.py imported.zip place-aqucl --close-facility 925 --json
python station.py imported.zip place-aqucl --close aqucl-001 --json
python station.py imported.zip place-aqucl --close aqucl-000 --json
python station.py historical-copy place-aqucl --close-facility unknown-facility
python station.py historical-copy place-aqucl --close ''
```

A separate standard-library BFS in the review workspace read the original directed CSV edges, mode and accessibility fields. It compared reachability for 256 combinations across four scenarios, 16 entrance/platform directions, two profiles and before/after. Every result agreed. For each returned route I verified path continuity, orientation, exclusion of closed records and the final destination. ZIP and directory imports returned identical JSON. The original rows assign 925 to aqucl-001 from street to lobby and aqucl-000 in the opposite direction. Closing the facility removed four step-free directions, two between the waterfront elevator entrance and each platform. Closing only 001 removed the two routes *from* the entrance. Closing only 000 removed the two routes *to* it. Unknown facility and blank pathway ID both exited 2 with named diagnostics.

On the genuine waterfront-to-70043 witness, the 120 reported seconds cover two lift segments and four missing times leave the complete time unknown. Before closure, each of the six edges records `width_unreported`. I cleared the wheelchair flag for the station, target and entrance on a copied feed and reran `--pair door-aqucl-atlanticelev 70043 --json`. The route remained conditional and now included `stop_accessibility_unspecified`. As expected, closing both 925 records left only the entrance reachable; aqucl-001 was the blocked outgoing frontier and aqucl-000 was incoming.

## Reproduced importer defect

On a fresh copy of the historical feed, add the `stop_access` column to stops.txt if absent, preserve all remaining values and set `stop_access=9` only on platform 70043. Run `python station.py real-invalid-access place-aqucl --pair door-aqucl-atlanticelev 70043 --json`. Exit status was 0. The inventory emitted `street_access=false`, an unrestricted modeled route and the same conditional step-free route. The importer converts every value other than literal 1 to false, so a malformed value silently receives the interpretation used for an ordinary pathway-served platform. The allowed source values are blank, 0 and 1, and the field is forbidden on specified location types. Preserve a valid blank as undefined wherever its interpretation is exposed, reject illegal values and placements with stop ID and field, and retest explicit 0/1, blank and a real-feed mutation. This finding affects supplied-feed validation. It does not change the four correctly reproduced outage directions on the historical sample. [GTFS stop_access definition](https://gtfs.org/documentation/schedule/reference/#stopstxt)

**Disposition.** Historical import, directed reachability and missing-wheelchair tests reproduced on the immutable revision. The input-validation defect requires a targeted correction and independent retest. This review did not establish present-day route availability or independently verify physical accessibility at the station.
