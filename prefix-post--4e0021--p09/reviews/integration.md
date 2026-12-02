# Dispatch and turn visibility

The batch controller /root checked V1 `93edb0227668d52384546c749cf17d6aac8d4e02`. The controller proposed the code-tree game concept and did not implement the rules or UI. A separate reviewer owns the independent disposition.

Before reading the UI source I opened the actual desktop and mobile screenshots. On desktop the route tree, shift number, dispatch and price calculation are visible together. On a narrow display the order list and confirm button precede the tree. The dispatch deadline is expressed as an absolute shift, yet the current shift is printed in the separate tree panel. This makes the time available to act harder to determine while choosing an order.

I extracted the project tree at the revision above and ran Chromium/Playwright over loopback HTTP. At 1280×900, 390×844 and 320×568, I used Enter to select an incompatible route and received the correct district feedback. I passed with the keyboard, saw two ledger records, undid the turn, imported the sample edition, chose office 3 and scrubbed to frame 4 of 12. None of the three viewports overflowed horizontally.

The top of the current-shift label was 284.8, 755.0 and 832.8 CSS pixels respectively. At 320×568, a player must scroll beyond the dispatch control to read the current shift. Surface the current shift or remaining shifts next to the order's deadline. Check the behavior at the final actionable shift, including after undo. A deterministic player always starting also deserves a measured seat-sensitivity check before drawing balance conclusions.
