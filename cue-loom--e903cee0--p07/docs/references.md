# Editorial workflow and prior tools

Read on 2026-12-01. The sample dialogue and fixtures in this project were created for the demonstration.

| Source | Evidence of a practical need | Design consequence for Cue Loom |
| --- | --- | --- |
| [Subtitle Edit, Point Sync](https://subtitleedit.github.io/subtitleedit/features/point-sync.html) | An editor selects a subtitle line, assigns its correct video position and repeats. The manual recommends more points for nonlinear drift. | Store the agreed pairs in a reusable text file. Allow sync points inside a caption and inspect both boundaries. Retain the original approved text. |
| [spion/subsync, usage and examples](https://github.com/spion/subsync) | The command-line examples interpolate variable local offsets, including a ramp followed by a fixed shift. The interpolation idea already exists. | Accept absolute old/new millisecond pairs, expose exact fractional endpoints, and register collapse or collision before publishing a verified copy. The differentiator is the validation and audit workflow. |
| [sc0ty/SubSync, FAQ](https://github.com/sc0ty/subsync/wiki/FAQ) | The FAQ explains that a single delay/pace correction can fail when releases differ around an advert or additional scene. Its audio-based synchronization infers points from matching speech. | Give the editor control of local anchors and leave the original media optional. A continuous time map still requires separate judgement for removed or reordered dialogue. |

The closest project in the earlier lab catalog, Cutback Room, is a sequence game. Cue Loom consumes an existing subtitle master and a timing map. It does not edit cut lists or segment the text. The sources establish a workflow and a prior solution to interpolation; they do not establish adoption or performance of this implementation.
