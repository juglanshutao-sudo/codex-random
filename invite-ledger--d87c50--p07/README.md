# Invite Ledger

A calendar maintainer has a folder of scheduling attachments for one recipient. Which workshop is still happening? Which occurrence was cancelled? Which two messages need a human decision? Invite Ledger reads the organizer's original messages and prints each event decision, the revision that produced it, and the filenames behind every candidate.

## Try an inbox

Use Python 3.10 or newer and its standard library. The recorded runs used CPython 3.12.14 on Linux. Run these commands from this directory.

```sh
python3 invite.py examples/inbox/*.ics
python3 invite.py --format json --output /tmp/inbox-report.json examples/inbox/*.ics
python3 invite.py examples/contradictions/*.ics
python3 invite.py examples/bundles/*.ics
python3 -B -m unittest discover -s tests -v
```

The first inbox has nine attachments. The workshop remains cancelled at sequence 3 even though its sequence-2 invitation carries a later timestamp. The weekly critique remains active with just its December 16 occurrence cancelled. Press proof moves to room B, with both copies of the notice listed. A higher revision reopens the open day. The separate delivery example reports a tie between the north and south entrances and exits with code 3. [Text report](evidence/inbox.txt) · [Full JSON](evidence/inbox.json) · [Conflicting candidates](evidence/conflict.json)

The bundle example contains five VEVENTs in two attachments. A REQUEST supplies a weekly master and two moved critiques. A later CANCEL names December 16 and 30. The output has four rows: the master remains active, December 16 and 30 are cancelled, and December 23 still moves to 12:30 UTC. Each source names the one-based component number inside the original file. [Bundle report](evidence/bundles.txt) · [Machine-readable bundle report](evidence/bundles.json)

For your own mail, save the decoded `.ics` parts for **one recipient** in an inbox, including older invitations and cancellations. Rerun the command over the entire folder as messages arrive. The original files are the durable ledger. A previous JSON report is a snapshot and cannot replace the inbox as input. File modification times and argument order have no role in the result.

## Reading decisions

A key consists of the case-sensitive UID and either the master marker or the typed original RECURRENCE-ID. A moved meeting keeps its original occurrence ID even when DTSTART changes. Within a key, numeric SEQUENCE wins first and the original UTC DTSTAMP breaks ties. Each rank retains all distinct candidates, their full event properties and sorted source paths. Supplying the same path twice has no effect. A second file with the same event adds a source.

| Decision | Interpretation |
|---|---|
| active | A single REQUEST wins for this record. |
| cancelled | A single CANCEL wins. Keep the tombstone in the inbox even if the original invitation has never arrived. |
| conflict | Distinct candidates share the highest rank. Inspect all candidate properties and source files. |
| cancelled-by-series | The master is cancelled. The named record remains visible for audit. |
| inherits-master | The occurrence is governed by the current master. The explicit override predates a change of master date form or falls at or before a whole-series cancellation followed by re-invitation. |
| unresolved-series | The master has a current conflict. The effective state of its named occurrence is unresolved. |

Series projection is an explicit local policy. A current master cancellation suppresses all named rows. After a new master invitation, an older, unambiguously cancelling revision forms a cutoff for stale exceptions. A newer explicit instance revision can stand again. The supported recurrence forms are all-day DATE, UTC DATE-TIME and floating DATE-TIME. An occurrence must agree with the form of the most recent dated master at or before its revision. If the entire supplied master history is newer, the earliest dated master is used as the comparison. Mismatched or ambiguous forms fail with the offending component and rank. A change of form retires earlier explicit overrides while preserving their historical decisions. A separately supplied occurrence with no dated master retains its own decision. Only supplied records have rows. A report cannot confirm attendance or materialize instances from RRULE. JSON separates the record's own decision from the effective decision. Its sequence and DTSTAMP always identify the record itself. The master row contains the series evidence.

The text report prints candidate properties in full for conflicts. In JSON, `history[0]` is the head revision and each rank lists `variants`. Each variant retains `sources` (the distinct paths) and `components` (file and one-based VEVENT index). Exit 0 means every record head has a single candidate. Exit 3 means one or more heads conflict, including a head currently suppressed by a series decision. Older conflicts remain in history. Exit 2 reports invalid input or an I/O failure on stderr. An input error produces no partial report. With `--output`, replacement occurs only after the complete report has been written in the destination directory.

## Input profile

- Provide one UTF-8 VERSION:2.0 scheduling VCALENDAR per file. It may bundle a master and explicit exceptions, or a list of exceptions, under one METHOD and UID. Each master or occurrence identity appears at most once per attachment. A malformed component or a mixed-UID attachment rejects the entire batch before publication. METHOD may be REQUEST or CANCEL. CRLF and LF lines and space/tab folding are supported, including folds within a UTF-8 code point. VTIMEZONE and nested VALARM are rejected.
- Every event needs a nonempty UID, a UTC DTSTAMP and a mailto ORGANIZER. Organizer display name and language parameters are accepted. A UID shared by different organizers aborts the batch. Mailbox domain comparison ignores case and the local part retains case. The caller selects already routed, trusted organizer messages. Attendee targeting, delegation, organizer replacement, signatures and e-mail/MIME handling are outside the profile.
- DTSTART is required for REQUEST. A missing REQUEST sequence defaults to 0. CANCEL requires an explicit sequence. Sequences range from 0 through 2147483647. Calendar date/time validation supports DATE, UTC and floating DATE-TIME through second 59. A floating value keeps its wall-clock fields. TZID and RANGE parameters are rejected. These restrictions also apply to single-occurrence cancellation. Use all-day dates with VALUE=DATE. The ledger accepts a detached occurrence without reconstructing its original master.
- The parser validates the envelope and the fields required for revision decisions. Other flat event properties are retained for conservative candidate comparison. Property and parameter names and order are normalized. Selected single-valued text fields normalize iCalendar escapes. Other values and most parameter spellings remain representation-sensitive: equivalent RRULE spellings, for example, can trigger a tie for inspection. Calendar-level metadata such as PRODID is outside candidate equality. Full RFC validation and recurrence expansion are outside this tool's scope.
- Use a fresh path for `--output`. An output path resolving to an input is rejected. Output is a local review artifact and can contain original event details.

## Origins and development

Implementation, tests and the fictional Studio Exchange inbox were authored for this project. All addresses are examples. No upstream source or real meeting data was bundled. This directory supplies no separate license grant. Comparable systems and the documented user workflow are in [REFERENCES.md](REFERENCES.md). The executable milestones are in [ROUNDS.md](ROUNDS.md).
