# Loam Lottery · 河湾粮契

一个人的六季农场桌游。三块田共享天气，却各自记得前茬与地力。预报偏旱，究竟要满种小米，还是留一块豆田保证明年的土壤？收获之后，运走的每袋粮都意味着下一季少一袋种粮。作者 P14，批次 20261201-b7f31，项目目录 loam-lottery--b7f31--p14。

![开局时的农田、预报与粮账](evidence/v3-desktop.png)

## 开局

在项目目录运行以下命令，用现代浏览器打开 http://localhost:8014 。游戏不需安装依赖，不向外部服务请求资源。启动端口可自选。界面使用英文，首次打开时从天气种子 27 开始。

```sh
python3 -m http.server 8014 --bind 127.0.0.1
```

1. 看 **Dry / Mild / Wet** 三种天气的概率。天气表的 **Sacks** 为各天气下付完种粮、口粮后的余额。点 **Pin plan to compare** 固定现方案，再改一块田，**Change** 列显示三种实况下各差几袋。给 A、B、C 三块田各选一种作物，观察每块田和整季的产量范围。整季范围按同一种实际天气合算。
2. 按 **Sow & reveal weather** 播种。先扣种粮，再按实况收获、向村里供应当季口粮。付不起当季口粮即结束。
3. 滑动 **Ship to co-op** 决定交付数。余粮保留作下季种粮或备荒，仓容 16 袋，超出的部分腐损。按 **Close season** 确认。六季内累计交付至少 49 袋，最后保留至少 5 袋即胜。全交或全囤都可能让你错过目标。
4. **Harvest ledger** 逐季记录实发天气、三块田收成、库存与腐损。浏览器按源自动保留已确认的决定、尚未播种的草案和分粮滑块。**New game** 可指定原种子重打，也可随机换河谷。账本内的 **Download replay (.json)** 可保存自己的实际操作，用 node replay.mjs 文件名.json 重播并逐季对账。

前三块田分别承接豆、黑麦、小米，地力为 4、3、5。初始库存 10。村粮为 9、10、11、10、12、12。打开 **Field guide** 可查完整数值。

| 种植 | 旱／温和／湿 基础收成 | 种粮 | 地力变化 |
|---|---|---:|---:|
| Rye 黑麦 | 7 / 10 / 3 | 2 | −2 |
| Millet 小米 | 10 / 5 / 2 | 1 | −1 |
| Beans 豆 | 2 / 4 / 9 | 1 | +2 |
| Fallow 休耕 | 0 / 0 / 0 | 0 | +3 |

收成另加 floor((地力 − 3) / 2)。豆茬后种谷物再加 2。连作同一非休耕作物扣 3、再损失 1 地力。地力限制在 0–8，收成最低 0，休耕始终收 0。游戏系数为原创设计，无现实预测用途。

## 回放、验证与证据

Node.js 18+ 可执行回放与规则检查，本次环境 Node 24.22.3、Python 3.12、Chromium。回放文件包含整数种子及按季的三个作物键名和交付数量，已播种但尚未结账或遇到歉收则 shipped 为 null。见 [可重播胜局](demo.json)。

```sh
node replay.mjs demo.json
node verify.mjs
node compare.mjs
python browser_check.py
```

最后一条是开发者的浏览器测试，需 Python Playwright、Chromium，可用 python -m pip install playwright 及 python -m playwright install chromium 安装。截图模式为 python browser_check.py --screenshots；临时 HTTP 服务仅绑定回环随机端口。运行游戏本体只要本地静态服务器。

- [V0 原始配对数据](evidence/v0-paired.csv)。相同种子 1–100 各跑三种策略。看天轮作贪心 39 胜、30 次未达契约、31 次缺粮。忽略预报、按等权天气优化的轮作 79 胜、21 次未达契约。连作黑麦 100 次缺粮。三种策略均用同一规则留粮。负例说明靠单季预报和平均产量做选择容易让全村暴露在同一种天气风险中。此比较仅代表所实现的启发式策略和种子，未寻求最优解。
- [胜局逐季账本](evidence/v1-demo.txt)、[引擎检查](evidence/v1-engine.txt)、[实际浏览器试玩](evidence/v1-browser.txt)。种子 3 胜局交付 64、保留 5；同种子全休耕第二季断粮。规则检查额外覆盖 300 局逐季守恒、完全重放、终局双阈值与负余粮。
- [桌面](evidence/v1-desktop.png)、[手机宽度](evidence/v1-mobile.png)、[收获分粮](evidence/v1-allocation.png)。作者已看过桌面与窄屏图，盲审由批次评审独立完成。

