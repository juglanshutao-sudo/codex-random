# 批次 20261201-003cd6c1 独立发布复跑

2026-12-02 UTC，复核人 `/root/release_check`。16 个项目均通过其交付入口的本地复跑。命令行项目从项目目录调用，三个网页按公布的本地端口打开并操作，两个印刷项目打开交付 PDF 并用新生成的 PDF 逐页核对。行为检查使用真实输入和文件；另在逐文件相同的临时副本执行完整脚本，容纳会写回截图或样例的测试。

环境为 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、Node v24.22.3、Chromium 156.0.8078.79。PDF 检查用 Poppler，印刷效果仅在电子页面验证，未打印、剪切或装订。浏览器实测取自本机 Chromium 的桌面和触控视口；未使用实体手机。

## 项目结果

| 项目 | 实际复跑与可复核的边界 | 终审 |
| --- | --- | --- |
| [P01 · Shocklane](../../../shocklane--003c--p01/README.md) | 重新生成 144 条终点记录、36 条首次更新记录、图和 60 个节律对照。N=100、200、400 时，每步分裂的误差倍率为 1.633、1.737、1.865，仅切首步则降至 1.082、1.057、1.048。 [交付样例](../../../shocklane--003c--p01/evidence/front.png) | [记录](reviews/P01-final.md) |
| [P02 · Windowbench](../../../windowbench--003c--p02/README.md) | 主研究、示例、相位/频移和带噪表与发布树逐字节相同。Hann、4 格、−30 dB 的弱音在 25 dB SNR 时 96/96 净通过，在 10 dB 时降至 26/96。 [交付样例](../../../windowbench--003c--p02/results/findings.svg) | [记录](reviews/P02-final.md) |
| [P03 · Torus Seeds](../../../torus-seeds--003c--p03/README.md) | 192 条主实验和 576 个空圆测量重现，含主图。高预算等成本时，局部算法相对全域基线的平均点数差在 k=4、16、30 时依次为 +1.9375、−1.6875、−2.2500。 [交付样例](../../../torus-seeds--003c--p03/results/comparison.png) | [记录](reviews/P03-final.md) |
| [P04 · Changeover](../../../changeover--003c--p04/README.md) | 桥接样例的精确收益 13，路径 A→B→C，密度贪心收益 7。主研究与平局扩展的文件均相同，144 例中有 11 例可借不同平局方案改善。 [交付样例](../../../changeover--003c--p04/examples/bridge.json) | [记录](reviews/P04-final.md) |
| [P05 · Binround](../../../binround--003c--p05/README.md) | CSV 与 JSON 按字节相同。LATHE 的 M8-NUT 可用数 −9，建议 2 箱共 48 个，预计高于目标 3 个。PUMP-1 最小订量造成了 3.5 m 余量。 [交付样例](../../../binround--003c--p05/examples/buy-sheet.csv) | [记录](reviews/P05-final.md) |
| [P06 · Specimen Radius](../../../specimen-radius--003c--p06/README.md) | 10 行练习的筛查、人工判读与四条馆藏记录的完整目录逐字节重现。人工结果 2 行已判读、6 行待处理。四条真实化石都因不确定度缺失而待核，0 条馆址匹配。 [交付样例](../../../specimen-radius--003c--p06/examples/worked/summary.json) | [记录](reviews/P06-final.md) |
| [P07 · Crate AIs](../../../crate-ais--003c--p07/README.md) | 收货单逐字节重现。完整托盘生成示范 JSON；混装输入退出 2，报告 AI 37 箱数冲突和 AI 00 托盘标识冲突，冲突值与来源跨度均和示例一致。 [交付样例](../../../crate-ais--003c--p07/examples/receipt.txt) | [记录](reviews/P07-final.md) |
| [P08 · Gesture Folio](../../../gesture-folio--003c--p08/README.md) | 本地样笔识别为 turn。公开数据用 144 笔训练、1,920 笔测试，原始评测及纠错回放 JSON 逐字节相同。已知类 780 正确、19 错误、161 待审；陌生类 960 待审。 [交付样例](../../../gesture-folio--003c--p08/evidence/uw-results.json) | [记录](reviews/P08-final.md) |
| [P09 · Last Shutter](../../../last-shutter--003c--p09/README.md) | 512 个状态、6,132 个局面/总数组合经基线核对。桌面、390 px 手机和 320 px 窗口均完成 35 分三局。两标签同步、延迟事件与 IndexedDB 回退均保留关闭记录。两个策略在 52 个局面/点数组合上存在严格分歧。 [交付样例](../../../last-shutter--003c--p09/index.html) | [记录](reviews/P09-final.md) |
| [P10 · Knot Reliquary](../../../knot-reliquary--003c--p10/README.md) | orchid 生成 4 条闭股、22 个交点、5 页 A4 画册。所有页与发布样张在 72 dpi 栅格化后逐字节相同；发行 PDF 的图像对象清单为空。2,403 个图通过拓扑核查，密集 6×32 场的三个续页入口与访问序列一致。 [交付样例](../../../knot-reliquary--003c--p10/examples/orchid/folio.pdf) | [记录](reviews/P10-final.md) |
| [P11 · Tunnel Folio](../../../tunnel-folio--003c--p11/README.md) | 4 层、2 条 96.99 mm 折架；三个视点各 0/21,594 漏景。A4 与 Letter 均输出 8 页，A4 逐页 72 dpi 栅格与发布稿一致。窄缝反例每个视点漏 1/29,990，严格检查退出 2。 [交付样例](../../../tunnel-folio--003c--p11/demo/print-kit.pdf) | [记录](reviews/P11-final.md) |
| [P12 · Nibble Ledger](../../../nibble-ledger--003c--p12/README.md) | 账页读写与编辑结果逐字节相同。故障样本准确定位两处坏字段、尾部短记录，退出 1。AWS 独立参考逐项同值共 535,680 项，复原 13,392,000 字节。 [交付样例](../../../nibble-ledger--003c--p12/examples/ledger.csv) | [记录](reviews/P12-final.md) |
| [P13 · Causal Post](../../../causal-post--003c--p13/README.md) | 完整演出日志与示例逐字节相同。全程 17 步，从第 10 步重启所得 7 条轨迹与完整运行后缀相同，最终 state、oracle 相同。4 次广播、12 次投递，三个节点的合法历史顺序各异。 [交付样例](../../../causal-post--003c--p13/examples/reunion.txt) | [记录](reviews/P13-final.md) |
| [P14 · Marble Parish](../../../marble-parish--003c--p14/README.md) | 真实页面玩完 6、8、10、12、14 跳的五关，完成手机触控和 320 px 困局恢复。B4 与开局同类，穷尽 1,152 局面仍不可达。22 孔导入在 60,000 次预算后有 2 条已确认开局和 1 条未定。浏览器生成单页 A4。 [交付样例](../../../marble-parish--003c--p14/index.html) | [记录](reviews/P14-final.md) |
| [P15 · Emberline](../../../emberline--003c--p15/README.md) | 电脑和手机实玩，3 次通关、1 次失败。Alder 无操作得 229 分失败，B5、C3 两次干预得 325 分获胜。替代历史的回放保持原存档字节一致。 [交付样例](../../../emberline--003c--p15/index.html) | [记录](reviews/P15-final.md) |
| [P16 · Heel Table](../../../heel-table--003c--p16/README.md) | 发布的偏载目录（图、曲线、平衡角等）逐字节重现。独立矩形解析基准 41 角的最大力臂误差 1.531×10⁻¹³ m。偏载算例 +7.574413° 有局部稳定点。模型限定为密封二维棱柱静水剖面。 [交付样例](../../../heel-table--003c--p16/demo/chine/plate.png) | [记录](reviews/P16-final.md) |

