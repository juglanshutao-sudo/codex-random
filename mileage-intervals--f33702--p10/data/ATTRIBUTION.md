# Data provenance

Quinlan, R. (1993). *Auto MPG* [Dataset]. UCI Machine Learning Repository. DOI 10.24432/C5859H. The UCI record credits the CMU StatLib collection and the 1983 ASA exposition. The downloadable archive and its official license designation were checked on 2026-12-01. [Dataset and license declaration](https://archive.ics.uci.edu/dataset/9/auto+mpg) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Official ZIP](https://archive.ics.uci.edu/static/public/9/auto+mpg.zip)

| Local file | Derivation | SHA-256 |
|---|---|---|
| auto-mpg.data | Exact archive member, 398 labeled cars | 48b830e11feee5572525f8f1691ddb9d38d3d7b7063edcd8fca672c2a5e17d8d |
| auto-mpg.names | Exact archive member, source notes and variables | f6ac336f3b11955d71adee2100faf30f8c1be20e6727476836d437d35804599c |
| unlabeled-original.txt | Eight original lines beginning with NA, copied from auto-mpg.data-original | 4979bfaf38e4fdb2e7084ede777d8aec11995be5931aed805e0908fb56157fc8 |

Original ZIP SHA-256 is `5fc1507522b73b8050d3aa45df51eefe1b666ae5f428a5f1347b6483339f1003`. The labeled file already excludes eight records with missing targets. Six retained rows have unknown horsepower. The Citroën JSON transcribes the first of the eight excluded records, with a four-digit year; the second JSON is a teaching variation with weight reduced by 300 lb. The model, ledger, scores and example outputs were generated locally from the cited data.
