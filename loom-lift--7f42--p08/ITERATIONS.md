# 开发与验证依据

## V0 · 物理梭口的交叉核对

优先验证直接提综与系结推导能否归一为同一组织图。实现逐端穿综、逐梭踏盘并集、下开口补集和两路首处冲突定位。原始记录含平纹、上下开口的两份斜纹及冲突文件返回的行号。[V0 实测](evidence/v0.txt)

`python tests/check.py` 可以重做相同组织格及冲突检查。此阶段交付物仍只在内存中，还不能给织工纸单或审计跨重复浮长。

## V1 · 可打印且可重开的织单

新增两面、两向的极大浮线扫描，支持有限与双向重复图样。新增打勾的 A4 PDF、结构 SVG、浮线及逐梭 CSV、JSON 汇总，以及关闭输出文件后重新解码的验算。运行 `python loom_lift.py examples/point-sampler.wif --out my-sampler --mode repeat --limit 2` 生成示例包。运行 `python tests/check.py` 逐格对照外部 24 × 24 斜纹、周期 1–8 的全部二进制线型、单梭冲突和 PDF 第 1/20/21 梭。用 Poppler 对原 PDF 两页实际栅格化并检查纸面，页一 20 个勾选框、页二一行。[命令输出](evidence/v1-cli.txt) · [重开验算](evidence/v1-check.txt) · [第二页栅格](evidence/pick-sheet-page-2.png)

纸单和电子记录可使用。仅双向重复会把真实布边也当成接缝，且回溯时仍要手动阅读不同段的行号。

## 独立审查

项目负责人已将 V1 交给批次负责人排独立评审。V2 的问题与复验以独立报告为准。

## V3 · 真实布边与单点来源

加入 `repeat-picks` 和 `repeat-ends`，让单向重复和实物边缘同时生效。加入 `--trace PICK END` 回到原始穿综、直接提综、踏盘及全部相关系结的具体值和行号，并显示当前正面纱线、综片和输入 SHA-256。用 `python tests/trace_and_edges.py` 检查同一跨梭段在四种边界下警报次数依次为 0、0、1、1。下开口多踏盘、缺项与显式 0、无界经端、越界查询和六种坏谱均经 CLI 验算。[四种边界实测](evidence/v3-check.txt) · [第 1 梭第 12 经端的实际查询](evidence/v3-crossing.json)

工作区未连接实物织机，实际纱线材质和张力仍需织样。CLI 可打印并提供原始记录，没有进行设备控制。
