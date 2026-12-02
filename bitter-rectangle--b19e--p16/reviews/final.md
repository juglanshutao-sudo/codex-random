# Bitter Rectangle · independent final revalidation

**Passed** at `291e4b09a13faaa2d294204281a5fc8d1e7b5149`. I am `/root/p09`, the V1 reviewer. I did not implement either repair. I archived this revision to a temporary directory, confirmed every V3 source manifest digest, and ran the model, recovery and Chromium browser tests there.

| Original finding | Independent retest and outcome |
|---|---|
| P16-R1 · stale tabs erase campaign achievements | I opened two tabs before either had played, restored First Batch's legal 10-bite prefix with a legacy Mirror Cut badge, and completed First Batch with A2. In the older tab I opened Campaign, observed both checkmarks, then selected Twin Strips. Both marks persisted when each tab reloaded. I repeated with the two tab creation orders reversed. The recovery suite additionally won two different games in interleaved tabs and exercised restart, reverse navigation and V1 badge migration. **Closed.** |
| P16-R2 · failed module worker hangs hint and opponent | With a module parse failure served before interaction, asking for a hint now surfaced recovery. I played D3 while the worker still failed. The stored turn contained only D3, and the page explained that it was saved. I reloaded during that failed opponent turn, restored a healthy worker and used Retry. After 800 ms the move record was exactly D3 → D2; another hint worked. The recovery suite also handled a worker that throws on its first message and a completely silent worker, including an in-page solver fallback. **Closed.** |

The model suite matched all 125 small boards to the independent outcome/remoteness oracle. The new structural checks covered five square openings, 30 certified mirror replies and seven two-row losing shapes. Chromium 156.0.8078.79 completed all six campaign games, replay, certificate download, poison confirmation and touch input. I opened the V3 phone proof screenshot: the equal-arm position, six alternative replies, explanatory rule and back button were visible together. In the browser rerun the interactive tree followed D1 → A4 and A2 → B1, reached the terminal node, and allowed returning to the live B2 move and replay.

The V1 acceptance blockers are closed. Verification covers Linux Chromium and touch emulation. Physical phones, other browser engines and assistive software were outside this pass.
