# 投袋赛回合判分簿

给社区赛场的记分员。一部手机保留双方各四袋的最终判定。清板前双方一起核对原始分和抵消分，下一回合开投队自动显示在录入区。比分出现争议时，打开任一有效回合的凭据即可改判。改判前可以看到整场重算结果。

## 开场

用现代 Chromium 浏览器直接打开 [index.html](index.html)。网页、脚本和字体均在本机运行。若手机浏览器限制本地文件脚本，可把项目目录放在本地静态服务器，用手机访问同一局域网地址。桌面在项目目录执行以下命令后访问本机 8000 端口。

```sh
python3 -m http.server 8000
```

1. 在「比赛管理 → 队名与首投队」设置开投队和队名，默认橙队 A 开投。
2. 八袋全部落定后，依次点每队的「洞内」「板上」「无分」。每点一次登记一袋。被撞进洞的袋按洞内记录，裁判判为犯规的袋选无分。点已记的袋签可改位或撤去一袋。
3. 两队各满四袋后点「核对本回合」，读出袋位、抵消分、累计分和下一开投队。确认封存后清板。
4. 在「封存记录」点回合，复核八袋，必要时选「改判此回合」。确认改判会从第一回合重算。原开投权在平回合传递，首个完整回合达到或超过 21 分即完赛。提前结束时，终局之后的记录暂停；改判使比赛延长时，这些记录按原序恢复计分。
5. 在同一浏览器、同一地址重新打开可接续未完的袋位或改判草稿。换设备、换浏览器或清理浏览器数据前，在「比赛管理」导出 JSON。导入时会预览比赛并要求确认替换。浏览器不能保存时，页头会显示「仅临时保存」。

## 五回合示例与可核查输出

在「比赛管理 → 导入比赛备份」选择 [match.json](demo/match.json)。这是一场构造比赛，蓝队先投。第一回合 A 的洞、洞、板、无合计 7 分；B 四袋板上合计 4 分。双方抵消 4 分，A 加 3。第二回合同为 4 分，A 保有开投权。到第五回合累计 A 12、B 6。第六回合各有一袋待记。所有已封存回合的逐步结果见 [replay.json](demo/replay.json)。

[桌面实测](demo/screens/desktop.png) · [手机实测](demo/screens/phone.png)

## 凭据格式与命令行

备份含双方 `names`、`game`、新回合草稿 `draft` 和可空的改判草稿 `edit`。`game.format` 为 `board-cancel/1`，`first` 是 A 或 B。每条 `rounds` 保存 A 和 B 各四个终态，顺序对应记录时的袋签编号。`hole` 值 3，`board` 值 1，`zero` 值 0。实际比赛判定由现场记分员确定。导入支持最大 4 MiB、最多 10,000 个回合。Node.js 18+ 可直接读取 JSON 并重算。运行命令均以本项目目录为起点。

```sh
node -e 'const r=require("./scoring.js").replay(require("./demo/match.json").game);console.log(JSON.stringify(r,null,2))'
node tests/v0.cjs
node tests/score.cjs
python3 fixtures/round_truth.py | diff fixtures/rounds.csv -
node demo/make-example.cjs
```

浏览器测试需要 Python 3、Playwright 和 Chromium。已有 Chromium 可通过 CHROMIUM_PATH 指定其可执行文件；否则安装 Playwright 的 Chromium。

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/browser.py
```

## 规则参照与需求

2026-12-02 通过网页文本查阅以下具体规则。需求推断为现场可能需要在断网时解释改判后果；目前的依据是公开规则与模拟比赛操作，尚无赛事工作人员访谈。历史近邻 tenth-frame 追踪保龄球后续球的奖励分。本项目重算同回合的双方抵消和后续开投权。

| 参照 | 直接观察 | 判分簿对应能力 | 范围差异 |
|---|---|---|---|
| [ACO 官方规则 §3.5](https://americancornhole.com/rules/) | 袋位应在分数确定前保留，选手在回合结束时更新计分塔，有争议可请裁判 | 清板前展示八袋凭据，封存后可按回合核对 | 规则依赖现场裁判，本工具没有裁判认证与电子签名 |
| [ACA 比赛规则与计分实例](https://www.playcornhole.org/pages/rules) | 每队四袋，最终洞内 3、板上 1、无分 0。页面的 5 对 2 例得 3 分，4 对 4 得 0。完整回合达到或超过 21 即胜 | 每袋须有明确终态，展示抵消分和实得分，支持超过 21 的终局 | 该页面还介绍场地、设备并配有互动热点，本工具集中在比赛记分 |
| [ACA 完整规则，Pitching / Winning](https://www.playcornhole.org/blogs/play-cornhole/how-to-play-cornhole-the-official-rules-of-cornhole-american-cornhole-association) | 上一回合得分者先投；双方无得分时上一开投方保有开投权；被撞进洞也计洞内 | 开投权按回合传播，回溯修订可重新计算后续开投队和胜方 | 双打换边、判罚争议与投掷时限由现场处理 |

网页源码、数据生成器、示例和界面图形为本批自制，按 [MIT 许可](LICENSE) 提供。规则链接用于事实查核。两张图均为实际 Chromium 运行截屏。参见[阶段日志](JOURNAL.md)、[V0 输出](evidence/v0.txt)和[验证记录](evidence/author-tests.txt)。
