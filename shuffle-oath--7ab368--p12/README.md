# 错洗牌局

你决定下一张从左叠还是右叠出。约一两分钟后，为“每组都集齐符印”或“至少一组重复”下注，再翻开确切的十二张牌。洗牌规则可以故意破坏，同一串手势因此可能产生反例。

先从局谱设置选择三种符印、切点 2，向左叠逐张发出五张，再从两叠依次取 `RLLRRLRRLLRR`，押“全部集齐”。摊牌后用时间轴检查逐手牌号，下载局谱并重新打开，或打开 [示例局谱](examples/salon.json)。四种准备规则包括正常逐张反向发出、整叠提起、交换两张底稿牌、错开分组边界。后面三类有实际失败例，也有碰巧成功的洗法。

2–4 种符印，各重复四周期；系统保留每张牌的身份与来源，每叠内部顺序固定。命题适用于周期、反向分叠、对齐分组的约定。手工左右交织不涉及均匀随机抽样。

## 启动与核验

在本目录执行 `python3 -m http.server 8000`，浏览器访问 <http://localhost:8000/>。无需安装前端包。

模型核验用 Node.js 18+，执行 `node tests/verify.mjs`。浏览器核验需 Python 3、Playwright Python 和系统 Chromium，执行 `python tests/browser.py`。[实测截图](evidence/desktop-interleave.png) · [演示文件](examples/salon.json) · [研发阶段](ITERATIONS.md)。

## 参考与来源

| 已读参考 | 比较及可证差距 |
| --- | --- |
| [Diaconis 与 Graham，Magical Mathematics 第五章](https://assets.press.princeton.edu/chapters/s5_9510.pdf) | 学习逐张发出一部分再交织的准备、一般周期，与手枚举小牌组试例对照 |
| [Mathematics Awareness Month，The Gilbreath Principle](https://ww2.amstat.org/mam/2014/calendar/gilbreath.html) | 阅读表演活动说明以及任意切洗与固定对齐的区别，用反事实模式呈现条件 |
| [Assaf、Diaconis、Soundararajan，Riffle shuffles of a deck with repeated cards](https://dmtcs.episciences.org/articles/2733/download) | 阅读交错红黑牌与反色顶牌条件的论例，核对保持包内顺序和独立牌标识；不把手工任意交织宣称为统计均匀随机 |

程序、图形、示例及合成素材为本批原创，随附 [MIT 许可](LICENSE)。参考链接为原作者的资料。

## 给自己的洗法找反例

打开 [两手之差](examples/change-two-hands.json)，选择“整叠搬起”。原洗序碰巧成功。搜索全部 792 种保序交织，离原局最近的失败例只改两手，在第 2 组出现重复。点“复演这条反例”看具体牌号，也可回到搜索之前的局谱。两种牌叠的总张数不变，因而改变取牌方向的手数必为偶数。

## 本次交付的复验依据

有一局须改两手才会破坏分组结果；可保存失败洗序，逐张回放。 受验版本 `ff96d07e639c`。[visual 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P12/visual/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
