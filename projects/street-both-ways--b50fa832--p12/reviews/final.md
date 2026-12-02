# The Street Reads Both Ways — independent release review

**Software verdict: PASS.** Reviewer `/root/interactive_release`, project `20261201-b50fa832-P12`, frozen V3 `ccdc06c52006641f615717e6a0bdf3ae56200b94`, 2026-12-02 UTC. Input `/workspace/scratch/review/ccdc06c52006641f615717e6a0bdf3ae56200b94/street-both-ways--b50fa832--p12`. I read the [V1 review](experience.md), and used Node 24.22.3, CPython 3.12.14, Playwright 1.62.0, Pillow 13.0.0 and Chromium 156.0.8078.79. Checks that regenerate files ran in a disposable copy.

**Visual reading.** I opened `desktop-route-v2.webp`, `mobile-route-v2.webp`, `desktop-comparison-v3.webp` and `mobile-comparison-v3.webp`. The phone's dark header now gives 阿梁, 1998, the date of the flood, travel toward the street entrance, and her purpose before the first paragraph. Desktop keeps that information alongside the ferry print. In the comparison, the common receipt appears once above the two accounts. The year and narrator labels associate the third key with 小禾 and the missing person in a photograph with 阿梁. Desktop shows both excerpts side by side. The phone stacks them and the reader scrolls to finish the second. The small route labels remain secondary to the text identifying the current location.

**V1 mobile orientation and interaction evidence — closed for Chromium.** In a 390×844 touch-enabled context the two turns at the seamstress's shop changed narrator, date, destination and purpose, then restored the original four values. Both resulting screenshots had zero horizontal overflow. I checked Enter entry and focus on the station heading, directional arrows, Escape restoring focus to the comparison opener, file chooser, browser download, both signed routes, replay cursor and refresh. A JavaScript-disabled context expanded one route through its signed letter. The browser suite rejected a malformed import while preserving the current ending. These tests used the shipped single HTML via loopback with networking disabled after load.

**Routes, comparison and historical knowledge — pass.** The engine ran 48 direction/object/postage journeys to their endings and reproduced each from its exported history. In the browser, a pinned daughter's route survived a new mother’s route, a canceled replacement and reload. Choosing different visits changed the remembered phrase and whether the reader could uncover the back of the receipt. The historical six-action prefix exported exactly the first six live actions. Resuming restored the completed ending. The bundled HTML reproduced byte for byte with SHA-256 `d09960603c55039a4fc566c6ecf6521d451c967dc398ab890216d857b7b934bf`.

**Additional independent reading and real file transfer.** Starting from the daughter's end, I pressed Right four times without inspecting the key or photo. Her line at the shop ended `我来找的是对方的名字。` I inspected the receipt, then pressed Left to turn at the same spot. The shared scene was identical. The mother's new line ended `另一头系着她的裤兜。` I pinned that journey, selected the earlier and later visits, and used Enter to open the daughter's paper back. The mother's visit still indicated an unopened back. A native download saved exactly `["D","walk","walk","walk","walk","look","turn"]`. I imported that file through the chooser in another, empty, touch-enabled browser context. The same mother's line and common receipt reappeared. Four left-arrow presses, Post and the blue-key gift produced a signed `—— 阿梁` letter containing `十七个人`. The desktop context made exactly one HTTP request, for `index.html`. Both contexts were offline after opening it.

**Reproduction.** These commands exited zero in the disposable copy of the frozen version.

```sh
python -B src/build.py
sha256sum index.html
python -B src/spike.py
node src/test-engine.js
CHROMIUM=/usr/bin/chromium python -B src/browser_check.py
```

**Remaining human evidence.** The readings above show where the text changes, and I could trace different interpretations to the same receipt. No independent human-reader group assessed whether the two orders reliably produce distinct interpretations, whether a target fraction reaches either interpretation, or how long an unaided reading takes. The documented five-to-eight-minute estimate remains unmeasured here. Physical-phone, screen-reader and Safari interaction remain unverified by this review.