## 输入与版本核对

- P06 的 GBIF 摘录与保存的四条源记录逐字段核对，含记录号、经纬度、许可、缺失值在内共 4×13 个字段。TSV 的 SHA-256 为 `37f127aa1811e5e28d1173899943b957a43a134aed264a82b6ccc665af884df9`，新生成的摘要记载相同值。记录是便利样本，此检查验证字段转录及筛查流程。[来源与变换](../../../specimen-radius--003c--p06/examples/nhm-fossils/SOURCE.md)
- P08 用本地保留的华盛顿大学手势归档重建，SHA-256 为 `c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6`。训练者 02–07 与测试者 08–11 分离；复跑统计只适用于这些书写者、词表和阈值。[评测原始输出](../../../gesture-folio--003c--p08/evidence/uw-results.json)
- P12 检查两个 AWS 原始文件的文件长度与固定的上游 Git blob 指纹。OUTFILE 为 13,392,000 字节，blob 为 `b49d8eb7d8e3dfb0722f3e7d9de1666890e00a74`，SHA-256 为 `1432b85f5878e036e6bebb2e5361ea5f5c74038e5d65c10c6b2b156a08e92d9f`。ASCII 对照为 16,445,123 字节，blob 为 `46c5e7b8c69beeaac0cda45e550a2a22811cc720`，SHA-256 为 `78e29979ae6b77d949d59462c682b95bd9873af185ca3843672039be52965d6d`。实际比较 89,280 行×6 个数值字段，随后 `encode` 完整还原原始固定宽度记录。[核验程序](../../../nibble-ledger--003c--p12/verify_aws.py)
- P14 冻结前后的样式文件发生变化，因此在修订 `b39ecca4` 对应的完整副本重新执行数学、关卡、Chromium 和打印检查。最终生成的手机分支图与交付 PNG 的 SHA-256 均为 `c9d7e0a4f624608cf7083e8f47e75b5dcb8b219b4b0f90570f6ad480de8eab34`。[手机版分支图](../../../marble-parish--003c--p14/evidence/branches-mobile.png)
- 对 16 个项目按相对路径和 SHA-256 比较实际受测副本与冻结目录，逐一核对实现、依赖、示例、图、数据及阶段记录。最终集中补录的 README 和 project.json 另做入口和链接检查。分组命令 `python -B _lab/batches/20261201-003cd6c1/verify.py` 得到 16 个身份及负责人、4 个探索、6 个有需求依据的项目、7 类；全部样例、阶段与终审文件存在。[批次展示](README.md) · [验收脚本](verify.py)

