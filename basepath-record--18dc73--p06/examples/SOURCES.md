# Retrosheet sample

**The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at "www.retrosheet.org".**

DET198404100.EVA contains the first complete game from 1984DET.EVA, lines 1 through 143, copied byte for byte from the 1984 regular-season event archive. Downloaded 2026-12-01 UTC. [Data](https://www.retrosheet.org/events/1984eve.zip) · [Terms](https://www.retrosheet.org/notice.txt)

The included game is Texas at Detroit, April 10, 1984. The first-inning batting sequence and final score can also be checked against a journalist’s account of the broadcast. [NBC Sports](https://www.nbcsports.com/mlb/news/and-that-happened-texas-rangers-vs-detroit-tigers-april-10-1984)
0256c8ca9dc7b7e2d53933873a9030b04fb07ebd4bf3e8ed4a7531b9c283fc0d  examples/DET198404100.EVA

The independent reference table `evidence/retrosheet-expected.csv` comes from the publisher’s 1984plays.csv, not from the event tracer. To reproduce it, download the [1984 parsed tables](https://www.retrosheet.org/downloads/1984/1984csvs.zip) and run `python evidence/extract_reference.py 1984csvs.zip`. It retains the selected game’s play, batter, before/after outs and runners, plus the scoring runner IDs. Columns follow the [official crosswalk](https://www.retrosheet.org/downloads/pbpcrosswalk.html).
