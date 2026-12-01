# P07 Reciprocal Log · 独立交付复核

复核人 workflows。冻结版本 `0954168b`，从 git archive 提取。检查 README、matching.py、reciprocal.py。Python 3.12.14、Linux。责任人 P07 产品维护者。

**结论：通过本轮验收。** 40 场从头生成的小赛次共 322 笔。逐行核对了状态、全部对端行号、每个带符号的分钟差及 X-QSO 标记。独立枚举与从磁盘读回的 CSV 全部一致。

**方法。** 使用随机数种子 619310。每场每站 3–5 条，分钟采样自 0–8，基准为 2024-10-26 23:58 UTC，涵盖跨日、重时、乱序和文件名内空格。两站为 DL1AAA/P 和 F2XYZ，用 14195 kHz、PH 模式、14 区、59 报告。首站第二笔用 X-QSO。交换 CLI 文件参数顺序，每场的容差依次循环 0–4 分钟。穷举每条左侧记录空缺、或与任一未使用且在窗口内的右侧记录连边；保留所有配对最多、总绝对时差最小的解。这与项目动态规划实现独立。

```sh
python3 -B reciprocal.py --format csv --minutes 2 'Club Bravo.log' 'Club Alpha.log' > review.csv
PYTHONDONTWRITEBYTECODE=1 python /tmp/workflows-07/check.py
```

每轮用 csv.DictReader 重开导出的文件；记录顺序和候选清单均按行回到源日志。结果为 67 no-reciprocal、141 ambiguous、106 confirmed、8 unpaired-competing，总计 322。不同站的同区同报告是刻意设置，使时间与重复发生时能独立评估配对。额外把一笔 SSB 比赛的模式改为 CW，程序在 Club Bravo.log 第 4 行诊断 unsupported frequency or mode for this contest，退出 2，stdout 为空。交付还附运行说明、原创例子和 MIT 许可。

英国 RSGB 的复核准则包含跨日志对照呼号、UTC 时间、交换数据的实际职责，已独立打开核对。工具按自己的公开目标函数核对小型练习赛。大规模赛事仲裁和正式判分超出本次复核，未计入已验证能力。[RSGB adjudication principles](https://www.rsgbcc.org/hf/information/Adjudication-Principles.shtml)

**真实日志交叉检查。** 对主办方公开的 2024 CQ WW CW 四份日志另作只读核验，命令为 `python3 -B reciprocal.py --format csv /tmp/a83f-qso/*.log`。临时 CSV 重开后共 14,281 条，其中 18 条 confirmed（9 次双向通联），14,263 条 no-submission。对全部 18 条已确认记录逐项核验：两侧互指原始行、发收站对称、分钟差互为相反数、双向交换值分别吻合，零项失败。汇总未保留原始通联、个人头部或日志。仅提交四站，所以这个样本不能估计整个赛事的确认率。
