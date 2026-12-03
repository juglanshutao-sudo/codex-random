# 最后一只抽屉

十一月十六日，青浦巷十七号的裁衣台还在原处。下午五点前，你替先搬去新屋的妈妈清点三件旧物。约六分钟一轮，无计时压力。桂姨掌衣箱，梁青守渡口，小谷开饭铺。你决定他们能带走什么。

**开始阅读**　打开 [index.html](index.html)，或在本目录运行 `python -m http.server 8000` 后访问 `http://localhost:8000/`。页面使用简体中文、键盘或触屏，运行无需安装第三方包，也无需联网。用 Tab 移动焦点，回车选定，Esc 合上交接簿。

先读物件正反两面，再选接手人。上一位来客的去向会出现在下一段证言里。读到抽屉底时，有人把新夹件送到门口。翻看其上的痕迹，再决定把它随信带去新屋或留给明早开门的人。你可以把写有次晨补记的离店收据打印或存为 PDF，再从门口重读。本机浏览器自动保存当前位置；隐私设置可能限制刷新续读。多个标签页发现进度不一致时会保留原件。可打开共用存档，或从当前页单独读；单独读程保存在本标签中，刷新后仍可继续。

## 读程与验证

- [开场桌面截图](evidence/v1/door-desktop.jpg) · [手机开场](evidence/v1/door-mobile.jpg) · [手机上的第二位来客](evidence/v1/visit-mobile.jpg)
- **含剧透**　[V3 真实打印的收据](evidence/v3/printed-receipt.pdf) · [同一离店决定，另一件夹件](evidence/v3/mixed-13.txt)
- [V0 物证可追溯性实验](evidence/v0/notes.md) 与 [原始路径](evidence/v0/routes.json)。用 `python evidence/v0/probe.py` 可重跑。
- [V1 浏览器实测](evidence/v1/readthrough.json)。测试枚举三次二选一与两种离店决定的全部 16 个组合。覆盖后续证言、触屏、键盘入口、存档恢复、损坏存档、无写权限和印件逐行对照。比较的是物件去向与可见证言，未开展真实读者研究。
- 复测需要 Python 3、Playwright Python 包、Chromium 与 Poppler 的 pdftotext。运行 `python -m pip install playwright` 后，可指定本机 `CHROMIUM` 可执行文件，或运行 `python -m playwright install chromium` 安装浏览器。然后执行 `python tests/readthrough.py --evidence /tmp/drawer-check`。该脚本只在回环地址启动临时服务器。

## 参照与边界

1. 作者官网介绍跨八次搬迁以留下和带走的物品侧写人物。这里把同一件东西接到下一人的日常动作上；没有模拟物品的空间摆放。查阅官方介绍与 Features。[Witch Beam · Unpacking](https://www.unpackinggame.com/)
2. 官方介绍以同一栋房子容纳不同家人的短篇，语气与玩法随人物变化。这里从衣箱、渡口班表和饭勺进入同一条街的往事，三人的交互形式仍共享翻看与递交。查阅官方游戏介绍。[Giant Sparrow · What Remains of Edith Finch](https://www.giantsparrow.com/games/finch/)
3. 入门教程拆解 knots、diverts、choices，展示选择后再汇合。本作把来访次序固定，在汇合正文里继续查上一件物品的持有人。使用原生 JavaScript 实现，未引入 ink 运行时。查阅 “The anatomy of an ink story”。[inkle · Writing web-based interactive fiction with ink](https://www.inklestudios.com/ink/web-tutorial/)

故事、人物、页面设计、代码及测试均为本项目原创。工作台封面由 OpenAI ImageGen 根据原创静物描述生成并压缩为 WebP，未采用参考游戏素材。字体使用设备系统字体。代码采用 MIT 许可，原创文字及封面按 CC BY 4.0 提供，以作品名《最后一只抽屉》署名。见 [授权](LICENSE.md)。

[V1 独立盲读与实际读程](../_lab/batches/20261202-1369b9aa2b/reviews/P10/root-v1.md) · [V2 跨标签读程保护与复现](evidence/v2/notes.md) · [V3 混合去向对读、终局截图与印件](evidence/v3/notes.md)
