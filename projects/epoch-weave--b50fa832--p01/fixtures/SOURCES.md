# Fixture provenance

The Albuquerque files are distributed as fixtures by the official ObsPy project. These contain actual IRIS-DMC station metadata and recorded EarthScope/IRIS-USGS Global Seismographic Network waveforms. ObsPy distributes the release under GNU LGPL v3.0 and includes the full terms in [ObsPy-LICENSE.txt](ObsPy-LICENSE.txt). Original agency and module information remains embedded in each XML. Credit the [Global Seismographic Network (IU)](https://doi.org/10.7914/SN/IU) for the observations.

Retrieved from the [ObsPy 1.4.2 release](https://pypi.org/project/obspy/1.4.2/) on 2026-12-01. The wheel used was obspy-1.4.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl, SHA-256 87bdde2cce9a12a85b77bd874bfe0d88457e8367aa21c653b78ab6c2e9f68622. The first three files are verbatim. The fourth is the unmodified first 512-byte physical record of a longer file.

| Local file | Versioned upstream location | SHA-256 |
|---|---|---|
| anmo-bh.xml | [IU_ANMO_BH.xml](https://github.com/obspy/obspy/blob/1.4.2/obspy/core/tests/data/IU_ANMO_BH.xml) | 6b810d2a7415ec92a6fc8c736ffe42bba939fae8f959b0b7b15646bc22629075 |
| anmo-bhz.mseed | [IU.ANMO.10.BHZ first minute](https://github.com/obspy/obspy/blob/1.4.2/obspy/clients/filesystem/tests/data/tsindex_data/IU/2018/001/IU.ANMO.10.BHZ.2018.001_first_minute.mseed) | 6cd52d90ab1f8f17e73400df1286aa3efd9069722232b80ca9578f23193530aa |
| anmo-lhz.xml | [IUANMO.xml](https://github.com/obspy/obspy/blob/1.4.2/obspy/signal/tests/data/IUANMO.xml) | 1643aaf61e46e868056de91af226e299d5f712154ae36c22ea6343f40b175667 |
| anmo-lhz-record.mseed | [IUANMO.seed](https://github.com/obspy/obspy/blob/1.4.2/obspy/signal/tests/data/IUANMO.seed) | c669badb62795f28b7636ee17086dc957c2982a4ac1af3fd46585a59b25a83fe |

The handover.xml and handover.mseed pair is an authored synthetic example. Rebuild it with `python fixtures/make_demo.py`. Its 100 stored integer values equal their sample indices. Its deliberately inconsistent instrument history exercises cases that the two observed waveforms do not exhibit.
