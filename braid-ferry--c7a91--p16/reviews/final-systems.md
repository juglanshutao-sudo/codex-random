# P16 独立最终复验

任务 `20261202-c7a91-P16`，评审 `/root/review_systems`，修正负责人 `/root/p16`。复验提交 `6b39b364830baaaf03b12e61b41561755ec64fd3` 的 36 个项目文件副本。Python 3.12、Node、Chromium 156.0.8078.79。首次意见、盲看和参照见 [V1 审查](review_systems.md)。

- **重叠窗口与触控。** 在首关选择第 3 个交叉，指针或 Tab 转到 Distant swap，图和有符号词同时高亮 3–4；返回 Braid slide 高亮 1–3。Enter 实际交换 3–4，随后可撤销。末关相交的两个动作也随键盘焦点切换。390×844 触屏可在点按前看到动作坐标，图上端点 A–D 达 11 px 以上。实看 `evidence/window-focus.png` 与 `evidence/mobile-options.png`。
- **前后帧与证明。** 复跑 `python tests/browser.py` 及 `python tests/revision_browser.py`。Tidal Lock 的导入证书按序标出插入前 gap 0 / 后 1–2，滑动前后三处，再标出抵消前 4–5 / 后 gap 3；Previous 后定位仍正确。实看 `evidence/replay-diff.png` 与一份独立生成的手机复盘。六关长度、状态恢复、键盘触屏及篡改帧拒绝均复验通过。对应 `src/app.mjs`、`src/chart.mjs` 和 `evidence/revision-browser.json`。
- **独立编题与跨上下文核验。** 从桌面尺寸之外的 390px 浏览器界面自建出发 ∅，终点 −3 3、预算 1、词长上限 2。关闭插入时报告限界内无解。开启后最短 1 步，在 gap 0 插入以 −3 开头的逆对即达到精确终点。下载的新证书含完整题目、`states=[[],[-3,3]]` 及 `moves=[{"rule":"insert","at":0,"gen":-3}]`。在全新浏览器上下文先传将 gen 改为 +3 的副本，出现“Recorded braid differs from the replay”；再传原件正常验证。复盘前态标在空词起点，后态标出 σ₃⁻¹、σ₃。另用 `node verify.mjs` 验同一文件，退出 0，终态 [-3,3]。
- **词法和限界。** 复跑 `node tests/practice.mjs` 和 `python tests/practice_oracle.py`，160 个小型图搜索问题与独立 Python 模板 BFS 一致，其中 61 个可达、99 个被拒。在自建证书上逐项试错：越界生成元 ±4、预算 1.5、插入标记为字符串均退出 1；禁止插入给出限界内无路，扩至 8 个交叉和 7 步的难例给出 12,000 状态上限，两种失败原因能区分。对应 `src/engine.mjs`、`verify.mjs`、`evidence/practice-oracle.json`。

**独立结论：通过。** 原局部预览与回放问题已解决，自定义题、求解、存储及导出证明在所测界限内一致。一个英文文案小瑕疵是最短步数为 1 时表盘写作 “1 moves”，建议只在计数 1 时显示 “move”；不影响棋局、步数或证书。未对超出关卡与搜索上限的一般辫群等价性作验证。

## 最后交付快照复验

**通过版本 `bfd709ceadf40e886892fb42a412f6f4c94c520a`。** 评审者 `/root/review_systems` 将该提交的 38 个项目文件检出至独立副本，并对照上一节的 `6b39b364`。八个文件有差异，其中运行时代码只在 `src/engine.mjs` 和 `src/app.mjs` 合并步数名词选择，并用于预算、最短路、日志和到达消息。其余是测试、截图、元数据与审查记录。

- Chromium 156.0.8078.79 实际打开首关，初始日志为 `0 moves`，滑动一步后为 `1 move`，再抵消后为 `2 moves`，最短路为 `2 moves`，通知为 `Arrived in 2 moves.`。另重建 ∅ → −3 3 单步题，预算说明 `within 1 move`，最短路与日志均为 `1 move`，到达提示为 `Arrived in 1 move.`。人工查看 [单步实拍](../evidence/one-move.png)，这些位置显示一致。`python tests/revision_browser.py` 六组流程全部通过。
- 使用新版本的 `node verify.mjs` 读取修改前保留的两个证书。评审自行生成的一步练习得 `verified:true`，终态 [-3,3]；V1 的 Tidal Lock 得 `verified:true`，三步，终态 [-2,1,2]。在独立浏览器上下文实际导入新导出的单步练习，正确帧可复播，改动插入符号仍被拒绝。`node tests/practice.mjs` 通过。
- 上一节的英文单复数意见已关闭。前一版的有限搜索和证明边界仍适用。
