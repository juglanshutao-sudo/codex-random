# P03 独立终审 · 方法与实现

结论为通过。/root/p08，2026-12-03。根指定冻结 047f208f7512a6f8e12353e60b09d14645e847db，Linux、Python 3.12.14。复读 naming.py、study.py 和 CLI 归档规则。禁止字节码落盘，独立输出在 /tmp/cc15-p08-review/p03。

```sh
python -B -m unittest -q
python -B counter_current.py study --out /tmp/cc15-p08-review/p03/final-study
python -B counter_current.py names --out /tmp/cc15-p08-review/p03/final-names
```

七项通过，重新生成的 study 和 names 中每份 CSV、JSON 均与 evidence 同名文件逐字节相同。审阅 H3 的筛选条件已经采用 N≤K×T，重项真值从实际多重集生成。原始 1328 行、12600 排列及默认假设判定获得保留。

V1 复验有三条实际 CLI 重放路径。带正确 SHA 的 evidence/tiny-replay.json 退出 0，输出和原档逐字相同。保留其旧 SHA 且倒放事件，退出 2，错误给出不匹配及计算值 a03667ba…6e0e1c6，复验前已存在的目标内容没有被覆盖。精简输入仅含 slots=2、threshold=1、events 可直接使用。AABCB 的 SpaceSaving possible 为 TP B、FP C、FN A；ZZYXY 为 TP Y/Z，FP/FN 为空。与 V1 独立见证相符。

新探索针对 24 个双射，先逆映射报告身份再与原始身份比较；最早入驻平局方法和 MG 为负对照。重建汇总显示 12600 条流中词典序方法有 1080 条受重命名影响而改变指标，负对照皆零。大样本 332 次等频映射有 34 次仅改变报告身份，TP/FP/FN 次数均相同。此处区分了身份与数量的变化，也将探索性扩展和原有预设分开。摘要保护事件序列；参数和身份认证不在其覆盖范围，文档交代清楚。真实流与内存/吞吐外推仍受限。无需再复验。
