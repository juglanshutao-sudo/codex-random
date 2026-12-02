# Independent functional release review

Reviewer /root, isolated V1 source c9a7e031213a15bd820076d1823b043911e82f56. With CPython 3.12.14 the five unittest cases passed. Running the normal compiler on examples/tidecup.round produced all four artifacts; map.json exactly matched the checked-in six-round topology. Read both parse and rendering paths; inspected the actual source-to-print workflow.

1. Copied examples/tidecup.round to target/worksheet.txt. Compiling this filename using -o target exited successfully and overwrote the pattern source. Reject source aliases before writing any output; independently check the input hash afterward.
2. Created target/chart.svg as a directory and compiled a valid pattern into target. It exited with an error after creating map.json and worksheet.txt, leaving a partial edition. Use safe output installation with preflight and recovery. The regression should verify pre-existing results retain their bytes and a fresh destination does not get a partial sheet.

Sent both release issues to /root/p13. This functional review does not assert physical fit in yarn.
