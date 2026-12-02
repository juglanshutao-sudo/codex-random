# P07 release recheck — pass

Reviewer task `/root/p13`, prior review `p13-v1.md`. Tested frozen `/tmp/final-review/P07` release `1723ffc5`, reader SHA-256 `ea6c40c1de5659f4471c7970e452d5c46c3ab47fc7182099902ea3434685ac0c`. Linux, Python 3.12.14, 2026-12-02.

## Prior findings

`python3 -B islands.py time examples/three-records.edf 0 -1/8` returned 0 and status before. Repeated the original byte edits on separate copies of the bundled synthetic example (record identifier at 88:168, short date at 168:176). With `Startdate 01-JAN-2085 X X X` and `01.01.yy`, summary returned 0, date 2085-01-01. With full date X or 02-JAN-2085 and the same short date, each returned 2 with zero stdout bytes. Removing a byte from the unmodified example and running spans also returned 2 and zero stdout. Both original findings are resolved.

`python3 -B -m unittest discover -s tests -q` ran 13 tests, all passed. On the earlier pyedflib upstream fixture, summary reported 698 records and sample 0 still began at 0.3945312 s. Only counts and relative offsets are retained in this report.

## Independent public discontinuous fixture

Used the MNE issue author's generated [attachment](https://github.com/user-attachments/files/22546797/basic_EDF_D.txt), SHA-256 `256e44ac3905a7567e342db2b2e4067fbb10fb895064df083727bcfccec6c749`. Independently located the annotation lane using the EDF header signal count, sample counts at offset 256+216×N, annotation label position and two-byte stride. Direct reads of the four clock TALs returned 0, 1, 3 and 4 s. Named TAL onset values were 1/2, 1, 7/2 and 9/2 s. The following commands were run from the frozen root. Event text and absolute dates were kept out of the report.

```sh
F=/tmp/external-fixtures/mne-13429.edf
python3 -B islands.py spans "$F"
python3 -B islands.py events "$F"
for channel in 0 1; do
  python3 -B islands.py alignment "$F" "$channel"
  for t in 1/2 1 7/2 9/2 2 3; do python3 -B islands.py time "$F" "$channel" "$t"; done
  for i in 50 100 250 350; do python3 -B islands.py sample "$F" "$channel" "$i"; done
done
```

Parsed CSV by named columns and JSON by field. Spans were recorded [0,2), gap [2,3), recorded [3,5). Time queries exactly at 2 and 3 returned gap and recorded for both channels. On both 100 Hz channels, the four clock-based sample IDs in the alignment CSV were 50, 100, 250, 350. Independently computing record×100 + floor((event−record start)×100) against the raw clocks gave the same four IDs, and all eight sample queries mapped back to the original timestamps. Packed-clock results were 50, 100, 350 and after. The 4.5 s event survives and is attached to sample 350 in the final record. These data reproduce the alignment difference described in the [source issue](https://github.com/mne-tools/mne-python/issues/13429).

Decision: pass the reviewed CLI scope. The independent EDF+D file has one gap and equal rates. Coverage of additional device writers and hardware-clock correctness remains unmeasured.
