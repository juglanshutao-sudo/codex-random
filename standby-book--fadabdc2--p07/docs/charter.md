# Standby Book · design record

A stage manager comparing runs of a scene needs to know which timings moved after a live GO or a retimed fade. Produce a cue-by-cue paper trace from a flat spreadsheet, permit overlapping actions, distinguish unknown performance beats from known clock times, and compare two revisions by cue ID. Target an exact millisecond clock, deterministic outputs, useful call points for operators, and independent event simulation. This analysis runs offline and does not operate a show.

First uncertainty to test: does the next cue inherit a predecessor's action completion, the start of its post-wait timer, or a fresh manual clock? A sequential sum cannot express these relationships. The spike must preserve an overtaking automatic cue with a long pre-wait and a separate unresolved GO. V1 will export CSV for the prompt desk and JSON for automated comparisons, with validation and an original rehearsal. V2 belongs to an independent reviewer.
