# SpreadLedger · independent experience review

Independent reviewer `/root/r_visual`, task `experience`. The blind inspection preceded the source handoff. I opened the actual screenshot files with the image viewer, then copied the specified snapshot into a scratch directory for the commands below. Review period 2026-12-01, with command checks at 18:25 UTC and 18:54 UTC. Debian 13, Python 3.12.14, Node 24.22.3 and Chromium 156.0.8078.79.

Task `20261201-b50fa832-P02`. Source SHA `99a294969873e9418ea44c7b85eb27445f24b38b`. Exact input `/workspace/scratch/review/99a294969873e9418ea44c7b85eb27445f24b38b/spread-ledger--b50fa832--p02`.

**Blind inspection.** I opened `evidence/desktop.png` and `evidence/small.png` before reading the project. I could follow each row from L-number to printed section/page, status and delivery. On the phone these four values become two pairs. L5's detail and link extend below the phone viewport. On desktop, its expansion exposes the jump link. The two supplement entries both say “Delivery 2”; the line “include 2” made me reread the detail to work out that this is a candidate. There are no column headings. This is a low-priority clarity finding. “Possible delivery 2” in the summary and “may be unpaired” in the explanation would reduce the chance of treating both candidates as confirmed. The ordinary-width text has no visible horizontal clipping.

**Generated reports and CLI — PASS.** From the copied source I ran:

```sh
python -m unittest discover -s tests -v
python spreadledger.py examples/defects.xml --collation examples/defects.csv --out /tmp/rvx/defects
python spreadledger.py examples/national-tribune-18981110.xml --collation examples/tribune-collation.csv --out /tmp/rvx/real
python spreadledger.py examples/defects.xml --collation examples/defects.csv --out /tmp/rvx/defects
```

Raw results: `Ran 9 tests ... OK`, `2 delivery positions; 4 file records; 1 issue notices`, `8 delivery positions; 32 file records; 0 issue notices`. The duplicate output path returned exit 2 and `output directory already exists; choose a fresh path`. The generated synthetic HTML SHA-256 is `bf9a388587e1a821d6f2d3b3575f5a2fbb5894db14e997d4334acc497b07865f`. The independently generated real register SHA-256 is `9c77f9165e1007c15a1ad06f93f667f0ce765999bca9200d0ec1edc9d40f4767`.

**Evidence behind the ambiguous position — PASS.** I parsed the generated inventory, compared the two source rows, and inspected the generated HTML link and destination. Actual tuples were `('L5', 'ambiguous', True, [2])` and `('L6', 'ambiguous', True, [2])`, giving each source the possibility of remaining unmatched. Position 2 has `may_be_extra=False` and `['Unknown FILEID lost']`. The two links point to the same single `id="d2"`. The real register separates the first position's missing printed label, MODS sequence 1 and frame 529. The example CSV derives from that XML, so this establishes extraction and presentation only.

**Register interaction — UNVERIFIED independently.** The source uses native disclosure summaries and real fragment links. The screenshots show a disclosed row. I could not independently expand L5, follow the link, expand the delivery or verify the touch targets with a live browser. A long accession ID is accepted by the CLI; phone wrapping of that case has not been measured. No independent report-generation defect identified.

**Independent live browser check — BLOCKED.** Python Playwright attempted a local-file-only run under the default sandbox. Chromium exited before opening a page with `setsockopt: Operation not permitted`; disabling crash reporting produced `sandbox_host_linux.cc:41 ... shutdown: Operation not permitted`. Automatic review rejected the additional network permission because the approval service's usage limit had been reached. The managed browser separately blocked the local-file protocol. No independent touch, keyboard or focus outcome is attributed to those attempts. The screenshot observations and independent non-browser checks below stand on their own.
