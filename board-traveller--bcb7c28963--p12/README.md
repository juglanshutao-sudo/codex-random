# Board Traveller · 复式桥牌成绩旅行表

俱乐部的记分员可在赛前保存排桌计划，赛后逐张录入成绩单。这个离线工具核对两份 CSV，列出每桌定约得失、同牌比赛分（MP）及南北、东西各自的整场名次。使用 Python 3.10 或以上版本，只需要标准库。示例是人为设计的一场三桌教学赛。

## 从九张成绩单到两张排名表

在本目录执行以下命令。

```sh
python3 traveller.py contract 2HX W 8 NONE
python3 traveller.py score examples/movement.csv examples/results.csv --out /tmp/club-a.json
python3 traveller.py score examples/movement.csv examples/one-unplayed.csv
```

第一条将 2♥ 加倍列成定约 120 分、无局成局奖 300 分及加倍奖 50 分。西家坐庄，庄方 +470 换算为南北 −470。第二条打印旅行表并写出含输入文件 SHA-256 的 JSON。第 1 副两桌南北各得 +420，一桌得 +50。两桌并列者各赢一桌、平另一桌，各得 1.5/2 MP，东西各得 0.5/2。全场南北 2 号以 4/6 居首，东西 2 号以 5/6 居首。第三条演示一桌明确未打，两方向汇总保留实得比赛分、所打牌号及可得分母，缺乏共同可比牌组时名次留空。

## 录入约定

- 排桌表每行的 `session,round,table,board` 唯一标识一处成绩位置。另填 `vul,ns,ew`。轮号、桌号、牌号为 1–999999 的十进制整数，写法无前导零。同一轮同一桌允许连续打多副牌，搭档与对手须一致。一对在一个场次内始终属于同一计分方向，南北 1 号和东西 1 号是两对人。编号区分大小写。
- 局况按牌套或赛事发牌记录填写 `NONE/NS/EW/BOTH`，同场同牌须一致。独立场次或不同牌组使用不同 session。两场都出现的「第 1 副」会在各自场次内计分。
- 成绩表每一计划位置填 `contract,declarer,tricks`。可用花色 C、D、H、S 或 NT，前缀 1–7，后缀 X、XX 表示加倍及再加倍。庄家填 N、E、S、W。墩数填庄方实际取得的 **总墩数 0–13**。全员不叫填 `PASS,,`，得原始分 0，参与比较。确认未打填 `NP,,`，原始分与 MP 均为空。漏录整行将报错。
- 输入用 UTF-8 CSV（接受 BOM），表头列顺序可变，字段名前后须准确。遇到重复、遗漏、计划外位置或无效成绩，CLI 向 stderr 报错并返回 2。有错时保留上次导出。成功后以同目录临时文件原子替换指定 JSON。请保留原始排桌表、成绩单和导出以供复核。

## 核算与适用范围

逐牌先将得分统一成南北视角，再累计严格低于本桌的数量及半数同分桌（剔除自身）。有 n 个实打结果时，该牌顶分为 n−1，东西 MP 等于顶分减南北 MP。单桌实打时仍展示原始分，两方 MP 留空。同一方向只有各对计入的牌号集合相同且非空时才排名。整场百分比是实得 MP 除以计入牌的顶分总和；排序比较精确分数，同分采用并列竞赛排名（1、1、3）。方向内所有人都未取得可比结果的牌可共同剔除，`excluded` 记录这些牌号。

JSON 每桌保留输入行号、座位、局况、总墩数、定约目标、庄方六项分解、南北原始分、其他桌的低/同/高计数、双向 MP 及顶分。输入散列可帮助辨认复算使用的文件。行号指 CSV 记录结束所在物理行。根据方向切换正负以及避免以含超墩的总分触发成局奖，是定约算法的两个易错点。同牌同分、不同场复用牌号以及误将未打当作全员不叫，会进一步改变整场排名。

目前覆盖固定计分方向、同牌同场比较的普通双人赛。不处理混合 Howell 排名、跨组汇总、换向轮、裁判调整分、Neuberg 换算、IMP 或正式上报。若赛事允许不同牌组的对取得正式名次，需要该赛事的换算规程。无法通过两张 CSV 验证牌套内实际发牌、双方签认或全份排桌计划的真实性；对场次、牌组及局况标记须由记分员负责。

## 参照与需求证据

下列来源均于 2026-12-02 在网页正文或 PDF 中实际查看。

