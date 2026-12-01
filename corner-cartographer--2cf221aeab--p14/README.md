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

The extractor isolates each 4-connected foreground component, keeps its exposed directed unit edges, then walks with the material on the left. At a four-edge vertex it takes the leftmost available direction. A path that revisits a corner is split into simple rings. Every boundary edge belongs to one walk. A signed area check enforces agreement with the component tile count. Expected storage is proportional to occupied cells and output boundary. The implementation materializes the raster; it does not process a georeferenced mosaic out of core.

The [sample mask](examples/atoll.mask) includes an enclosed lake, island and pair of corner-touching patches. Compare [geometry](examples/atoll.geojson), [WKT](examples/atoll.wkt) and [measurements](examples/atoll.json). Tests rebuild oriented unit edges and evaluate ring containment at every grid-cell centre for all 512 three-by-three masks, seeded rectangles and named topology cases. [Run receipt](evidence/check.json).

## References

The design was informed by GDAL's diagonal-pixel example, Rasterio's shapes API, and GEOS's polygonizer graph contract. Source links, observations and capability differences are in [the design record](DESIGN.md). This implementation and the sample mask are original. A general-purpose linework polygonizer or a GIS raster reader requires different input and tolerance semantics.
