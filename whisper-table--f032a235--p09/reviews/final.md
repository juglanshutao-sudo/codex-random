# P09 独立终验

评审 /root/proof_final。版本 `57c7803955753927d5998ab9e3ae8e2bd9ffc8f0`。2026-12-02 在 Linux 用 `git archive 57c78039 whisper-table--f032a235--p09` 独立解包。Node v24.22.3、Python 3.12.14、Chromium 156.0.8078.79。

在归档目录运行 `node tests/engine.test.mjs` 得 6/6，`node reviews/trace-check.mjs "$PWD"` 用独立路径推演逐一比对 1,440 个局面帧，三关分别有 6、2、2 种胜席。`python3 tools/browser_check.py --out /tmp/whisper-final` 在回环站点完成键盘换座、错局、胜局、回退、存档重开、无效导入、触控换座和逐拍预测，页面错误为零。展开桌面第三拍的实际截图可读出 Milo → Jude 的重复收件，座卡各自显示 Send 或 Hear。390 像素手机上的三项条件位于桌面上方；另一张实操画面同时显示对上一拍的错误预判和下一拍问题。

另用 `python3 reviews/prediction-check.py .` 独立演算三关首尾两名可动人物互换后的路线，再用 390×844 Chromium 逐次提交 18 个预判，全部得到 Correct。涵盖无人交接、不同初始持有人、回传和最后一拍关闭预测。这份探针的预期值从初始人物及三个方向传播得到。可重放 v1 胜局，错误导入保留原桌。结论：通过。本次使用触摸模拟器，三关玩家难度尚无真人测量。
