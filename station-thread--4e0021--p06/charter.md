# Station Thread · P06 design and acceptance

Owner `/root/transit`, batch `20261201-heliograph-4e0021`, directory `station-thread--4e0021--p06`. Category C. Feed editors need to know which directed entrance ↔ platform pairs have an in-station route when a lift closes. The result must preserve the GTFS pathway identifiers that an editor can look up. The basic comparison will use a station graph, then repeat with a set of edges closed. Level and time information belong in the witness. A pair whose input lacks endpoint coverage must retain an unknown result.

## Observed workflow and related tools, inspected 2026-12-01

- In its 24 June 2025 account, the MBTA performance office says that it replaced manual platform-dependency tracking with GTFS pathways and alert messages. It documents a case where one lift serves several platforms and others where alternative lifts exist. This supports a repeatable dependency audit. Our static comparison will evaluate individual station pairs, without calculating calendar-weighted uptime. [OPMI methods](https://www.opmidatablog.com/latest-posts/measuring-access)
- The GTFS reference describes parallel directed pathways, graph completeness expectations, shared entrances, separate boarding areas and direct street access. Those rules define the input. A scenario matrix and closure-specific witnesses are separate outputs. [Schedule reference](https://gtfs.org/documentation/schedule/reference/#pathwaystxt)
- OpenTripPlanner's Berlin Südkreuz example documents the effect of incomplete station detail on directions. Its itinerary engine uses GTFS pathways when present. This audit will expose survey gaps, edge IDs and exact relation changes in one station. [OTP in-station navigation](https://docs.opentripplanner.org/en/latest/In-Station-Navigation/)
- MBTA publishes an experimental pathway-to-facility link. An equipment outage can span multiple directed records, so editors need both edge-level and facility-level scenarios. Standard GTFS does not require this extension. [MBTA implementation, pathways](https://github.com/mbta/gtfs-documentation/blob/master/reference/gtfs.md#pathwaystxt)

## Acceptance target

1. For a station with parallel lifts and a stair link, closing the first lift keeps an alternative route. Closing both removes only the expected step-free pairs. Prove access and egress separately, preserving one-way fare/exit gate semantics and source IDs.
2. Distinguish possible routes with insufficient width evidence from routes satisfying all declared constraints. Expose effective endpoint metadata, reported widths, slopes and elapsed seconds when known. Steps, unsuitable geometry and declared inaccessibility must generate concrete exclusion reasons.
3. Handle missing pathways, incident-free endpoints, boarding areas, direct street stops, unknown IDs and invalid graph records explicitly. Emit structured reports that can be opened and replayed offline.
4. Run the entire pipeline against a licensed, dated public station extract, publish the extraction recipe and compare a modeled outage with original inventory. Provide commands for a matrix and for inspecting a single pair.