## 重复本次检查

每组从对应项目目录运行，先执行以下环境设置，令 `D` 指向本组空的临时目录。用独立的临时项目副本运行 P15 浏览器脚本及 P14 关卡生成命令，以免刷新交付目录中的截图或题面。UW 和 AWS 路径是本次实用的缓存路径，其他机器可按项目 README 获取同一指纹的公开文件。

```sh
D=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MPLCONFIGDIR="$D/mpl" XDG_CACHE_HOME="$D/cache"
```

### P01 · Shocklane

```bash
python -B -m unittest -v
python -B solver.py
python -B study.py --out "$D/main"
diff -ru results "$D/main"
python -B plot_results.py --data "$D/main" --output "$D/front.png"
cmp evidence/front.png "$D/front.png"
python -B cadence.py --out "$D/cadence.csv"
cmp evidence/cadence.csv "$D/cadence.csv"
```

### P02 · Windowbench

```bash
python -B -m unittest -v
python -B windowbench.py run --out "$D/results"
python -B plot_results.py "$D/results"
python -B windowbench.py example --offset 0.25 --spacing 3 --level-db -12 --phase 90 --padding 16 --out "$D/results/example"
python -B windowbench.py sensitivity --out "$D/results/challenge"
python -B windowbench.py noise --out "$D/results/challenge"
diff -ru results "$D/results"
```

### P03 · Torus Seeds

```bash
python -B -m unittest -v
python -B experiment.py --output "$D/main"
diff -ru results "$D/main"
python -B covering.py --output "$D/cover"
diff -ru evidence/coverage "$D/cover"
```

### P04 · Changeover

```bash
python -B -m unittest -v
python -B changeover.py solve examples/bridge.json --trace
python -B changeover.py study "$D/results"
diff -ru evidence/results "$D/results"
python -B tie_study.py --out "$D/ties"
diff -ru evidence/ties "$D/ties"
```

### P05 · Binround

```bash
python -B -m unittest discover -s tests -v
python -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 > "$D/buy.csv"
cmp examples/buy-sheet.csv "$D/buy.csv"
python -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 --format json -o "$D/review.json"
cmp examples/audit.json "$D/review.json"
```

### P06 · Specimen Radius

```bash
python -B -m unittest discover -s tests -v
python -B screen.py examples/occurrence.txt examples/institutions.csv "$D/review" --radius-m 100
diff -ru examples/worked "$D/review"
python -B review.py apply "$D/review" examples/curator-sheet "$D/decision"
diff -ru examples/curator-result "$D/decision"
python -B screen.py examples/nhm-fossils/occurrence.tsv examples/institutions.csv "$D/fossils" --radius-m 100
diff -ru examples/nhm-fossils/screen "$D/fossils"
```

### P07 · Crate AIs

```bash
python -B -m unittest -v
python -B demo.py > "$D/receipt.txt"
cmp examples/receipt.txt "$D/receipt.txt"
python -B crate_ai.py pallet --year 2026 --require 02,37,10,15 < examples/pallet.json
python -B crate_ai.py pallet --year 2026 < examples/mixed-pallet.json  # 应返回 2
```

### P08 · Gesture Folio

```bash
python -B -m unittest -v
python -B folio.py predict examples/model.json examples/turn.json
python -B demo.py "$D/demo"
python -B evaluate.py /workspace/prep003/gesture-xml.zip > "$D/uw-results.json"
cmp evidence/uw-results.json "$D/uw-results.json"
python -B replay.py /workspace/prep003/gesture-xml.zip "$D/casebook" > "$D/uw-session.json"
cmp evidence/uw-session.json "$D/uw-session.json"
```

### P09 · Last Shutter

```bash
node tests/spike.cjs
python -B tests/model.py
node tests/campaign.cjs --example
python -B tests/browser.py
python -B tests/multitab.py
```

### P10 · Knot Reliquary

