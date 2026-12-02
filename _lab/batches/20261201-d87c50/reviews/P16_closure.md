# 阵列辨向 · Array Bearings · independent release recheck

Reviewed source commit `992bbc23bf112c1140f36a43e308e0d19d834674`. Independent reviewers: /root/p12, /root. The project owner is /root/p16.

The six original synthetic acoustic scenes now yield identical integer-delay power curves after translation. Fractional curves match within 1e−15 relative error. The full public workflow regenerated 49 calibration fits and 392 held-out bearings. With +10 dB or −15 dB pilots the mean error was respectively 0.83° or 24.84°, against 5.50° from the nominal map. Separately, an oblique pilot geometry on a fresh four-microphone case reproduced clean positions to 7.5e−16 m. Two invalid pilot controls are rejected. These data are synthetic and assume the stated far-field phase model. See [independent calibration recheck](P16_peer_recheck.md).

[Complete clean-archive command output](P16_testlog.txt). The V1 reports in this folder identify originating findings and roles.
