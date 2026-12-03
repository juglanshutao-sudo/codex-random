# 阶段记录

## V0 · 指数与位移探针

目标为复核年龄窗与五岁取整的极端值。独立的 0–100 岁整数计数探针确证匀布指数 100、全取整指数 500、真实结构平移一年后窗口指数 0。原始两组逐岁向量保存在 evidence/v0/run.json。命令为 `python3 -B evidence/v0/probe.py`。当时尚无通用 CSV 输入、局部残差和分类；绑定代码与输出的摘要见 evidence/v0/SHA256SUMS。

## V1 · 双期实验与导入

实现可调双期模拟、配对反例、CSV 导入、相同评分支持上的两种残差距离、进出窗队列表及带真值的参数实验。README 中的核心命令从正常 CLI 入口运行。原始的 24 例分年龄数据与 48 条方法判断见 evidence/v1/experiment。两份示例包含可重开的观察表和合成人口真值。用 `python3 -B -m unittest -v` 通过 7 项检验，包含导出重开一致、重复行异常与各病例复算。见 evidence/v1/tests.txt。冻结内容见 evidence/v1/SHA256SUMS。尚待独立评审复核，本次只验证合成数据与本地标准库运行环境。

## V2 · 检查两期都有可追踪信号

独立方法评审（reviews/method-v1.md）指出，2010 年均匀人口在 2020 年单独增加 23 或 62 岁人数时，旧版分别给出队列或同龄匹配。修订使用首期锚点与较优次期匹配向量各自的信号门槛，并仅在这两向量上标定拟合误差。两例现均为 ambiguous / weak_first_wave_signal。evidence/v2/edge-23 与 edge-62 含复现 CSV、实际导出及三个 RMS。用 `python3 -B reviews/method-probe.py` 对照 before.txt 与 after.txt。1、2 年强信号仍分别判对，5 年重合仍弃判。用 `python3 -B reviews/literature-probe.py .` 重跑正常与相位反例。`python3 -B -m unittest -v` 共 8 项通过。evidence/v2/SHA256SUMS 绑定修订内容及输出，V1 文件摘要仍用于识别原冻结提交。观察人口的混合机制与噪声覆盖率仍待更宽实验。

## V3 · 固定判据检验覆盖、错判与尾数解释

根据 reviews/method-v1.md 与 literature-v1.md 的深化建议，在冻结 V2 判据之后，用新的参数组合、冲击位置与种子比较 792 个病例。加入 `grid` 命令、各层判读分母与十末位描述性频数。保存 69,696 条年龄计数以及 792 个逐例结论；原始计数保留真值、报告值、抽样观察值，21–64 岁足以重建完整评分窗口。单一机制 227/396 判读，已判读者错 3 例；混合过程无唯一正确标签。新增非 0/5 峰示例的 Whipple 正常、同龄对齐完全相同。运行 `python3 -B echo.py grid --out 新目录` 后逐文件比对发布副本。重新运行两份独立探针及 `python3 -B -m unittest -v`，共 10 项自动回归，包括从全部原始观察表重算 792 次判断。V3 证据在 evidence/v3，冻结摘要在其 SHA256SUMS。尚未在人口年鉴实测，固定格点的比例不外推至现实。
