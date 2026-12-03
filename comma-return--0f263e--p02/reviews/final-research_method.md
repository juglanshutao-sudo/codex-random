# P02 方法终验

审核人 `/root/research_method`。被审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`，2026-12-03。经 Git 树检出的 41 份项目文件在独立目录复测。**通过，关闭 V1 关于起点改变定锚的意见。**

V2 将循环切点、零偏移锚点做成两项独立干预。九条谱面共 96 个切点，固定与自适应模式在两种干预下产生 384 次 LP 比对，最大差为 5.31×10⁻⁸¢。当锚保留在原事件时，移动切点的最大变化为 5.69×10⁻¹⁴¢。AC-3 将锚从 C 移到紧随的 Am 时，两模型同为 7.641287¢，降幅由 34.36% 变为零。主图从 primary.json 与 frontier.csv 原样重绘，C 锚定的预设主结果仍为 3/9。[逐切点台账](../evidence/origins/cuts.csv)

V3 声音核对从 BC-3 两次公开 solve 输出开始。按 CSV 持续音的起止帧定位每个和弦，逐个比较解表偏移，两模式的最大差均为零。另由 MIDI 编号与偏移重算基频，按 22,050 Hz、六个谐波、220 帧线性包络及公开增益独立矢量合成。每份音频有 24 个起音，两个 176,400 帧的实际有符号 PCM 与独立重建均为 **0 个采样点不同**。冻结音频实测的每文件 48 个基频与账本最大差分别为 0.00077¢、0.00107¢。谱面与听样一致；本核查不能确认听者对 11.6413¢ 和 6.6295¢ 最大音程误差的感知差异。[渲染设置](../evidence/listening/render.json)

在项目目录运行 `python -B verify_origins.py`、`python -B verify_listening.py`、`python -B figure.py`。重绘 PNG 与冻结图的 SHA-256 相同。独立声波重建使用 `python -B compass.py solve examples/bc-three.json --budget 8 --mode fixed` 和 `--mode adaptive` 两份解。另以 `--anchor 99` 请求超出 16 个事件的锚点，程序返回 2 并指出锚点越界。
