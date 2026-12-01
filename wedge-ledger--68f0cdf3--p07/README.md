# 感光楔账本

用密度计读完一条黑白负片后，输入曝光阶梯和总光密度，即可查出达到指定净密度所需的对数曝光，计算两个密度端点间的平均梯度，并找回反常阶梯复测。图中的点保留原始测量位置，折线仅用于相邻阶梯间的插值。[打开 21 阶实测报告](evidence/delta100/report.md) · [看曲线](evidence/delta100/curve.svg)

## 用一条真实试片开始

在本项目目录运行。使用 Python 3.10+ 标准库，验证环境为 CPython 3.12.14。

```sh
python3 wedge.py analyze samples/delta100-6min.csv \
  --name 'Delta 100 · DD-X 1+4 · 6 min' --scale relative \
  --base 0.10 --base-source '原表 6 min 列最低读数估计' \
  --target 0 0.1 0.5 1.3 --gradient 0.1 0.8 --out my-strip
python3 wedge.py reopen my-strip/session.json
python3 wedge.py reopen my-strip/session.json --out regenerated
python3 -m unittest discover -s tests -v
```

目标净密度 0.1 的相对 logH 约为 0.9214。净密度 0 到达一个平台，可能落在 logH 0 至 0.30 之间。0.1 至 0.8 区间的平均梯度约为 0.5195。净密度 1.3 高于这条试片的实测上限 1.19，报告显示空值。[原始样本及用法](samples/SOURCE.md)

输出目录必须是新目录。Markdown 报告和 SVG 可以一起复制查看。JSON 账本包含原 CSV、SHA-256、曝光坐标系、底灰依据、查询参数及计算结果。即使移走原 CSV，`reopen` 也会根据保存的数据重新计算并与记录对照。重开第一版账本时先按原规则验算历史结果，再按第二版精度规则复算；重新导出时写入第二版格式。原始账本保留在原处。SHA-256 用于核对输入字节，未提供数字签名。

## 录入自己的试片

直接导入的 UTF-8 CSV 需要表头 `step,logH,density`，可带 BOM。阶梯标签和曝光坐标各自唯一，至少两阶，行序可逆。光密度为非负总透射光密度。负片未曝光、同批冲洗区域的读数填入 `--base`，测量位置写入 `--base-source`。每一行用 `D净 = D读数 − D片基加灰雾` 扣除底灰，保留低于底灰的负值供复测。试片的净密度范围由这批阶梯决定。

- 若已知试片接收的曝光量 H（lx·s），填入 log₁₀(H / 1 lx·s)，选择 `--scale lux-seconds`。
- 若只有阶梯间的已校准差值，选择一个零点后录入相对 logH，并用 `--scale relative`。若手头是透射阶梯片密度 Dw，可用下方的双表方式换算。单独的阶号没有曝光单位。
- 数值应为有限十进制数，绝对值至多 1000，最多 12 位有效小数位。输入错误返回 2 并指出错误；格式正确但目标超量程仍会生成有效诊断报告。

沿 logH 递增排序后逐段线性插值；每个目标返回所有连通交集。相邻线段共享同一阶梯只记一次，等值平台报告闭区间，曲线折回时可以出现多个独立解。梯度是指定净密度两端的 ΔD / ΔlogH，两个交点都唯一且区间没有回退时才报告数值。JSON 数值以十进制字符串保存。logH 默认显示最多 12 位小数；若四舍六入五成双的舍入会让本次不同交点、梯度端点或实测横坐标重合，程序自动增加小数位直到能区分。仪器分辨率仍由原始测量决定。

每次分析一条单色负片。实现假设相邻采样之间可以直线连接，稀疏阶梯无法提供趾肩内部的未采样细节。分析没有引入反转片下降曲线、跨批次拼接、显影时间推荐、平滑拟合、ISO 速度判定或仪器绝对校准。实测输入取自公开暗房记录，本项目未操作实体密度计。

## 手头有楔片校准表时

准备两列试片表 `step,density` 与两列楔校准表 `step,wedge_density`。阶梯名称必须一一对应，行序可不同。用 `--incident-logh` 提供无遮挡入射 logH₀。程序按名称配对并逐阶计算 logH₀ − Dw。请确保楔密度的测量光谱与曝光条件适配。绝对或相对标度由入射值的依据决定。

```sh
python3 wedge.py analyze samples/paired/film.csv --wedge samples/paired/reference.csv \
  --incident-logh 3 --scale relative --name 'Delta 100 · 等价坐标复核' \
  --base 0.10 --base-source '原表 6 min 列最低读数估计' \
  --target 0 0.1 0.5 1.3 --gradient 0.1 0.8 --out my-paired
python3 wedge.py reopen my-paired/session.json
```

报告逐阶列出 Dw、换算 logH 和读数；账本内嵌双表及各自的字节校验值，可独立重开。此示例的试片密度为真实读数，配对楔表由原相对坐标反推，仅演示换算。交错行序、非等距校准值、缺阶、余阶及重复阶经测试覆盖。[双表示例报告](evidence/paired/report.md) · [验证输出](evidence/paired-check.txt)

## 立项与证据

批次 `20261201-68f0cdf3`，项目与负责人 P07，实用工具，目录 `wedge-ledger--68f0cdf3--p07`。历史暗房曝光绘画以图像为创作对象。本项目处理测量表，验收对象是可复算的密度交点、梯度和可移交的试片账本。

公开操作记录把 31 阶密度、未曝光读数和曝光参考分开记录，再交给绘图工具。这里直接观察到的是实际测量与移交步骤。我们据此推断，把底灰来源、所有交点、异常阶号和原数据一起归档，能减少试片重查时的人工拼接。没有进行用户访谈或节时测量。[Dan Mc 的实测流程](https://danmc.net/posts/2025/h-d-curve-procedure/)

2026-12-01 实际查阅的三个参照如下。

| 参照与查看方式 | 借鉴到本项目的能力 | 仍有差距 |
|---|---|---|
| [film_tests](https://github.com/RafalLukawiecki/film_tests) README、原始 CSV | 相对曝光、以实测列做端到端、保留底灰假设 | 同一项目可处理多显影时间、样条及 CI |
| [BTZS Plotter 的试片解读](https://btzs.org/articles/howtoreadfilmtest.htm) 中对图与梯度端点的说明 | 把梯度端点的密度和曝光一起交给读者 | BTZS 可分析成组试片、印相及测光条件 |
| [Dan Mc 的 H–D 操作规程](https://danmc.net/posts/2025/h-d-curve-procedure/) 中测量、存档、计算段落 | 将片基加灰雾的依据与试片一起保存 | 已支持试片与校准楔双表，入射值仍需用户测量或选择相对零点 |

立项难点是识别平台和回退产生的非唯一解，以及把相对曝光与实测底灰的来源完整传递。V0 用已知直线和有平台、回退的反例验证；V1 验收为导入真实样本、生成曲线明细、查阈值、算区间梯度，移走输入后重开并逐字节比对三个再导出的文件。实现工具为 Python、标准库 unittest / decimal / csv / ElementTree、CLI 和公开网页资料。代码为项目原创，测试与证据在本目录；示例数据的来源、转换和许可证单独列出。[迭代与验证记录](evidence/iterations.md) · [样本授权](samples/SOURCE.md)
