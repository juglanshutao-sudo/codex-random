# 泳池排道簿

[本版交付状态与独立复验记录](RELEASE.md)

为单项俱乐部泳赛编排出发单。竞赛秘书导入一张报名表，设定池道数、距离和最大可用组数，把报名次序、同分抽签与道次一起冻结。撤回选手时可保留原道，也可另外签发重排版。每一版都可离线重开，印出的每页都带项目、组次和版本指纹。

[查看 R04 修订与抽签依据](demo/revision/index.html) · [打开 26 人俱乐部初版](demo/index.html) · [分配追踪](demo/trace.csv) · [验收记录](evidence/rounds.md)

## 从报名到纸单

需要 Python 3.10+ 和支持硬链接的本地文件系统。CLI 与 HTML 导出只用标准库，无需登录。以下命令在项目目录执行，每次使用新的目标文件名或空闲目录名。

```sh
mkdir -p .work
python lane_draw.py freeze data/club.csv .work/round1.json \
  --session '澜湾俱乐部春季水上赛 · 上午场' --event '100 米自由泳公开组' \
  --distance 100 --lanes 6 --max-heats 5 --seed lanwan-26 --lots data/club-lots.json
python lane_draw.py export .work/round1.json .work/print1
python lane_draw.py scratch .work/round1.json .work/round2.json A25
python lane_draw.py export .work/round2.json .work/print2
python lane_draw.py reseed .work/round2.json .work/round3.json
python lane_draw.py export .work/round3.json .work/print3
```

在浏览器打开输出目录的 `index.html`，跳至组次、下载 CSV 或打印。浏览器禁止打开本地文件时，可在输出目录运行 `python -m http.server 8000 --bind 127.0.0.1`，访问 `http://127.0.0.1:8000`。只查看已附示例可在 `demo` 下运行相同命令。

- CSV 使用 UTF-8，表头为 `id,name,club,time`。ID 在本项内唯一，队名可空。时间示例为 `57.34`、`1:02.10`。空栏或 `NT` 指无有效报名成绩，零和超过两位小数报错并显示行号。单次文件须为相同泳姿、距离、性别/组别及池长，报名资格由编排员确认。
- 六、八道从 1 编号，十道从 0 编号。五、七、九道先排中央，再排左边、右边。距离接受 50、100、200、400、800、1500 米。可用名额由 `--max-heats` × 道数确定。超过容量会退回整单，秘书确认报名或增加正式授权组数后再导入。
- 同成绩先抽签，所有 NT 排最后且单独抽签。缺少官方签序时用 `--seed`、成绩和稳定 ID 的有序 JSON 字节算 SHA-256，按摘要排序。省略种子时使用系统随机种子，并把种子和实际签序一起保存。可导入如 `{"58.01":["A03","A02"]}` 的裁判签序；每个提供的时间值须为规范显示格式并列出全部组员。输入行号保留在追踪表中。
- 两组交替，三组及以上的短项循环最后三组，400/800/1500 米循环最后两组，较慢选手逐组填入较早组。同一组内由快到慢从中间向外分道。多组初排每组至少三人。若最早组只剩一两人，本实现将最快序列末端的名额留给首组使其达到三人，这是满足规则下限的本地借位约定。单组出单标记直接决赛；俱乐部自行核定可用道数与决赛场次。
- `scratch` 记录退赛且保留已发道次，变更表只列受影响人员。退赛后可少于三人。`reseed` 需要有新腾出的道位，重用原签序、按仍然参赛的人重算，生成新版本、前版 SHA-256 和道次差异。全部退赛仍可签发退赛版，重排空名单会报错。输出防覆盖。JSON 校验和用于发现意外损坏，不提供身份认证。
- 合成示例的 A25 在第 1 组第 4 道；退赛版原道保留并标“已退赛”。再主动重排，A23 从 2/1 移至 1/3，A24 从 1/3 移至 1/4。原始并列签序不变。追踪表的全场排名是该次实际编排时的排位。

## 追溯一次更改种子的补发

[已签发的 R01–R04 冻结文件](data/history) 保留同一组合成赛事的全部修订。R01 用报名 CSV 的实际字节和裁判签序文件生成摘要，登记裁判记录 L-02；R02 撤回 A23 并保留原道；R03 释放该位置。R04 记录改种子事由和前后种子，重新计算由种子产生的并列组，并保留 58.01 秒组的裁判签序。两名 NT 选手在第一组互换 2、4 道。展开修订版中的“签发依据与变更”可核对各组签序、实际道次修改，下载签位变化 CSV。[R04 成品](demo/revision/index.html) · [两人签位变化](demo/revision/lot-changes.csv)

```sh
python lane_draw.py audit data/history/r1.json data/history/r2.json data/history/r3.json data/history/r4.json \
  --entries data/club.csv --lots data/club-lots.json
python lane_draw.py redraw data/history/r3.json .work/new-r4.json \
  --seed lanwan-reissued --reason '俱乐部复核后采用补发种子'
python lane_draw.py export .work/new-r4.json .work/new-r4
```

每份文件重开时检查结构、参赛人、抽签和席位；`audit` 进一步检查 R01 至所给末版的每条父指纹、连续性、继承字段和变更明细。对初版所附报名、签序原件提供 `--entries`、`--lots` 时，还逐字节核对来源，再将重新解析的名单和裁判签序与账簿比对。空格、换行变化也会触发原件不一致。使用 `freeze --lots 文件 --lot-reference '签序记录号'` 登记一份记录，默认引用文件名。签序文件由赛事方提供；摘要证明与所给文件一致，签发人身份需依赛事自身流程确认。

