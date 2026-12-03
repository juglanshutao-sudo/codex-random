# P15 独立系统终验

2026-12-03，评审人 `/root/system_audit`。产品版本 V3，批次 `20261202-bd335369`，冻结提交 `0466d197d9367e1cf9f3448a8fadcba36fda568f`。评审人负责独立 V1 与本次终验，未参与产品研发。环境为 Linux、CPython 3.12.14；以下命令从对应项目的隔离导出目录运行。

```sh
review_dir=$(mktemp -d)
git -C /workspace/random-lab archive 0466d197d9367e1cf9f3448a8fadcba36fda568f:longest-capture-bench--bd335369--p15 | tar -x -C "$review_dir"
cd "$review_dir"
```

**判定：通过。** V1 发现的合法前缀误标已经关闭。V3 从两份真实棋谱唯一补全吃子路线，可从前次存档继续；歧义、输入错误和预算耗尽均有可区分的结果。[V1 反例与操作](system-v1.md)

### 正式入口复验

- 在 `samples/initial.json` 上运行 `python3 -B bench.py judge samples/initial.json 31 26 --json`，退出 0。追加 21 后退出 1，原先错标的第一段已改为 `after_quiet_move` 第 2 段，三个前缀的合法完结数为 2、1、0。首段改为 31→25 时仍定位 `illegal_hop` 第 1 段。短吃、必须续吃、真正非法后续与飞王旧阻挡分别保留不同诊断。
- 实际核对 FMJD 教材印刷页 41 的第 3 题、第 7 题与项目两份样本。前者采用黑方 19×37 简记，后者为 1983 年 Chizhov–Dan-Gur 的白方 37×17。通过 `python3 -B bench.py score samples/initial.json samples/chizhov-dan-gur.score --json` 还原后者；第 19 个半回合由 37 经 28 到 17，吃 32、22。Jansen–Wesselink 的 18 个半回合重算后与既有手工录入的存档一致。[公开原谱](https://www.fmjd.org/downloads/Course/en/Exercise_3.pdf#page=42) · [FMJD 规则及记谱](https://www.fmjd.org/docs/Annex_1.pdf)
- 独立把 1983 年棋谱拆在第 9 个半回合后。前九手用 `python3 -B bench.py score samples/initial.json - --save first.r --json` 录入；后十一手以 `5...14–19` 开头，把连字符和捕吃符换作 en dash 和乘号，经 `python3 -B bench.py score first.r - --save rest.r --json` 继续。两段退出 0，终局与一次导入相同。新进程 `python3 -B bench.py replay rest.r --ply 19 --json` 复得同一完整路径和被吃格。
- 给上述后十一手末尾另附非法的 `11.44-44`，请求保存到新路径。返回 1，定位输入第 7 行、全局第 21 手、白方并保留 11 个已解读手；输出文件没有创建。在歧义题输入 `1.28×28`，程序列出两条完整的回环线路，返回 1，未保存。在标准开局录入 `31-26` 时设 `--limit 1`，返回 3、incomplete，并报告第 1 行、第 1 手。
- 运行 `python3 -B oracle.py`、`python3 -B verify.py`、`python3 -B check_diagnostics.py`、`python3 -B check_score.py`，全部通过。原独立二维走法对照仍复核 17,493 条线路。

### 残余范围

棋谱导入接受文档列明的数字记法，完整 PDN 的注释、变化与比赛元数据需先处理。本报告确认选录棋步与规则裁定，不推断历史和棋、棋钟或原始比赛现场状态。
