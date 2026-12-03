# Sink Bell 独立使用评审

## V1 · 四曲可通关，导出路径保护及键盘焦点需修

从 `/workspace/lab41-isolated` 执行 `git archive eaf00184474faa449de08aa1f020322d55d87041:sink-bell--5fb1bc7f--p12`，解压到 `/tmp/review-play-5fb1-frozen/P12`。先单独打开作者的 desktop.png 和 mobile.png，记下[盲审观察](play-evidence/blind-first-look.txt)。桌面分得清本拍目标、实收与终盘；窄屏从上到下先呈现网络和乐谱，投币与撤回需要滚动。

在冻结目录运行 `python3 -B tools/browser_check.py --out /tmp/review-play-5fb1-frozen/p12-v1-ui`。另运行 `python3 -B /workspace/lab41-isolated/sink-bell--5fb1bc7f--p12/reviews/play-evidence/v1-gameplay.py` 和同目录的 `v1-cli.py`，前者启动临时回环服务，在 390×844 的 Chromium 执行。真实导出[第三拍存档](play-evidence/v1-three-beat.json)。[独立浏览器实录](play-evidence/v1-run.txt) · [CLI 实录](play-evidence/v1-cli.txt)

- 首关投 B 首拍失手，撤回后 AB 过关，沿“下一曲”用 ACBB 过第二关。第三关 CBAAB 每拍合谱，终盘却为 [1,0,2,2]，界面正确拒绝。重开走 CBD，导出，拒绝 C 连投两次的坏存档，再导入、从第一帧回看、刷新后 DA 胜出。第四关 CAAEDC 得到全站烧通。说明终盘策略、回放与恢复均实际生效。
- 独立的命令行流程用 CB 询问策略，得到唯一续解、下一手 D；导出及另一进程重读均得到一致的数列、盘面与提示。

### 自定义关卡可能被存档覆盖

用 `levels.json` 的临时副本执行 `python3 score.py duet A --levels my-levels.json --save my-levels.json`，退出 0，同一文件变成三字段标识加走法的存档。随后用它启动曲目失败，错误为“关卡数量应为 1–24”。这会丢失用户自己编的曲目；正常导出路径工作正常。验收应让实际同一关卡输入与存档输出路径在写入前退出 2，保留输入字节，并能重新载入；独立输出路径仍应可重开。

### 键盘连续投币

第四关用 Tab 聚焦 C 并按 Enter，新的 activeElement 为 BODY。下一次 Tab 才回到 A；随后聚焦 A、Enter，拍数成为 2/6，A 尚余一枚；再次按 Enter 拍数仍为 2/6。重绘替换了聚焦按钮。该关的解正需要连投 A。验收应验证同一站还有筹码时可连续键盘激活，站点用尽时转移到可用控件，整关从投币到结果都能追踪当前焦点。

## V3 可验能力差距

第四关固定终盘使“烧灼门”无法进一步区别具有相同目标盘面的解。V3 可增加终盘允许一组盘面的编曲方式，设计两条同谱路径，二者均满足库存目标，只有一条通过烧灼门。逐序列穷举应能分别列出两条路径、末盘及逐层烧灼结果，UI 也应解释是哪一条条件判负。
