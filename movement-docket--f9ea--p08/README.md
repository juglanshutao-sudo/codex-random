# 桥牌轮转稽核 · Movement Docket

赛事主任可以在发牌前核对桌卡，从通过稽核的移动表为每对牌手打印个人路线。发生错位时，输入原表与现场记录，找出最早改动的桌次、哪些牌手将再次遇到同一副牌、后续受影响的对手及遗漏的牌号。

## 直接运行

在本目录使用 Python 3.10 或以上版本，只需标准库。以下 CSV 与 JSON 可复制修改。公开 Howell 的第 5 轮由三桌共用 21–25 号牌，6 对牌手各打 25 副，正常退出 0。

```sh
python3 movement.py audit examples/howell.json examples/howell.csv
python3 movement.py cards examples/howell.json examples/howell.csv --pair 1
python3 movement.py cards examples/howell.json examples/howell.csv --pair 1 --format csv > pair-1.csv
python3 movement.py cards examples/howell.json examples/howell.csv > all-cards.txt
```

单对文本可直接打印。在支持换页符的文本打印流程中，整场输出每对独立起页。CSV 每行是一对牌手的一轮安排，含桌号、NS/EW、对手、牌号、实物副本、轮空状态及共用桌提示。纯终端离线使用。实物打印机未参与本次测试，已验证文本页边界与 CSV 回读。

```sh
python3 movement.py audit examples/half-howell.json examples/half-howell.csv
python3 movement.py audit examples/howell.json examples/misdeal.csv --format json > incident.json
python3 movement.py compare examples/ebu-relay.json examples/ebu-guide.csv examples/ebu-misplaced.csv
python3 -m unittest -v
```

第二条和第三条命令会返回 1。EBU 案例第 2 轮第 4 桌收到 16–18，原计划应为 13–15。4 对会在第 3 轮遇到 10 对，11 对会在第 6 轮遇到 8 对，这两桌都会再次分到 16–18。可直接查看[稽核原始输出](evidence/ebu-comparison.txt)与[一张实际路线卡](evidence/final-pair-1.txt)。

## 准备自己的移动表

CSV 须有表头 `round,table,ns,ew,boards,copy`，列序可变。UTF-8 可含 BOM。每个声明的桌子每轮一行，NS、EW 是唯一参赛对编号（Mitchell 中两个方向都从 1 起算时，可写 N1、E1）。牌号由正整数、含两端的区间和逗号组成，例如 `"1-3,7"`。牌组可以部分重叠，稽核按单副牌处理。保持标准 CSV 引号规则。实物副本名在一个 section 内标识同一套盒子。每对牌手按编号跨轮追踪，同一手牌在不同副本间仍算重打。

基本 JSON 配置与完整共用示例见 [howell.json](examples/howell.json)。轮次自 1 连续递增，每对、每桌都列入清单。默认每对都应接触 `boards` 中每一号牌一次。

| 可选字段 | 含义与填写 |
| --- | --- |
| `copies` | 副本名至所含牌号，例如 `{"main":"1-25","spare":"21-25"}`。严格校验桌卡与共用声明。为新赛事填写此项。旧格式缺省时，程序按 CSV 的自由标签识别副本，报告标明库存未经核实。|
| `relays` | 逐轮授权共用，例如 `{"round":5,"tables":["1","2","3"],"boards":"21-25","copy":"main"}`。仅表中实际共用的桌显示在卡片上。一条声明的桌号、局次、牌号和副本均参与核对。|
| `sitouts` | 示例如 `{"2":["3"]}`。在该轮对应半桌保留牌号、实物副本与实际坐席，将缺席方留空。该轮记轮空并列出跳过的牌。若漏写整桌/整对、轮空未经申报或申报的轮空未出现，分别诊断。|
| `targets` | 对号至预期牌号，例如 `{"N1":"1-12,16-18"}`。适用于缩短赛程或各对目标有别。核对实际出场牌号，已申报的轮空可解释目标中的缺牌。|
| `rematches` | 填需允许的对阵及**全部**允许相遇的轮次，例如 `[{"pairs":["N1","E1"],"rounds":[1,8]}]`。交换方向仍为同一对阵；额外轮次报错。授权重遇仍逐副检查重打。|

`audit` 输出各轮桌数、各对覆盖与带行号的诊断。`compare` 根据轮、桌把一份通过稽核的参考表与现场记录对齐。两行争用同一张桌时完整保留两条。完全合法的座向对调也会显示为变动。后续重打风险只根据严格更早的轮次报告。JSON 保留原表/记录的行号、变化字段、受影响对手和完整现场稽核。退出码 0 表示通过；1 表示排程有错或现场与参考有差；2 表示文件、声明、编号或参考表无法使用。有稽核错误时暂停出卡，修表后再导出。

## 使用范围与复现材料

核对单个 section 的双人赛轮转及整轮桌面分配。一条桌次只有一组对阵和一个实物副本，箭头转换按对应牌手实际打的 NS/EW 列录入。仅有计划表时，结论表示排程暴露。逐手实际出牌、共用桌的传牌先后、牌盒内容、轮内中途换人和比赛裁定均需现场记录。需跨 section 时分别处理，当前工具无法发现跨区实物冲突。

项目 20261201-f9ea0616-P08，类别 C，负责人 /root/p08，目录 movement-docket--f9ea--p08。项目首要难点是把同一轮的实物共用与同一对牌手的逻辑重打分开，并根据明确的参赛名册及例外解释漏桌、轮空与漏打。验收同时覆盖公开正确赛程、单轮篡改、有限牌组库存、实物副本、合法重遇和个人路线卡回读。

需求与样本的出处、参照差距和许可见[来源记录](docs/sources.md)。阶段验收、测试记录与运行指令见[迭代记录](docs/iterations.md)。开发使用 Python 标准库、公开资料检索和命令行测试。项目中的文本及 CSV 由作者整理，发布材料未包含第三方桌卡版面、文章全文或 PDF。
