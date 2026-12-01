# 第十格记分簿

为十瓶保龄的单人单局复核而写。记分员输入实际倒瓶数或纸面记号，可随时停下，核对已结格分、累计、未到的红利以及下一球的瓶架。赛后可更正指定格，再导出凭据。运行环境为 Linux 或 macOS 上的 Python 3.10+，仅依赖标准库；实测 Linux、CPython 3.12.14。

## 直接查看 150 分教学局

在本目录运行。第一条打开随附的 USBC 公开教学样例；第二条用临时文件逐步演示停赛、续记、纠错及导出。

```sh
python3 ledger.py show examples/usbc-150.json
sh examples/demo.sh
```

教学局为 `8- 5/ 35 81 71 X 9/ X X 8/6`，累计依次为 **8、21、29、38、46、66、86、114、134、150**。第十格首球 8 瓶结算第八格，第二球 / 结算第九格，第三球 6 使本格得 16 分。演示里再把第三格首球由 3 改为 4，第二格红利加 1，第三格自身加 1，改后全局 **152**。后半段的更正是本工具构造的练习。[USBC 原始教学局](https://bowl.com/keeping-score) · [逐命令实际输出](evidence/demo.txt)

## 记录自己的比赛

```sh
python3 ledger.py new lane.json
python3 ledger.py roll lane.json X 9/
python3 ledger.py roll lane.json 7
python3 ledger.py show lane.json
python3 ledger.py roll lane.json 2
python3 ledger.py fix lane.json 2 81
python3 ledger.py history lane.json
python3 ledger.py export lane.json > lane.tsv
```

- `roll` 每次可记一球或多球。数字是本球实际击倒的瓶数。单独参数 `10` 表示十瓶；第一球 1、第二球 0 写成 `1 0` 或 `1-`。也可逐格用紧凑记号，每个字符是一球。参数间空格只分词，机器按球架自动划格。
- `X` 全中，`/` 同架补中，`-` 或 `0` 零瓶。同架即使还有十瓶，清空也记作 `/`。若用连字符开头的紧凑记号，可在记号前加入独立参数 `--`，例如 `roll lane.json -- -- -/`。数字形式 `0 0 0 10` 与该示例等价。
- `fix` 指定格号并重输该格全部已投球。修改历史格须给齐该格。后续格保持原格号，符合规则的增减球数允许（例如把早期 `X` 改成 `81`）。最后一格可回退为尚未投完，随后按提示补录。若一批投球中任何一球违法，整批退回并向标准错误输出原因。
- 输出中 `·` 表示待结。红利来源 `9.1=10` 表示第九格第一球提供十瓶。空局显示下一球提示。TSV 导出截至当前有记录的格；空的格分及累计保留空单元格。
- 文件保存完整投球与更正事件，重开时重放并校验。新建会拒绝覆盖已有文件。修改在本机目录锁内执行，通过临时文件替换原记录。使用本地文件系统。导出重定向请另取文件名。

## 交班回看与改分预演

`history` 每行开头是成功写入的事件号。一次录入一批球算一个事件。用 `show --at N` 回看该事件刚完成时的记分卡，用 `export --at N` 导出同一时点的 TSV。0 表示空局；回看仍校验整份存档。已有 V1 格式文件可直接打开。

以下示例使用新的本地文件。先看红利归属、格分和累计差异，再用预演给出的事件号提交。若另一位记分员先行记录了投球或更正，提交会显示实际事件号并退出，此时重跑预演。

```sh
python3 ledger.py new desk.json
python3 ledger.py roll desk.json X X X X X X X X X X X X
python3 ledger.py preview desk.json 9 8/
python3 ledger.py fix desk.json 9 8/ --if-event 1
python3 ledger.py show desk.json --at 1
python3 ledger.py export desk.json --at 2 > corrected.tsv
```

预演把第九格从全中改为补中，第八格红利由「第九格第一球 10、第十格第一球 10」变为「第九格第一球 8、第九格第二球 2」。第七、八、九格各减 2、10、10 分，总分从 300 降至 278。第十格自身仍得 30 分。若把终格改回待补球，预演将终局显示为未完赛。运行 `sh examples/review.sh` 可复现本例、错误输入和两次历史回看。[真实改分记录](evidence/v2-v3-demo.txt) · [包含并发双端提交的测试结果](evidence/v3-tests.txt)

## 复核与范围

```sh
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
```

终格全中后再投两球；第一颗补球全中则再换架，否则继续同架。终格补中后只送一球，新架。开放格两球结束。已实际核对全部 241 个合法终格、连续全中/全补中、前缀停赛、原子写入与并发追加。[设计与三项实查参照](docs/brief.md) · [阶段记录](docs/iterations.md) · [测试输出](evidence/v1-tests.txt)

范围为常规十瓶原始分。设备、球员名单、让分、分瓶形状和赛事裁决由场馆处理；死球重投后仅录有效投球。本版本可用零瓶记录已核定的普通犯规分值。事件记录适于人工复核，本地 JSON 可由文件持有人编辑。源码、测试与演示脚本系本项目原创，教学投球数字来自 USBC；未再发布原网页图片或手册。源码使用 [MIT 许可](LICENSE)。

## 独立验收

复验源码为 `a96aa8e75184`，项目树为 `d4ed83714773`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P06/)。