|资料与查看位置|证据与本项目取舍|
|---|---|
|[ACBL《2017 Laws of Duplicate Bridge》](https://web2.acbl.org/documentlibrary/play/Laws-of-Duplicate-Bridge.pdf)，PDF 第 77、78A 条|核对成约、加倍额外得分、不同宕墩阶段及相同牌的比较单位。用 1/0.5/0 单位表示胜平负，仅实现普通 MP。|
|[ACBL《A to Z》](https://web2.acbl.org/documentlibrary/marketing/atoz.pdf#page=43)，PDF 查找 Traveling score slip|实际业务中旅行表跟随牌套，各桌填写赛果，赛后记分主任汇总 MP。将计划与实际成绩独立录入是本项目为发现漏录作出的工作流假设。|
|[Karen Walker 的七桌教学旅行表](https://www.kwbridge.com/dup.htm)，查看 Board 1 表格与 Tallying the final game scores|七桌顶分 6，南北 +450 得全顶，两个 +420 各得 4.5。双方向输出借鉴这种逐牌交叉核对方式；本例另设三桌和三轮。|
|[endplay 项目](https://github.com/dominicprice/endplay#readme)，查看 Contract.score 示例|将北家 4♥ 加倍无局正成 +590、有局正成 +790、有局宕五 −1400 当作公开对照向量。实现独立，不导入该项目或其双明手求解库。|

## 验证和演进

```sh
python3 -B tests/risk.py
python3 -B tests/acceptance.py
python3 -B traveller.py score examples/movement.csv examples/results.csv --out /tmp/club-a.json
cmp /tmp/club-a.json evidence/v1.json
```

- V0 针对定约分段与符号，按独立提供的 12 个手算向量核对庄家得分及南北方向，同时检查一个包含平分的 MP 例。实际输出见 [v0.txt](evidence/v0.txt)。本阶段尚无跨桌输入与整场排名。
- V1 加入排桌与成绩交叉校验、分场汇总、明细与安全导出。验收覆盖公开定约例、完整九桌次、跨场复用、并列、未打/单例、拒绝坏输入后原报告保留以及输入路径保护。输出见 [旅行表](evidence/v1-recap.txt) 和 [机器可读明细](evidence/v1.json)。不同牌号集合取得统一名次仍取决于赛事规程。
- V2 独立评审在归档中核对七桌单牌、两个 +420 平局以及改成非法 14 墩时原报告的完整性，未发现需修正的计分问题。评审提供的排桌、成绩保存在 `tests/seven/`，运行 `python3 -B tests/seven_tables.py` 可核对每桌原分、双方向 MP 与两张排名表。复跑结果见 [七桌回归记录](evidence/v2.txt)。本阶段未修改评分规则。
- V3 为记分主任加入更正复核，重用同一套排桌校验与评分逻辑。修订前后各进行一次全场计分，按场次及牌桌对齐。只改成绩单行序不会产生差异。即使定约改动恰好同分，也会记录那张单据。四项更正工作流验收见 [测试记录](evidence/v3-tests.txt)，原 V1 旅行表、JSON 均逐字节复验通过。

## 一桌改分会影响谁

ACBL 第 79C 条说明了对约定成绩的记录、计算错误进行更正的情形。赛事主任确认应登记的成绩后，另存一份完整的修订 CSV。是否接受更正以及时限由赛事方裁定。[ACBL 第 79 条](https://web2.acbl.org/documentlibrary/play/Laws-of-Duplicate-Bridge.pdf)

```sh
python3 -B traveller.py compare examples/movement.csv examples/results.csv examples/corrected.csv --out /tmp/club-a-changes.json
python3 -B tests/correction_workflow.py
```

示例把第 1 轮第 1 桌的南家 4♥ 从 10 墩更正为 9 墩。该桌南北原分从 +420 降至 −50，比赛分从 1.5 降至 0。第 3 轮第 2 桌仍为 +420，原本并列的对手现在落后，该桌从 1.5 升至 2。东西 1 号的全场总分由 3/6 增至 4.5/6，名次从第二升至第一。见[更正前后逐桌对照](evidence/v3-correction.txt)与[完整 JSON](evidence/v3-correction.json)。

每个变化的牌号下，`corrected slip` 标出直接更改的成绩单，`same-board comparison` 标出同牌受影响的其他桌。W/T/L 是该桌南北与其他南北结果比较的胜、平、负桌数。每对的汇总列出贡献改变的牌号、前后得分与名次。若其自身分数不动但被其他对赶上，记录名次变化；若改为未打导致可比较牌号集合不同，显示整场排名暂停的原因。没有实质变化时输出空的场次列表并保留两份成绩单的散列。更正对照只接受同一排桌表，适用于普通成绩录入复核。裁判调整分和排桌表修订仍须依赛事程序单独处理。

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
