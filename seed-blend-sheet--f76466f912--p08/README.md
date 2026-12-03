# 净活种称量单 · Seed blend sheet

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P08/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

把一张复播配方和手头的种批转成仓库称量单。每个批号对应毛重与结存，每个物种对应目标 PLS、实际供给、欠量和超量。PLS 为按标签估算的净活种质量。

## 跑一次工单

在本目录使用 Python 3.9 或更高版本，无外部依赖。

```sh
python3 seed_sheet.py examples/paddock.json
python3 seed_sheet.py examples/paddock.json --json > audit.json
python3 seed_sheet.py examples/short.json
python3 -B -m unittest discover -s tests -v
```

第一个例子是自拟的两英亩工单，R-14 标签数值源于南达科他州公开萝卜例题。先称 M-07 预混 10 lb，供应萝卜 4.5、苜蓿 2.7 lb PLS。再称 R-14 共 5 lb，供应萝卜 3.552 lb PLS。目标 8 lb 的萝卜共得到 8.052 lb，苜蓿比目标多 0.3 lb。余量和明细见 [打印单](evidence/v3-weigh.txt) 和 [JSON 账本](evidence/v3-audit.json)。短料单保留可称不足一格的尾料 0.12 kg，萝卜欠 1.25 kg PLS。[查看短料单](evidence/v3-short.txt)

## 分清缺种还是秤分度限制

在 [秤格示例](examples/scale-check.json) 中，库存 1.12 kg、净活率 75%、目标 0.77 kg PLS。0.25 kg 分度最多称 1.00 kg，欠 0.02 kg PLS。剩下 0.12 kg 毛种含 0.09 kg PLS，足以补这个缺口。改用 0.01 kg 分度可称 1.03 kg，供给 0.7725 kg PLS。[原秤实算](evidence/v2-review-coarse.txt) · [细秤实算](evidence/v2-review-fine.txt)

每个批号同时给出总剩余毛重、其中不足下一格的尾料，以及两者对应的逐物种 PLS。每个欠量物种的 `scale_short_pls` 是如果能在各单种补料批任意细分称量，理论上可从尾料补回的欠量；余下的 `stock_short_pls` 是在现有固定预混指令下仍超出可供库存的欠量。两项之和等于 `short_pls`。固定批次余料仍属原批，修改该批固定称量需要重新出单。

## 对比合同计入政策

```sh
python3 seed_sheet.py examples/policy-trial.json --compare-policies
python3 seed_sheet.py examples/policy-trial.json --compare-policies --json > comparison.json
```

程序从同一份初始库存独立计算仅发芽、加硬实、加休眠、两者都加四种合同口径，每种均重新分配称量。打印结果列出该口径下的逐批毛重、库存结余和逐种盈欠；JSON 保留各场景的完整标签、贡献、原工单 SHA-256 和选用口径。在含两种成分的自拟工单中，包衣苜蓿补料引用 Bismarck 公开例题的净度与发芽、硬实指标。只计发芽欠 0.1832 lb PLS，计入硬实后称 10.85 lb 毛种可满足目标。四组是备选口径，所选合同在表中标出；退出码跟随该合同。[工单](examples/policy-trial.json) · [四组实算](evidence/v3-policy-trial.txt) · [完整比较账本](evidence/v3-policy-trial.json)

## 填自己的工单

复制 [示例 JSON](examples/paddock.json)。种名区分大小写，目标和标签请用同一个标识。每项数值可写整数或普通十进制字符串，最多十位整数、六位小数。输入 JSON 与标签原件一并保管，输出中的 SHA-256 可核对原工单。

| 字段 | 填写方法 |
|---|---|
| job、mass_unit、area_unit、area、scale_step | 工单名、整单质量单位 kg/lb、面积单位 ha/ac、正面积、正秤分度。所有质量使用同一个单位。 |
| credit.hard、credit.dormant | 按合同分别填 true 或 false；发芽种子总计入。 |
| targets | 每种选 pls_total（全区目标 PLS 质量）或 pls_per_area（每单位面积 PLS 质量）。后者乘本单面积。 |
| lots[].id、tag | 唯一批号和可查证的标签出处，如袋号和试验日期。 |
| stock_bulk、mode、draw_bulk | 均以去掉袋重的毛种质量计。fixed 要填指定称量，必须在库存内、落在秤格上；topup 只收单种标签，不填称重。 |
| purity_basis | 必填 whole_lot_bulk；每个 pure seed 百分数都以含包衣等惰性成分的整批净袋内重量为分母。 |
| components | 逐物种填 species、purity_pct（0–100）、germ_pct、hard_pct、dormant_pct。后三项是该物种纯种子中的互斥比例。标签只给总活性时，先取得明细再选合同口径；无该类别填 0。 |

先处理全部 fixed，再按输入顺序用 topup 补各物种欠量。每格 PLS 等于秤分度 × 净度 × 合同认可活性（两百分数均先除 100）。所需整格数向上取整，可用库存格数向下取整，取较小者。固定批次可带来超目标或计划外成分，单独列入物种余额。此法给出指定顺序的称量单，采购成本和多预混最优组合由使用方另行决策。输出是一次计划快照，仓库应按实际称料登记。

退出码 0 表示所有目标均已满足（仍可能超量），3 表示成功出表且有欠量，2 表示输入无法出表。字段缺漏、多余、重复键、百分数矛盾、库存超限等在标准错误指出。批号及输入位置和各项标签原值见 --json。

[立项、参照与验收](BRIEF.md) · [阶段记录](STAGES.md)
