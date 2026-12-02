# Corner Cartographer

Convert a binary tilemap into canonical planar multipolygons. A level author can keep an editable grid, export its exact collision boundary, and review textual geometry diffs. Corner-only contact keeps two solid islands distinct. An island in a lake becomes its own polygon. No geometry libraries are needed.

## Run

Python 3.10 or newer with its standard library.

```sh
python3 corner.py examples/atoll.mask --format wkt
python3 corner.py examples/atoll.mask --format stats
python3 corner.py examples/atoll.mask > terrain.geojson
printf '.#\n#.\n' | python3 corner.py - --format stats
./verify.sh
```

Each row uses one `#` per occupied unit square or `.` per empty square. Rows must have equal width. The last row has bottom edge at y=0; columns run east from x=0. Blank space is significant and rejected. Dot-only masks export empty geometry. The API also accepts signed integer tile coordinates and treats repeated coordinates as one tile.

```python
from corner import polygonize, wkt
footprint = polygonize([(-1,0), (0,0), (0,1)])
print(wkt(footprint))
print(footprint.stats())
```

`--format geojson` uses the GeoJSON MultiPolygon structure with local planar coordinates. For geographic exchange, apply the required georeferencing in a GIS. The WKT has no assigned CRS. Every exterior ring runs counterclockwise, each hole clockwise. Collinear edge interiors are elided. Rings start at their smallest (x,y); holes and polygons sort lexicographically. Features carry unit area and perimeter only in the separate statistics export.

## How a pinch is resolved

The point-set API isolates each 4-connected component and keeps exposed directed unit edges. The file/stdin path reads north-to-south, joins overlapping runs in adjacent rows, and emits exposed horizontal spans plus vertical ends. Both paths walk the directed boundary with the material on the left. At a four-edge vertex it takes the leftmost available direction. A path that revisits a corner is split into simple rings. Every boundary edge belongs to one walk. A signed area check enforces agreement with the component tile count. The scanline path holds one input row, a component forest proportional to the number of runs, and boundary segments for final canonical sorting. Its memory use grows with fragmentation. The point-set API materializes occupied tiles. Neither path reads georeferenced mosaics.

The [sample mask](examples/atoll.mask) includes an enclosed lake, island and pair of corner-touching patches. Compare [geometry](examples/atoll.geojson), [WKT](examples/atoll.wkt) and [measurements](examples/atoll.json). Tests rebuild oriented unit edges and evaluate ring containment at every grid-cell centre for all 512 three-by-three masks, seeded rectangles and named topology cases. [Run receipt](evidence/check.json).

## References

The design was informed by GDAL's diagonal-pixel example, Rasterio's shapes API, and GEOS's polygonizer graph contract. Source links, observations and capability differences are in [the design record](DESIGN.md). This implementation and the sample mask are original. A general-purpose linework polygonizer or a GIS raster reader requires different input and tolerance semantics.

## Scalability and native geometry checks

`polygonize_rows(lines)` accepts a single-pass iterable of top-down text rows. A solid 640×640 raster contains 409,600 tiles but only 640 runs. In one fresh-process Linux comparison, the row compiler used 13,312 KiB peak RSS vs 152,168 KiB for the point-set path. On the 80×80 checkerboard it used 20,992 KiB vs 13,696 KiB. Both exported identical geometry hashes on each input. Times and process overhead depend on the host. [Measured outputs](evidence/scale.json)

```sh
python3 scale.py
python3 compare.py --geos --size 4
```

The second command requires the system GEOS C library. It compares both algorithms on all 65,536 four-by-four masks plus 120 seeded rectangles, imports every WKT with GEOS, checks polygon validity, and compares area with the occupied-cell count. The ordinary verification command runs the smaller differential suite without GEOS. [Native check receipt](evidence/geos.json)
