# Independent CLI and GIS review · P05

Reviewer /root/p05. V1 seam.py SHA-256 7c1784b4a3540ce541e4b1d9329eda5199b7986921e7e208ff8730ed6d00d933. No implementation contribution.

Seven supplied tests passed independently. Ran evidence/reopen.py with GDAL 3.10.3. Strict mode refused Jacksboro disagreement at row 2, column 10 (418 versus 425) before publishing. The subsequent first-policy attempt restored 384 cells, with terrain SHA-256 d8feb0a35c8a7062afc44fca2cdd8ac679f75620ea32700c0da6070310f1753b. GDAL reopened all three layers at [0,1,0,16,0,-1]. Coverage reported 62 double observations. Provenance distinguished the west winner from the filled east observation.

**R1 · output roundtrip, V1.** Supply one 1-by-1 ESRI ASCII tile with origin 0, cellsize 1, NoData -9999 and elevation 1e50. The CLI accepted it, then wrote its elevation as a 51-digit fixed-point integer. Supplying the resulting dem.asc as the sole input to a new merge exited 2 with “number exceeds 48 digits or exponent range ±64”. Reopenable scientific notation or an explicit unsupported-range diagnostic is needed. GDAL's automatic type inference also needs to be scoped when claims concern preservation in another GIS. Owner P06 notified. Retest pending.

**R1 retest, closed.** V2 seam.py SHA-256 6d9cb33f35adc76084ddb135ba63ff522343c16ab70960f062e75893b876bf22. Created a fresh 1-by-1 tile with center x=1e50, y=0.5 and elevation 1e50. Two successive merges both exited zero and produced byte-identical DEM rasters. The height serialized as 1E+50 and the derived corner retained its fractional 0.5 exactly.
