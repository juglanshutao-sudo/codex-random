# P11 · Branch Buffer V3 final review

Independent reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P11`, release snapshot `da354ed01579e2bb8232731a041492b2af9bb7f3`. I used Python 3.12.14 and left the product files and Git untouched. The independent check is `python3 -B review_probe.py 11` in this report directory.

## Observed evidence

- `python3 -B verify.py` exited 0 with 20,657 inverse coordinate checks across 1,801 versions and the separate 1,034-version Unicode block-boundary oracle. At 4,096 append pieces before compaction and 64 afterward, the compacted height was 7 and 120 of the prior root's 127 nodes were shared by identity.
- Normal demo and fresh-process reopen exported the exact expected UTF-8 strings `犬😀\n` and `猫😀!\n`. A separate 46-command oracle matched every position and offset involving CRLF, ordinary CR, NEL, a leading combining mark, astral scalars, consecutive LF and deletion to an empty buffer.
- My original V1 reproduction of `--save` equal to `--append` now exits 1 before printing rows. Save and export reject primary and append paths directly and through hardlinks and symlinks. Two output aliases also reject when neither aliases an input. The original file hashes were preserved. Duplicate keys at the root and inside a command reject. An invalid second appended command preserved both prior outputs and printed one preceding row, matching the documented streaming behavior.
- A separate 261-scalar append trace made one leaf at versions 63 and 64, two at 65 and 128 and five at 261. Forking at version 63, exporting the archive, and replaying in a fresh process preserved both edited and original texts exactly. Fresh `measure.py` at 4,097 retained roots reproduced 4,096 → 64 pieces, height 13 → 7, and 5,906,968 → 3,263,408 live traced Python bytes.

## Verdict

V3 resolves the destructive append-output overlap and silent duplicate-key findings. Bounded preceding-piece compaction gives a measured persistence improvement over V1 while retaining every branch and its Unicode-scalar coordinates. The allocation result concerns sequential appends with all versions retained. The tool still replays its archive to open, and short edits near the start of the buffer can fragment. No blocking issue found in the tested release scope.
