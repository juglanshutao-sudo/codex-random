# 独立审查交接

V1 的独立系统评审绑定提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5`。[评审原文](system-v1.md)

V3 作者已完成回归，等待主写者冻结提交并登记独立终验。复验入口如下。

```sh
python3 -B check_diagnostics.py
python3 -B verify.py
python3 -B check_score.py
python3 -B bench.py judge samples/initial.json 31 26 21 --json
python3 -B bench.py score samples/initial.json samples/chizhov-dan-gur.score
python3 -B bench.py score samples/ambiguous.json samples/ambiguous.score
```

倒数第三条应以 1 退出并定位第 2 段，最后一条应以 1 退出并给出两条各吃四子的完整路线。作者保留了[同输入修正前](../evidence/v2-before.txt)和[修正后](../evidence/v2-after.txt)的输出。
