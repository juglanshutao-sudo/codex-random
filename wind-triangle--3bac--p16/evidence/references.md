# References and real observations

Consulted 2026-12-02. Documentation and data were inspected directly. The comparison concerns individual capabilities.

| Reference examined | Observable workflow or result | Implemented capability and remaining difference |
| --- | --- | --- |
| [Smith, Bourassa & Sharp, *Establishing More Truth in True Winds*, 1999](https://www.coaps.fsu.edu/WOCE/truewind/paper/) | Read §§3–6 and Appendix A. Heading and course diverge, particularly at low speed. Table A2 supplies ten published numerical cases with the WMO north/calm conventions. | The ten cases are executable checks. Heading, COG and vane zero stay independent. This CLI does not compare collocated satellite winds or estimate an unobserved heading. |
| [See Sailing technical documentation](https://www.see-sailing.com/docs/technical.html) | Read log-channel, metadata and analysed-data sections. Logged COG is true, heading magnetic, vane angles starboard-positive. Logged ground and water wind and instrument source metadata support review of a leg. | A CSV trace records reference frame, signs, raw samples and provenance. Users supply true headings and align channels. See Sailing handles vendor-specific import, filtering and replay. |
| [Signal K 1.8.4 vessel reference](https://signalk.org/specification/1.8.4/doc/vesselsBranch.html) | Read the `environment.wind` group. It distinguishes ground and water angles, uses radians for angles and m/s for speed, and documents apparent angle as negative to port. | Frames are labelled on each output column and m/s is accepted. Input angles must be converted to degrees. This offline CLI has no live Signal K adapters. |
| [Craig Horsfield's Expedition log processor](https://github.com/craigsailing/expedition-sailing-log-processing) | Read the program's documented default daily logs, partial/corrupt-entry cleaning, selected-column export and optional zero-speed suppression. | Demonstrates a sailing crew's CSV extraction workflow. Wind Triangle works downstream of extraction, keeps valid stationary rows, and identifies a malformed record for repair. It does not decode Expedition logs. |

**Demand and inference.** The references document a sailor's daily-log processing problem, two different marine wind frames, and observed heading/course substitution errors. Our inference is that an offline per-sample reprocessing tool with an auditable result helps a crew investigate disagreement between a masthead log and an instrument export. No user interviews or adoption estimates were collected.

The SAMOS archive paper describes an operational QC check that recomputes ground wind and compares it with the reported channels. We inspected the description of the E flag in Table 3. This motivated a separate archived-wind vector error in addition to internal closure. Full SAMOS QC uses parameter flags and other checks outside this CLI. [Smith et al., SAMOS data archive](https://doi.org/10.1002/gdj3.59)

## Measured example

[FSU SAMOS, NOAA Ship Reuben Lasker, dataset fsuNoaaShipWTEG](https://coastwatch.pfeg.noaa.gov/erddap/tabledap/fsuNoaaShipWTEG.html) supplies a 10-minute interval beginning 2022-08-01 12:00 UTC. [Download the exact ERDDAP subset](https://coastwatch.pfeg.noaa.gov/erddap/tabledap/fsuNoaaShipWTEG.csv?time,platformHeading,platformCourse,platformSpeed,platformWindDirection,platformWindSpeed,windDirection,windSpeed,flag&time%3E=2022-08-01T12%3A00%3A00Z&time%3C=2022-08-01T12%3A09%3A00Z). Selected rows are consecutive. We changed headers and added the source label. The values and QC strings in the extract are as returned. The ship is a research vessel. This measured ground-frame example complements the synthetic sailboat cross-current and through-water cases.

| SAMOS field | Local field | Units/meaning |
| --- | --- | --- |
| time | sample | UTC timestamp |
| platformHeading / platformCourse | heading_deg / cog_deg | true compass degrees |
| platformSpeed | sog | m/s |
| platformWindDirection / platformWindSpeed | awa_deg / aws | clockwise degrees from bow / m/s |
| windDirection / windSpeed | reported_from_deg / reported_speed | archived ground wind, true degrees / m/s |
| flag | qc_flag | preserved provider flags |

The dataset metadata permits free use and redistribution, advises against legal use and disclaims warranties and liability. The SAMOS data retain their [provider terms](https://coastwatch.pfeg.noaa.gov/erddap/tabledap/fsuNoaaShipWTEG.html). The measured winds were reported on the ship and aggregated into minute records. Neither the archive's calculated true wind nor a successful vane replay constitutes independent calibration or a reference anemometer.