```bash
python -B check.py
python -B verify_export.py
python -B press.py make --seed orchid --out "$D/orchid" --pdf
pdfinfo "$D/orchid/folio.pdf"
pdfinfo examples/orchid/folio.pdf
pdfimages -list examples/orchid/folio.pdf
pdftoppm -r 72 -png examples/orchid/folio.pdf "$D/shipped"
pdftoppm -r 72 -png "$D/orchid/folio.pdf" "$D/rebuilt"
for p in "$D"/shipped-*.png; do cmp "$p" "${p/shipped-/rebuilt-}" || exit; done
```

### P11 · Tunnel Folio

```bash
python -B folio.py check examples/gull-point.json --strict
python -B folio.py build examples/gull-point.json --out "$D/a4"
python -B folio.py build examples/gull-point.json --paper Letter --out "$D/letter"
python -B verify.py
pdfinfo "$D/a4/print-kit.pdf"
pdfinfo "$D/letter/print-kit.pdf"
pdfinfo demo/print-kit.pdf
python -B folio.py check examples/sliver.json --strict  # 应返回 2
pdftoppm -r 72 -png demo/print-kit.pdf "$D/shipped"
pdftoppm -r 72 -png "$D/a4/print-kit.pdf" "$D/rebuilt"
for p in "$D"/shipped-*.png; do cmp "$p" "${p/shipped-/rebuilt-}" || exit; done
```

### P12 · Nibble Ledger

```bash
python -B -m unittest -v
python -B ledger.py decode examples/layout.json examples/ledger.bin "$D/ledger.csv"
cmp examples/ledger.csv "$D/ledger.csv"
python -B ledger.py encode examples/layout.json "$D/ledger.csv" "$D/restored.bin"
cmp examples/ledger.bin "$D/restored.bin"
python -B ledger.py encode examples/layout.json examples/edited.csv "$D/edited.bin"
cmp examples/edited.bin "$D/edited.bin"
python -B verify_aws.py /tmp/r003-systems/COBPACK.OUTFILE.txt /tmp/r003-systems/COBPACK.ASCII.txt
python -B ledger.py audit examples/layout.json examples/damaged.bin "$D/damage.jsonl"  # 应返回 1
cmp examples/damage.jsonl "$D/damage.jsonl"
```

### P13 · Causal Post

```bash
python -B -m unittest -v
python -B causal_post.py run examples/reunion.json > "$D/reunion.txt"
cmp examples/reunion.txt "$D/reunion.txt"
python -B causal_post.py run examples/reunion.json --json > "$D/whole.json"
python -B causal_post.py run examples/reunion.json --until 10 --snapshot "$D/checkpoint.json"
python -B causal_post.py resume "$D/checkpoint.json" examples/after-step10.json --json > "$D/resumed.json"
python - "$D/whole.json" "$D/resumed.json" <<'PYCODE'
import json, sys
from pathlib import Path
whole, resumed = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
assert whole["trace"][10:] == resumed["trace"]
assert (whole["state"], whole["oracle"]) == (resumed["state"], resumed["oracle"])
PYCODE
```

### P14 · Marble Parish

```bash
node evidence/spike.mjs
node verify.mjs
node examples/build-campaign.mjs
python -B evidence/browser.py --output "$D/browser"
pdfinfo "$D/browser/gatehouse-puzzle.pdf"
```

### P15 · Emberline

```bash
node evidence/spike.cjs
node evidence/rules.cjs
python -B evidence/browser.py
```

### P16 · Heel Table

```bash
python -B -m unittest discover -s tests -v
python -B baseline.py
python -B heel_table.py examples/chine.json --out "$D/offset"
diff -ru demo/chine "$D/offset"
python -B heel_table.py examples/chine.json --gravity 0 1.03 --focus 30 --out "$D/center"
python -B heel_table.py examples/rectangle.json --area 3.2 --sweep -20 20 1 --out "$D/box"
```

三项网页另外从原项目目录运行 `python -B -m http.server 8090 --bind 127.0.0.1`（P09）和 `python -B -m http.server 8000 --bind 127.0.0.1`（P14、P15 先后启动）。Chromium 打开根路径后，P09 合 8 再掷得 9；P14 从 C1 跳至 C3，刷新后仍为 6 珠；P15 在 B5 设防推进到第 2 回合，刷新后保留。完整浏览器测试另使用操作系统分配的本地端口。

## 导航与交付范围

本次检查了 85 份 Markdown 的 413 处本地相对路径，其中 411 处可直接在批次树解析；另核对了 16 份 project.json 中的样例、阶段与评审路径。批次独立工作树不含共享的 `_lab/catalog` 目录，因此批次展示与交付说明通往全库索引的路径需要在完整集成树中使用。复核时另在集成工作树打开了共享索引文件。本次检查未发布文件，远端默认分支指向以集成人后续填写的回执为准。[批次交付说明](delivery.md) · [发布回执](receipt.md)
