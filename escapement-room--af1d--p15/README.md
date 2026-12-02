# Escapement Room · 擒纵室

五章离线制表谜题。按谱调好铜钟和银钟的轮比、棘爪相位与脉冲来源，让每一声钟都落在指定节拍内。画面中的机芯与记录纸带共用同一套整数节拍模型。

![第一章第八拍，铜钟按时敲响](evidence/desktop.png)

## 开始游戏

从本目录启动本地静态服务器，在浏览器打开 `http://127.0.0.1:8015`。

```sh
python3 -m http.server 8015 --bind 127.0.0.1
```

所有游戏脚本、样式及图形均随项目提供，无须安装运行时包，无外部请求。也可在允许打开本地 HTML 的浏览器中直接打开 [index.html](index.html)。此次托管 Chromium 的策略拦截了 file URL，自动化验收使用本机回环地址。保存进度需要保持同一浏览器和地址；存储受限时仍可玩完整流程，刷新会丢失该次进度。

1. **Chime score** 从左往右阅读。A ◆ 是铜钟，B ● 是银钟；同拍双响时先 A 后 B。`A 2–4` 表示第 2 至 4 拍皆可，通过并正中第 4 拍可争取三星。
2. **Train settings** 选择每转所需的输入数。÷4 在收到第 4、8、12……个输入时释放。后续乐章可切换两座钟的机芯，旋转棘爪的通断序列，并把银轮的驱动改接到铜钟的实际输出。棘爪始终按主拍推进。
3. **Step** 逐拍观察；**Run movement** 自动运行，再按一次暂停。记录带内点击已经录下的拍号可检查当时的齿轮和声音。方格中的 × 标记被棘爪拦下的释放。
4. 演奏结束会指出第一处偏差。三种星级均可解锁下一章。**Replay** 回放最近一次完整演奏，即使刚刚修改过配置也可对照。**Exit replay** 回到正在调校的配置与拍位。**Movements** 可重玩已解锁章节并保留最高评级。
5. 展开 **Inspect signal path**，同一拍可分别查看输入、累计输入次数、轮转释放、棘爪槽及响铃。出错后按 **Locate mismatch** 跳到首个分歧及建议先查的部件。对于以铜钟为源的银轮，可以沿 **Follow brass output** 看上一级；**Compare input routes** 在不改轮比和棘爪的前提下，对照两种输入线路截至该拍的计数和结果。
6. **Field guide** 包含当前乐章的提示。使用 Tab、Enter、空格和方向滚动可操作；Escape 关闭对话框。声音默认关闭，可用 **Sound off** 开启双音色合成钟声。

## 乐章

| 章节 | 时域 | 新问题 |
|---|---:|---|
| The first stroke | 12 拍 | 从钟声间隔反推轮比 |
| The missing beat | 12 拍 | 在四槽周期中移动唯一开放位置，比较提前与准点的评级 |
| A pair of bells | 12 拍 | 把交错的声音拆成两条独立的周期，处理同拍双响 |
| The borrowed pulse | 16 拍 | 判断银轮应直接吃主脉冲，还是只吃铜钟通过棘爪的释放 |
| The night watch | 24 拍 | 联合调整两个五槽棘爪、两组轮比和银轮输入，允许等价解 |

[小屏通关画面](evidence/phone.png) · [串接钟组完成画面](evidence/cascade.png) · [首个故障拍及两条输入路的对照](evidence/signal-path.png) · [四个设计方向与 V0 验收冻结](docs/design.md)

## 验证

```sh
node tests/engine.cjs
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/browser.py
python3 tests/browser.py --screenshots
```

引擎验证仅依赖 Node.js 18+。测试枚举全部 328 组设置，独立冻结每章目标，校验每拍的输入与释放、阻断、首个计分分歧、次序和三档评级。五章对应的三星解数为 1、1、1、1、3，原始配置均无法通关。第四章专门检查第 4 拍铜轮释放被棘爪截住，银轮计数不会推进。

浏览器验证使用 Python 3.10+、Playwright 与 Chromium。可通过 `CHROMIUM=/path/to/chromium` 指定系统浏览器。脚本对真实界面运行五章，检查失败→调校→通关、回看旧配置、逐拍检视、关闭对话框后的键盘焦点、存储受限和损坏恢复，并检查 320/390 像素宽度。运行时会启动回环服务器。截图是游戏的实际演奏状态。扩展测试还检查四个修正和定位流程：窗口缩小后当前拍仍可见，点选已录拍时按声音开关试听，最后一步及乐章菜单保留焦点，断裂的存档评分与解锁顺序一致。第四章在第 2 拍用直接输入会多响银钟，改接铜钟时银轮当时仅收到一次输入。测试还从第 4 拍的银钟“无输入”沿线路回溯到铜棘爪的实际阻断。

## 三项参考与项目差异

- 阅读 Ciechanowski 的 *Mechanical Watch* 中 Escapement 一节，观察棘轮被叉瓦锁住、释放再锁住的过程。剖视图把轮的释放和经过棘爪的敲钟分成可见状态。本作采用离散逻辑盘；齿形、惯性和力矩均为示意。[Mechanical Watch](https://ciechanow.ski/mechanical-watch/)
- VCV Rack 的 MIDI-CV 核心模块分别提供时钟与可选择除数的 CLK/N 输出。这里将除法定义为每收到 N 个脉冲才释放一次，另将下一级的计数源做成可以改变解的选项。本作不会发送 MIDI 或控制外部设备。[VCV Rack Core Modules](https://vcvrack.com/manual/Core#midi-cv)
- Ableton Live 12 的 Euclidean MIDI 工具允许每个声部独立旋转相对于时间选区起点的图案。这里固定断开槽的位置，允许玩家旋转棘爪，并通过时间窗和静默拍来推理；五槽模板是手工设计，与参考工具生成的音符不同。[Ableton Live 12 MIDI Tools](https://www.ableton.com/en/manual/midi-tools/#euclidean)

参考资料查阅于 2026-12-02。界面视觉采用 Codex Designer 本地方法文件确定四个方向，选用制表剖视图。所有图形以原创几何程序绘制，声音由 Web Audio 振荡器合成，字形回退到设备字体。项目代码、图形和截图采用 [MIT 许可证](LICENSE)。

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P15-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
