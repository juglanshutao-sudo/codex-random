# Cue Splice independent release review

Reviewer /root/release_a. Batch 20261201-2cf221aeab. Reviewed commit 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 via per-file git show. Verdict **pass**.

Read DESIGN, README, cue_splice.py, timecode.py, test and oracle implementations. The QLab and Matchbox material connects the point-cue/reconform workflow to a real editing case. The FFmpeg comparison exercises the clock, independently of CSV matching. The product's explicit edit list and single-day, constant-rate assumptions are visible in the README.

Ran ./verify.sh (five tests passed) and the real --rate 29.97df example. Reopened the ZIP to verify that its three members were byte-for-byte the supplied evidence. Five source cues, three segments and six resulting triggers gave two mapped, two reused, one deleted. Repeating the output path returned 2, and the first package remained byte-identical.

Built new UTF-8 BOM CSVs for 59.94df with (1) a last-frame cue in [23:59:59;59,24:00:00;00), (2) an event on a skipped-minute's first valid frame 00:01:00;04 reused twice, and (3) a cue at both source ends 00:01:00;05. Reopened rows gave X at 00:00:00;00, Y at 00:00:00;01 and 00:10:00;00. The terminal cue was deleted. A name with Chinese text, a literal comma and an embedded newline survived exactly. Summary SHA-256 matched the input bytes. Forcing the first two destination frames to coincide returned 2, cited both segment IDs, and produced no ZIP. python3 check_clock.py matched libavutil.so.59 on 35,115 29.97df and 63,104 59.94df labels. No blocking finding in this scope.
