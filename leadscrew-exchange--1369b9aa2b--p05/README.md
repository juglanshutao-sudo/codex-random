# 车床挂轮选配台

手头少一只挂轮时，输入现有库存，从单级和双级复合传动中选出最接近目标的组合。工单保存齿数、所选方案、实际导程和指定长度上的累计误差，适合小型车床的螺距试算与交班。P05 由本批次项目负责人 p05 维护。

## 开始使用

要求 Python 3.10 或更高版本，无第三方依赖。在本目录运行以下命令。示例以 Grizzly G8688 手册的 13 TPI 行和该行使用的四件挂轮为输入，选择与原表对应的第二方案。

```sh
python3 gears.py plan examples/grizzly-13.json --pick 2 --save order.json
python3 gears.py show order.json
python3 gears.py csv order.json table.csv
```

[真实输出](evidence/grizzly-demo.txt) · [可重开的样例工单](examples/grizzly-order.json) · [导出表](examples/grizzly-table.csv)

复制 [工件样例](examples/metric-translation.json) 并修改齿数与件数。每种齿数占一行，`count` 表示实物数量。导程用 `mm`（每转毫米）或 `tpi`（每英寸牙数）表示，数值可以写成字符串，例如 `"1.25"`、`"5/4"`。检验长度以毫米计。使用 `--mode simple` 或 `--mode compound` 限定级数，`--limit 12` 改变候选个数。星号标识保存的方案。若库存无法组成选定级数，命令以状态码 2 返回，补录库存或改为 `all` 后可重试。

## 工单含义

主动 A→从动 B；双级时 B、C 同轴，C→D。实际导程等于丝杠导程乘 A/B，再乘可选的 C/D。两个齿数相同的实体在两处出现将分别消耗一件。同一组啮合对的两种级序分别显示在编号下，例如 2.1 与 2.2。若两级齿数一致，只显示一种。不同的配齿组合分别排名。

按绝对导程误差由小到大、一级优先、齿数字典序输出。正偏差表示按目标整段所需转数计算，实际行进距离更长。千分之几毫米的显示舍入可能隐藏小误差，工单和 CSV 保存精确分数，只有精确相等才标记匹配。重开和导出时按原输入复算每一行。可显式另存到已有路径以替换文件，单文件写入采用原子替换。

适用范围为单线螺纹、前置传动比为 1 的比值规划。可录入至多 24 种齿数，每种 1–10000 齿。模型只消耗决定比值的齿轮。简单传动若需惰轮须另备。可提供轴位和标准中心距记录；键槽、同轴齿轮侧向干涉、挂板上两轴的联动行程及惰轮布置仍须现场核对。未做实机装配或加工测试。

## 指定实际装法

`--pick 2 --layout 2` 选择第二个配齿组合的第二种级序，工单和 CSV 会记录唯一选定的安装次序。要复核级序调换后的安装方案和带轴位约束的搜索，可运行：

```sh
python3 gears.py plan examples/grizzly-13.json --pick 2 --layout 2 --save reversed.json
python3 gears.py show reversed.json
python3 gears.py csv reversed.json reversed.csv
python3 gears.py plan examples/shaft-window.json --mode compound --save window.json
```

[反向装配工单](examples/reversed-order.json) · [带约束的实际输出](evidence/v3-shaft.txt)

[挂架示例](examples/shaft-window.json)使用假设尺寸演示录入方法。A 为输入位，D 为输出位，B、C 位于同一中间轴。可在 `machine.slots` 为任意位置列出允许的齿数。若已知模数与可达中心距，同时填写 `module_mm` 和 `centers_mm`，后者按每对啮合位置填写毫米闭区间。双级使用 AB、CD；单级使用 A、D，只有直接啮合时才适用 AD 中心距。带惰轮的单级传动请省略 AD 窗口并另行核对惰轮。只筛选实际参与该级数的轴位，需要双级时选 `--mode compound`。

程序逐个装法筛选，再排名。实例只允许 A 位 60 齿，标准中心距窗口分别为 45、52.5 mm，首选的 13 TPI 装法便是 60→30 × 40→65。将第一个窗口改为 45.001–45.01 mm 后，这个装法将被排除。计算使用同模数、标准无变位外啮合直齿轮的名义中心距；单个窗口无法证明整套齿轮彼此无干涉。

## 需求与技术参照

2026-12-02 查阅了工作流程与机床手册，次日补查 KHK 的标准中心距公式。观察到的工作流程是查螺纹表、数现有挂轮、找替代组合。工具改善的是可复核的替代计算，实际节省的车间时间尚未测量。

- LittleMachineShop 的工作说明解释了主轴与丝杠比值决定牙距，并指向替换齿轮计算入口。本工具允许手录任意适用库存，机床专用挂架信息仍应查机床文档。[制造商说明](https://littlemachineshop.com/pages/change-gears)
- Grizzly G8688 手册图 25 的 13 TPI 行给出 40、65、60、30 齿。该已知解可独立复核计算，图 27 的机床位置图仅适用于该设备。[使用手册，第 28 张 PDF 页](https://cdn0.grizzly.com/manuals/g8688_m.pdf#page=28)
- A. S. Budden 为其 Sieg SC2 寻找替代挂轮时接受自定义库存，支持 1.5 mm 与 16 TPI 丝杠。本项目在分数工单中保留输入及符号误差，未复刻其机型覆盖范围。[CGTK 计算器及作者说明](https://www.cgtk.co.uk/metalwork/calculators/changegears/minilathe)

- KHK 直齿轮技术页的装配说明给出标准中心距 m(z₁+z₂)/2，并说明齿隙随中心距变化。计算器采用该名义尺寸与用户给出的可达窗口比对。[KHK 技术资料](https://khkgears.net/pdf/spur-tech.pdf#page=5)

## 复现与来源

```sh
python3 evidence/v0_probe.py
python3 -B -m unittest discover -s tests -v
```

[阶段证据](evidence/iterations.md)记录核心试验、完整流程及复核。源码和测试均为本项目独立编写，标准库随 Python 发布。制造商表中的齿数作为可核对的事实输入，未复制手册插图或第三方代码。项目自有代码按 MIT 许可提供，见 [LICENSE](LICENSE)。

[独立评审及修正记录](reviews/README.md)
