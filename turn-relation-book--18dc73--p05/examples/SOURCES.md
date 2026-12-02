# Sample provenance

York Road and Stoke Road, Guildford, UK. Downloaded 2026-12-01 from the public OSM API. Node 270186 at 51.2397636, −0.5714503. Relation 113421 links York Road to Stoke Road and relation 417986 links Stoke Road to York Road. Both carry no_right_turn. The saved map retains all ways in the API response incident on that node, every referenced node and the two via-node relations. Object IDs and versions are original. The projection removes usernames, numeric contributor IDs and changeset IDs.

Raw map response SHA-256: `ba2ecdf129f65d0516f2de6bf03c0a31a1f5cd29390b1b4d906eb488cab3ffe7`. Projected snapshot SHA-256: `98b3b9d8eec20487b3b7b5f392a40a76f42faf591ca7e0da3c302d5df9d327e9`. The live endpoint may change. Offline verification uses the committed projection.

```sh
curl -fLsS 'https://api.openstreetmap.org/api/0.6/map?bbox=-0.57148,51.23973,-0.57142,51.23979' -o /tmp/turn-book-map.osm
python evidence/project_sample.py /tmp/turn-book-map.osm /tmp/turn-book-projection.osm
```

© OpenStreetMap contributors. Data are distributed under the Open Database License 1.0. [Attribution and terms](https://www.openstreetmap.org/copyright) · [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) · [View the junction](https://www.openstreetmap.org/node/270186)

The second sample captures West Pender Street and Granville Street in Vancouver, Canada. A mapper referenced the intersection in the public September 2026 discussion on multiple turn restrictions. The supplied response contains four incident ways and eleven restriction relations, nine carrying `except=psv`. The two Granville St approaches carry `motor_vehicle=private`. These are informative cases for separating physical way incidence, public motorcar access, and conditional or excepted restriction coverage. Collection date and license are as above. [Mapper's discussion](https://community.openstreetmap.org/t/is-it-ok-to-have-multiple-only-turn-restrictions-from-the-same-way/147356) · [Node 278079897](https://www.openstreetmap.org/node/278079897)

```sh
curl -fLsS 'https://api.openstreetmap.org/api/0.6/map?bbox=-123.11489,49.28464,-123.11483,49.28469' -o /tmp/pender-granville-map.osm
python evidence/project_sample.py /tmp/pender-granville-map.osm /tmp/pender-granville-projection.osm 278079897
```

Raw Vancouver response SHA-256: `9f949121f21cecac5774bce46917a743af28c1f6e74a018627e3f65875f239d6`.

Projected Vancouver snapshot SHA-256: `b4101b6ed73e74f776d5408a1fee9135324021ec8d9449b3f424cd5191ddea24`.