早期格式仍可打开和续编。原始冻结件没有原件摘要，因此审计会明确报告早期系列无法核对原件。重排与改种子是不同操作：普通重排保留全部签序；明确改种子需要说明事由，且先将保留的退赛空位处理完。新种子也可能抽出同一结果，此时签发新版本，差异 CSV 只有表头。 

## 实例与复现

```sh
python verify/official.py
python verify/check.py
python verify/ledger_checks.py
python verify/render.py
```

前三项为离线标准库命令。最后一项为可选视觉验收，需要 Python Playwright、Chromium、Poppler 和回环网络，通过本地 HTTP 操作真实导出页。截图见 [桌面](evidence/desktop.png)、[小屏](evidence/mobile.png)、[打印首页](evidence/print.png)。测试环境为 Linux x86_64、Python 3.12.14、Chromium 156.0.8078.79。

真实案例为 2025 新加坡世锦赛女子 100 米自由泳预赛（第 23 项）。分别从 7 月 25 日 20:45 生成的报名表和 21:05 生成的出发单提取事实记录，报名 CSV 没有组号或道号。两表姓名/协会及成绩逐人核对，从 84 人算出 9 组，第 1 组 4 人。72 个唯一成绩对应的组与道全部相符。12 人无成绩，完整位置集合相符。公开材料未公布他们的签序，个别 NT 的席位无法独立重建。ID `S001` 等由提取程序分配。仅取姓名、协会、报名成绩及预计道位，省略出生日期。见 [报名事实](data/singapore.csv) 和 [出发单对照](data/official.csv)。

比赛规则用 `--rules WA-2025-06` 固定到当届版本，缺省为 `WA-2026-11`。两个版本在本工具实现的编排规律上相同。CLI 复算命令如下。

```sh
python lane_draw.py freeze data/singapore.csv .work/singapore.json \
  --event 'Event 23 · Women’s 100m Freestyle' --session 'Singapore 2025 · 31 July' \
  --distance 100 --lanes 10 --rules WA-2025-06 --seed 2025-check
python lane_draw.py export .work/singapore.json .work/singapore-print
```

## 三个参照与需求出处

于 2026-12-02 核对。工作流需求来自赛事软件操作指引及赛事公开实物，未进行秘书访谈或人群计时。

| 参照 | 实际查阅与追赶内容 | 已实现覆盖及范围 |
|---|---|---|
| World Aquatics 竞赛规程 | 2025 年版 Part Two 3.1.1–3.1.3，2026 年版 Part Two 3.1–3.2.5；同分、NT、两/三组循环、最少三人、十道编号 | 固定规则版本，测全道数和距离边界。产品面向单项俱乐部竞赛；特定赛会的分项报名资格、半决赛/决赛晋级、出发端通知由组织方另行处理。 [2025 规程](https://resources.fina.org/fina/document/2025/07/01/ed3110a4-2291-411d-8526-6f641bd9237a/Competition-Regulations_June-2025_Clean-updated-01.07.2025-.pdf#page=73) · [2026 规程](https://resources.fina.org/fina/document/2026/11/26/a63658dd-6078-4ef8-ab2a-2da081347f6b/_2026-11-26_World-Aquatics_CR.pdf#page=58) |
| HY-TEK Meet Manager 8 | 手册说明重新编排会再次随机分配同分人员，提出已打印后避免重编；给出八道中心次序 | 竞赛秘书原可人工维持纸单一致，现可重开冻结件、只撤回、复用签序重排并导出差异。实测同一冻结件两次导出的三个文件逐字节一致。HY-TEK 还支持手动移动、多轮和接力等赛会工作。 [Seeding Basics and Tips](https://hytek.active.com/user_guides_html/swmm8/seedingbasicsandtips.htm) |
| OMEGA 官方赛会文件 | 报名表 PDF 第 66–67 页与出发单三页。出发单把运动员、代表单位、报名时间、道位按组展示 | 独立提取双表后核验 84 人，并制作按道可打印版本。成品不提供官方原表的时间进度、纪录、完赛成绩或现场计时连接。 [报名表](https://www.omegatiming.com/File/0001190001FFFFFFFFFFFFFFFFFFFF20.pdf#page=66) · [出发单](https://www.omegatiming.com/File/00011900010201EC0101FFFFFFFFFF00.pdf) |

原始 PDF 可自行下载到 `.work/entries.pdf` 和 `.work/start.pdf`。核对 SHA-256 后，运行 `python verify/extract.py .work .work` 并比较所生成两个 CSV 与 `data/`。报名表 SHA-256 为 `6ff2a57fd7014e898c391e6d81cbef30c555fc5734b56dc957648c1c7b15da4a`，出发单为 `d58c79a5d721b83b8fe8a08b3714f7ed8b9e84340ebb1b1efac264da4ebc30e3`。上游规程、手册与 PDF 版权归发布方。仓内只含重新整理的事实字段及原创工具、合成俱乐部样例、输出和截图。原文、商标、字体与赛事图形未随工具分发。项目原创源码与合成样例采用 MIT 许可。
