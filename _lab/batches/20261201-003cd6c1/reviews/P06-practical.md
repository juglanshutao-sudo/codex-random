# Specimen Radius · independent collection review

Reviewer `/root/review_practical`, 2026-12-02 UTC, V1. Read screening and spatial indexing implementations, tests, samples, worked outputs and the registered validation target. Used CPython 3.12.14 and the documented CLI.

```sh
t=$(mktemp -d)
python3 -B -m unittest discover -s tests -v
python3 -B screen.py examples/occurrence.txt examples/institutions.csv "$t/worked" --radius-m 100
diff -qr examples/worked "$t/worked"
sha256sum screen.py spatial.py "$t"/worked/*
```

Seven tests passed. Reopened summary and CSVs reproduce 10 records, 8 reviews and 5 matches. Reading S02's two evidence rows gives Q26318487 at 370.43 m and Q18748726 at 426.74 m. A local one-record source with a quoted internal CR in locality retained a single row on reopening. Radius nan produced exit 2 and no result directory.

```text
3746a877fb11d0ae96ef472c633ae1cd5f613abfaba222bc6460f62ea606e73c  screen.py
8b539bd3c2a332d78517516b50578262bf1a423adde3e66cb04d2f2e88580858  spatial.py
69ed7c15cff83e7522c885f393d0342a235853ceb972e87d2ed941cd7cae0a8a  matches.csv
36e1ca6a7b9a131b5e4c678055484bfcc2ab91a056a0311cd5b86127444d5280  records.csv
0839ef1dfd79a4923e296a3175a8320a415402d859d50f44d2cc4b58df52849d  review.csv
188243044d18bd1ab736351f8ba066a884a3815525e79b17054d2cb20fb27736  summary.json
```

## A malformed occurrence entered the spatial evidence table

```sh
cat > "$t/malformed.csv" <<'DATA'
occurrenceID,decimalLatitude,decimalLongitude,coordinateUncertaintyInMeters
occ1,5_1.496111111,-0.176111111,1_0
DATA
python3 -B screen.py "$t/malformed.csv" examples/institutions.csv "$t/check"
cat "$t/check/records.csv"
```

The CLI returned 0 and reported 1 institution match. records.csv echoed the malformed latitude and uncertainty, set uncertainty_state to known, status to flagged and nearest_id to Q309388. Python float accepts underscores in numeric strings, so an identifier-like or corrupted table value can silently become spatial evidence. Validate numeric text before conversion, retain standard signed/scientific decimals, route malformed occurrences to input_review and fail on malformed institution references. Test malformed uncertainty and latitude independently and require an empty match table.

## Missing registered field validation

The public-reference workflow exists in CoordinateCleaner, which specifically describes herbaria, zoos, museums and botanical gardens as possible captive/cultivated or miscoded locations. TDWG defines uncertainty as a radius in metres. Both sources support human review. The selection record specifically names public specimen data. V1 has three real reference sites and ten invented occurrence records. Add a small, attributed, openly licensed specimen extract with stable occurrence identifiers and extraction provenance. Run the actual importer, publish resulting statuses and retain the synthetic edge cases for controlled assertions. A real specimen near a site still requires label review. [CoordinateCleaner institution flag](https://docs.ropensci.org/CoordinateCleaner/reference/cc_inst.html) · [Darwin Core term](https://dwc.tdwg.org/terms/#dwc:coordinateUncertaintyInMeters)
