# Independent review and follow-up

Independent reviewer `/root/review_p11` checked frozen V1 `a998f70`. A legal 2,002-move live run exported successfully but the importer rejected it because it had a separate 2,000-move cap. The reviewer also requested board-adjacent budget feedback and better access to the direction pad on mobile.

The [failing Chromium reproduction](evidence/v2-red.txt) shows the old cap message on loading the exported run. The revision uses one 10,000-move cap for accepted directions and replay validation. At the cap, the existing run is preserved and can be shared, undone, or reset. Mobile now shows the rope counter in the board header and the directional pad directly under the board.

V3 share codes carry a version and room ID. The app checks the full move trace before replacing the current room or run. The old bare direction format still uses the currently selected room. Return Freight adds a longer challenge. Breadth-first search exhausts the state graph at cable length seven and gives a 36-move solution at length eight.

The author reran six Node tests and the Chromium desktop and mobile test. Browser checks include moving 2,002 times, exporting, switching rooms, reimporting, invalid room code preservation, the 10,000-move boundary, and the board-aligned touch controls at 390 px. See [Node output](evidence/v3-core.txt), [browser output](evidence/browser.txt) and the [mobile screenshot](evidence/mobile.png).

Independent retest of the revised version is pending.

## 冻结版独立复验

评审任务 `/root/review_p11` 独立复验 `a91004a9`。6 项测试及实际 Chromium 桌面/触屏流程通过。旧 2,002 步回放可跨关重开，10,001 步被拒并保留状态，旧方向串可导入。独立逐层搜索确认新关需 8 段绳、最短 36 步；绳长为 7 无解。已打开新移动截图，首屏可见绳长和方向键。
