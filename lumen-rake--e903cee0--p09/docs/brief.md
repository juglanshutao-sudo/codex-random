# Design brief

Project 20261201-e903cee0-P09, Lumen Rake, for lighting designers comparing the fraction of fixture output in selectable bands from nadir to zenith. Feed the CLI a measured IES Type C angular table. Inspect a complete flux ledger with degrees, steradians, lumens and percent of luminaire flux. A deterministic JSON form carries the input hash, angle ranges, factors, conventions and warnings into the comparison record.

Historical light puzzles in this collection trace rays. Here the core work is reconstructing angular coverage from a measurement grid, then integrating intensity in solid angle. Real fixture files also have edition-dependent scaling fields, irregular angles and sometimes a single measured hemisphere.

## Acceptance

1. Recover the analytic total 4πI from a constant full-sphere source and the correct flux in a zone crossing a measurement node. Also test a source with directional intensity variation.
2. Recover the same angular integral from equivalent quadrant and full representations. Handle actual angular spacing, closed and legacy open-periodic full grids, and upper-only or lower-only emission.
3. Parse a measured fixture from the LBNL Radiance project and compare against an independent numerical integration of the same raw table. Save the checksum, commands, numerical differences and data provenance.
4. Provide a portable, dependency-free CLI, text and JSON output, input diagnostics, recovery example, standalone tests, source comparisons and explicit modeling limits.

## Workflow references consulted

- Lighting Analysts' Photometric Toolbox indoor zonal report uses ten-degree bands and reports percentages of both lamp and fixture output. A designer can inspect a distribution independently of rated lamp output. Our primary percentage follows their fixture denominator. Our cut points are configurable and our interpolation is explicit. Their published calculation uses center-zone intensity and its zonal constant, so bit-for-bit report equivalence would be an incorrect target. [Zonal lumens](https://docs.agi32.com/PhotometricToolbox/Content/Indoor_Report_Tool/ies_indoor_report_zonal_lumens.htm)
- Autodesk's AutoCAD photometric-file workflow documents nadir, plane-major data order, quadrant/half/full lateral coverage, lamp metadata, and the two hemisphere-only cases. We preserve these distinctions in the ledger. AutoCAD renders scenes, while a flux ledger answers a narrower fixture-comparison question directly at the terminal. [Photometric file format](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-Core/files/GUID-45CAAF1C-7C9D-49A7-B18D-00CA5E2ED380.htm)
- Radiance ies2rad converts measured IES data to a scene and intensity table and supports light-source shape, depreciation and tilt. Its converter source also identifies the older 90–270 mirror orientation and treats the legacy second ballast multiplier as active only through 1991. We adopt those scaling and symmetry conventions. Scene construction and tilt corrections are outside this CLI's scope. [Manual](https://radsite.lbl.gov/radiance/man_html/ies2rad.1.html) · [Converter source](https://github.com/NREL/Radiance/blob/2fcca99ace2f2435f32a09525ad31f2b3be3c1bc/src/cv/ies2rad.c#L1259-L1281)

The Illuminating Engineering Society describes comparing lighting alternatives before installation as a professional application of manufacturer IES files. A zonal report can answer how much fixture flux goes toward lower or upper angles before room geometry is available. [IES on selecting lighting](https://ies.org/education/learn-about-ies-files/)