## 参照与迭代

资料于 2026-12-01 逐项阅读。比较对象、方法与尚存差距如下。

| 实际阅读 | 直接可核对的能力 | 本作如何处理，仍缺什么 |
|---|---|---|
| [Hammurabi 的 BASIC 源码](https://raw.githubusercontent.com/coding-horror/basic-computer-games/main/43_Hammurabi/hammurabi.bas)，行号 410–530、860–900 | 口粮与种粮争用存粮，固定任期结束时评价，非法投入重新输入 | 本作有同一粮池、季末交付与库存双门槛。土地交易、人口迁移未建模。 |
| [SARE《轮作规划》步骤 22、表 5.8](https://www.sare.org/publications/crop-rotation-on-organic-farms/a-crop-rotation-planning-procedure/a-complete-step-by-step-rotation-planning-guide/) | 记录每块田历史，再衔接多季轮作，考虑立即复种的问题 | 三块田分别追踪前茬与地力，账本留存所有季节。作物家族与多年病害间隔被简化为一步前茬。 |
| [NWS/CPC 预报解读](https://www.weather.gov/afc/GuideToInterpretCPCProducts)，6–10 日展望示例 | 低、正常、高三类互斥预报，三者概率和为 100%，最大概率类别仍有不确定性 | 三类离散天气实际按展示权重抽取，一季三田共用结果。虚构河谷没有观测数据或气候校准。 |

| 版本 | 目标与实际变化 | 实测与缺口 |
|---|---|---|
| V0 | 实现种子气候、轮作、粮仓与有限季节引擎，用三种策略比较何时可赢 | 300 局原始记录表明轮作可以赢、黑麦连作会断粮。单季贪心易过押天气。缺少可玩界面。 |
| V1 | 新增原创田野绘图、三地块播种、天气揭晓、分仓、存档、新局、收成账本和 CLI 回放 | Chromium 实际完成六季胜局及第二季败局，保存恢复成功。限本浏览器本地存档，地块历史浏览和全计划跨天气比较仍可深化。[独立评审](../_lab/batches/20261201-b7f31/reviews/P14-p04.md)随后复现了嵌套数组绕过作物校验的问题。 |
| V2 | 根据独立评审核验播种、回放及存档草案的原始字符串类型；损坏的历史截断至最后一个有效季，非法草案单独重置 | 复现时第一块豆田错误地从 6 袋变为 11 袋，修复后嵌套数组在引擎与 CLI 均被拒绝。合法 V1 存档继续重放。见 [引擎回归](evidence/v2-engine.txt)。 |
| V3 | 仿照分类概率预报表达，把全村粮账实时按三种天气展开，支持固定与替换草案、显示与固定方案的差量。手机端先看预报再选作物。账本导出可重放的 JSON | 3,840 组计划实结与对应天气的预演完全相符；同种子改 A 地后，三类差量实测为 +4、−4、0。实玩导出再由独立 CLI 入口重现 64 袋胜局。浏览器仍只保存一个活动局，导出的文件可长期保留。 |

[最终引擎检查](evidence/v3-engine.txt) · [浏览器及恢复检查](evidence/v3-browser.txt) · [计划比较截图](evidence/v3-compare.png) · [手机截图](evidence/v3-mobile.png) · [分配截图](evidence/v3-allocation.png)

[视觉方案与验收设计](DESIGN.md)。代码、样例、程序化地形和本项目图形为原创；仅阅读和比较上述资料，没有复制其源码、图表或数据。

## 本批独立验收

已验证源码版本 [`c37aef5acd`](https://github.com/juglanshutao-sudo/codex-random/tree/c37aef5acd3baaf469fe6687b3b486eb28feff35/loam-lottery--b7f31--p14)。独立审查记录见 [P14-p04](../_lab/batches/20261201-b7f31/reviews/P14-p04.md)、[P14-root](../_lab/batches/20261201-b7f31/reviews/P14-root.md)。
