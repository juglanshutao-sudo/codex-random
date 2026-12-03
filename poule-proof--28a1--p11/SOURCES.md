# 规则、表型与样本

查阅日期为 2026-12-03。三份工作参照分别用于确认核对时机、纸表坐标与实例中的判胜方式。另以固定版本的组织规则确定排名口径。

| 参照 | 实际查到的材料 | 项目据此实现 | 保留的差距 |
|---|---|---|---|
| USA Fencing，2025-03-03 全国赛小组指南 | “Keep Track of Pool Results” 一段描述赛后拿自己的记录与裁判纸表比对。排名说明用六人组四胜和七人组四胜举例。 | 可选独立抄格，定位两边记录冲突；混合组示例用 15 场和 21 场产生不同的胜率分母。 | 当事人和裁判签字留在现场，工具无法核实签字或其意见。文章是工作流证据。 |
| USA Fencing，小组赛记分表，Rev 2024.01.14 | 实际打开官方表格，主表给出 1–8 号对手列、V、TS、TR、Ind 和 Pl。纸张下部列出各人数顺序及同队的特别顺序，另有附加赛小表。 | 用相同纸表座号生成行列，为每格保留另一边的对应得分。允许逐场记录次序异于座号。 | 本工具复核完赛数据，赛事编排、同队轮转和附加赛需使用相应官方表单。 |
| Alberta Fencing Association，裁判小组记分示例 | 第 1 页下半实填十场，第 2 页案例如 5–1 是 3 比 2，2–5 是优先权 3 比 3。第 1 页有每位选手的 V、得失分、分差及名次。 | 将十场数字和胜者转写为 CSV，另从上半交叉格横读 20 个格。逐人验证教材的五条汇总。 | 教材是公开教学算例，姓名替换为座号，并非实际赛事实录。 |
| FIE Organisation Rules，2025 年 12 月，o.73、o.74 | o.73 明列 V/M、HS−HR、HS。绝对相等需抽签，出线截止处另有资格规定。o.74 将未出场、中途退出、排除分开。 | 用整数分数比较胜率。三项相等输出共同区间。“有效场次少于应赛场次”会冻结全场排位。 | 各赛事采用的版本须个别确认；特殊状态、出线决定和最终抽签结果交由赛事处理。 |

1. [What Every Fencing Parent Should Know About … NAC Pools](https://www.usafencing.org/news/2025/march/3/what-every-fencing-parent-should-know-about-nac-pools)
2. [USA Fencing 表格目录](https://www.usafencing.org/scoresheets) · [2024 小组记分 PDF](https://assets.contentstack.io/v3/assets/blteb7d012fc7ebef7f/bltbcca5f3e5a5c1c28/678670eb936cf32e27d8cc4e/Pool_Scoresheet.pdf)
3. [Alberta Fencing Association 两页裁判示例](https://www.fencing.ab.ca/wp-content/uploads/2016/11/bout-sheet.pdf)
4. [FIE 组织规则 2025-12，o.73–74](https://static.fie.org/uploads/38/190670-Organisation%20rules%20ang.pdf#page=25)

## 输入来历

- `examples/alberta/` 只保存已转写的比分事实，ID 和显示名以原表座号重新编定；原图、签名和版式留在来源站点。
- `examples/mixed/` 与 `examples/ties/` 均为自行构造的测试赛果。前者按 ID 造出有相同胜场的两个不同大小小组。后者让两个三人组各自循环相克，每人一胜一负，组间只在得分总数上有别。
- `examples/errors/` 出自 Alberta 转写的有意改坏副本。reversed.csv 把首场的得分和胜者同时对调，missing.csv 删去首场，withdrawn.csv 把它替换为一条 DNF。原始参照与异常变体并列保存。

## 公开赛果对照

2025-03-28/29 男子佩剑世界杯 Gerevich–Kovács–Kárpáti，匈牙利击剑协会所发成绩文件第 12 页，第 13 小组。以座号替代姓名，保留矩阵的 42 个有效成绩格与七行官方汇总。比对每人 V/M（原件显示三位小数）、HS、ind.、组内名次。逐场 CSV 由已转写的矩阵生成，两者共用一个赛事来源。组合编号顺序不代表比赛发生的先后。[赛事结果原件](https://hunfencing.hu/sub/versenyinfo/pdf/2025/8867.pdf#page=12) · [比分与原件汇总的数值转写](examples/budapest-2025/published.csv) · [转写程序](examples/budapest-2025/transcribe.py)

公开赛果用来验证真实数据上的汇总与完全相等，Alberta 纸表用来检验时间结束与优先权，混合组用来单独控制胜率分母。三者都可离线重放。评审反例 one_touch.csv 只改首场败方 4 剑为 1 剑；two_bouts_paper.csv 则有意更动纸格中的两场比赛。后两份都是测试输入。
