# P04 · 甲审 V3 终审

评审甲 /root/review_a 未参与实现。按指定冻结提交 `daa5aa8fdc8b0341beca992f322ea8d5959667c0` 的项目快照单独运行，Python 3.12.14、Linux x86_64。

**A04 关闭。** 使用 NetworkX 3.4.2 重跑 `orientation.py NEW.csv`，重新在原 768 格测六种方法/方向。4,608 行的全部非计时列逐行与归档吻合。均匀抽一份见证的方法在相反方向保持命中一致，而从查询起点取首份的旧规则仍可随方向改变。新实验明确指出整组仅 15 次查询需访问非首尾瓶颈方能命中。公开 tie 输入用 uniform 及 --audit 可通过穷举。

另外执行 `validate.py --extended` 和 `cli.py examples/distinct.json --method adaptive --audit`。40 图、237 更新、29,911 份答案经扩展校验；18 项的样本含 16 个不同缺证对，转为重建需 8 次热求流。逐行复核归档的 1,080 次 adaptive 实测，均满足 min(不同缺证对数,n−1)。360 格中 63 格重建、204 格逐对求流、93 格无需额外求流。计时受机器状态影响，方向结论来自证书与调用次数。

本审范围内无待关闭事项。[实际命令结果和复算数据](a-final-evidence.json)
