# P07 产品终评

2026-12-03 UTC，独立评审人 /root/review_practical。按 Git b0726defab1c04ebee88a45225553006b4fbb881 导出后在 Linux x86_64 重跑。本人未参与作品开发或修订。

**通过。** 四种图片标签边界都能供编辑识读。V3 用同一组选项标识对照两份修订，独立组合枚举逐条确认资格变化和得分变化。

Python 3.12.14 下，项目目录执行 `python3 -B weigh.py examples/press-check.xml --all`，逐项核对原 16 种作答。重新联网核对三份 1EdTech 样本的固定 SHA-256；单选 4 种、多选 64 种，另一个自定义规则按承诺拒绝。7 项原测试通过。图片有 alt、文字夹图、缺失 alt、单图空 alt 的四种输入均在文本和 JSON 中给出可读标签，16 行原始得分和作答完全相等。[主流程](final-run.txt) · [官方样本](final-official.jsonl)

运行 `python3 -B weigh.py examples/press-revised.xml --compare examples/press-check.xml --all --json`。独立用 Fraction 权重和组合集合计算两版全部得分，8 项不变，3 项改分，5 项不可再提交。把比较方向倒转，相同的 5 项重新可提交；将修改版选项顺序倒置，全部分数和证据不变。换不同题号退出 2。[独立复算脚本](final-check.py) · [复算输出](final-verification.txt)

复验命令为 `python3 -B reviews/product/final-check.py`。此结论覆盖文档声明的两个静态 QTI 2.1 模板与不变的选项标识符集合，未验证 LMS 实际导入后的表现。
