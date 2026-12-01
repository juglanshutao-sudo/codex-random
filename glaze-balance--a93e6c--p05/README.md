# Glaze Balance

同一张釉方，换一批长石，究竟是哪种氧化物变了？Glaze Balance 读取带来源的原料分析和干粉克数，计算各原料提供的氧化物克数、摩尔数及统一分子式（UMF）。工作室可以把两批釉的差异连同灼失和质量差额交给下一位配料人员。

## 从一个真实换批问题开始

需要 Python 3.9 或以上版本，仅使用标准库。进入本目录运行：

```sh
python3 glaze.py examples/studio.json archive replacement
python3 glaze.py examples/studio.json archive replacement --trace
python3 glaze.py examples/studio.json archive replacement --json > comparison.json
```

两批示例均取 40 g 长石、30 g 硅石、20 g 白垩、10 g 高岭土，只更换 Custer 长石的分析单。长石数据取自 Ron Roy 收集的两件实际 XRF 样品（A 和 1），其余三项为 Glazy 教材组分。此组合便于单独研究批次差异。以这两组数据计算，K₂O 减少 0.664 g，SiO₂ 增加 1.520 g；熔剂总量从 0.264232 mol 降至 0.253829 mol。查看 `--trace` 可看到未换的 30 g 硅石也有 UMF 贡献差，因为两批用了各自的分母。[原料分析单](https://www.ronroy.net/analyses/custer-article-.pdf) · [教材成分](https://help.glazy.org/concepts/analyses) · [实际命令输出](evidence/compare.txt)

## 输入自己的批次

复制 [示例工作簿](examples/studio.json)，使用 UTF-8 JSON。每个原料 ID 建议包含供应商和批号。每条配方的值统一为**干粉克数**；按份数书写时，可先按每份 1 g 计算。凡参与的添加物均需作为单独原料列入。

```json
{
  "materials": {
    "calcite-model": {
      "source": "理想化教学算例；请用本批次分析替换",
      "basis": "dry",
      "loi_pct": 43.9,
      "oxides_pct": {"CaO": 56.1}
    }
  },
  "recipes_g": {"tile-01": {"calcite-model": 100}}
}
```

- `basis: dry` 表示氧化物质量百分比按入料的干粉计。上例中 100 g 原料贡献 56.1 g CaO，另有 43.9 g 灼失。
- `basis: ignited` 表示氧化物百分比按扣除 LOI 后的余量计。同一示例应填 `loi_pct: 43.9` 和 `oxides_pct: {"CaO": 100}`。分析中每项都乘以留存率 0.561。
- `loi_pct` 必填，确知无灼失时填 0。负 LOI、氧化增重、价态转化和未定量的痕量成分需在上游单独处理。输入省略的氧化物不会进入计算。
- 本工具接受 98% 至 102% 的分析闭合度，包含端点。这是工作簿校验约定。干粉基以氧化物加 LOI 核对；灼烧基只核对氧化物总量。原始百分数进入计算，未闭合的质量保留正负号。单项大于等于 0，非零百分数或称量最小为 1e-12，单次原料称量不超过 1e12 g。
- `--flux Na2O,K2O,CaO` 指定作为分母的氧化物；只有配方中实际含有的项贡献摩尔数。默认集合是 Li₂O、Na₂O、K₂O、MgO、CaO、SrO、BaO、ZnO，按相同集合比较。缺少全部所选熔剂、未知氧化物、缺失原料或重复 JSON 键会返回状态 2，并给出原因。
- 支持的其他氧化物有 Al₂O₃、B₂O₃、SiO₂、TiO₂、Fe₂O₃、FeO、P₂O₅、ZrO₂、MnO、CuO、CoO、SnO₂。JSON 符号用 ASCII 和普通数字。每个氧化物采用固定的近似摩尔质量（g/mol），JSON 中的 `g_per_mol` 和源码常量可复算结果。[摩尔质量参照](https://help.glazy.org/concepts/reference/molar-mass)

## 怎样核账

氧化物克数为原料克数乘以其干粉基质量分数。按氧化物加总后除以摩尔质量得到摩尔数，再除以所选熔剂的总摩尔数得到 UMF。所选熔剂的 UMF 合计为 1。`known_oxide_wt_pct` 的分母是已核算的氧化物总质量。灼失和分析残差分列在 `loi_g` 和 `residual_g`。残差等于入料质量减去这批原料贡献的已知氧化物质量与灼失。

`--json` 完整保留源文件 SHA-256、分母、氧化物计量、各原料的来源和贡献；`difference` 给出第二批减第一批。逐原料的 UMF 差用两批各自归一化的贡献相减，可加总回该氧化物的总差。输出报告限于名义配方化学。烧成结果、釉面适配与食品接触性能需要单独实测。

## 复现与依据

```sh
python3 evidence/probe.py
python3 -B -m unittest discover -s tests -v
python3 glaze.py examples/studio.json textbook --json
```

[V0 外部算例差值](evidence/v0.json) · [V1 教材算例完整账目](evidence/textbook.json) · [立项及三项参照](docs/charter.md) · [测试记录](evidence/tests.txt)

案例文件仅摘录并标明来源的数值和原创配方组合，没有附带外部原文或软件代码。出版社、作者及数据提供者保留各自作品的权利。

## 解读换批造成的 UMF 差

运行 `python3 glaze.py examples/studio.json archive replacement --trace`。两批中 SiO₂ 的 UMF 增加 0.26014，其中 +0.09770 来自每克干料中的 SiO₂ 摩尔数变化，+0.16244 来自熔剂归一化分母的变化。两项加总等于总差，把 A、B 两批交换会同时反号。等比例放大整份配方，两项仍均为零。

令 x 为每克干料的该氧化物摩尔数，y 为每克干料所含熔剂总摩尔数的倒数。两批都有 UMF = xy。分别取两批的算术平均，就有 ΔUMF = 平均(y) × Δx + 平均(x) × Δy。这个分解便于比较名义配方，各项是代数贡献，无法从中判断烧后外观。[最新换批账目](evidence/v3-comparison.txt) · [迭代与评审](docs/iterations.md)
