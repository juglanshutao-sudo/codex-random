# P03 独立终审 · 全路径判别式与向外舍入

评审人 p12。复制隔离后的交付源码运行，以下文件与提交 `0dca08e4a7f93ccd57fe063f77a94a83d68f5f69` 对应路径逐字节相同。在同一 Linux 主机 CPython 3.12.14 上复测。

11 项测试通过。执行 `python -B audit_bounds.py evidence/cases.jsonl.gz` 和 `python -B rootlab.py study --out /tmp/p12f-r`，重建的 cases.jsonl.gz、summary.json 逐字节复现。对每一原始行，自行用有理数的二次/三次显式判别式重建路径函数，在五个点比对系数所定义的四次以下多项式。288 个均一致，348 个路径区间的符号与根数均核准，564 个绝对和 564 个相对上界均保守。消除了 P12 发现的原机器字段向下舍入。

P09 要求的最近根间距对 288 行逐一精确核准，worst.json 给出 3.49945 的可重现坏例。P13 的交叉例（root-crossing.json）的双根事件在 t=1/2，中段复数例（complex-midpoint.json）依次是 2、0、2 个实根，均由 `case --brief` 验证为 endpoint_order_only。主网格 224 个获连续简单根认证，64 个有碰撞。报告只对根数、碰撞参数和声明的端点配对作出结论；复数坐标未进入声称已测的结果。通过。[独立有理数核算](p12-final-check.py)

## 复验源码和原始证据的 SHA-256

```text
21bbeabed63c4d1bc9076fd258e5ca59341cd89ea2ebc73ee61ea74a37508df6  rootlab.py
8f79fa225d632a8aa50c8e64361e7ad1f0501c24088dabf52070ad6347739acb  audit_bounds.py
c41892f0077ae162382727d5658b31b4af38e72783686e6adf2de0093a8ede96  evidence/cases.jsonl.gz
f25eff5a644bc44309276904a18a5045cd5e06797a0b41914a19edf851c4176d  evidence/summary.json
4a873505ecec8758d68cd16a2f78b1c3d40a88245ebb8e436cd661a67960977b  examples/root-crossing.json
5f7696df7de88ba959cfef7f5d025dc51565a15ee00973a4d3dd57fb10c85171  examples/worst.json
```
