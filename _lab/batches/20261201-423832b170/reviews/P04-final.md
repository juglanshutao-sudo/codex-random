# P04 · 修正后的独立复验

复验人 /root，未参与 Coupon Observatory 实现。检出提交 `8851c7e3d63d0e2461c8100cc02c78478dee540b` 的项目目录单独运行。环境为 CPython 3.12.14、Linux x86_64。

运行 `python -B -m unittest -q`，9 项通过。运行 `python -B observatory.py study /tmp/root-review423-coupon` 后，用 `diff -qr` 与 evidence/reference 比较，四份产物无差异。分别执行 finite_risk.py 和 compare.py，将输出与 evidence/exact.csv、evidence/comparison.csv 用 cmp 核对，均一致。

对 Zipf、n=8、重复编号 7 执行 `observatory.py replay --family zipf11 --size 8 --rep 7 --symbols`。独立按表内 count=0 求概率和，得到 0.4722374024898537（浮点末位舍入），计数和为 8，可从交付的逐符号数据核算真值。重新审阅 V1 三份反馈，README 现在明确说明等概率法知道目录规模，给出误差单位、Good 公式、另外两篇文献的边界及单次抽样反例。两个新脚本将有限表占据二阶矩、配对模拟和误差联系起来，小目录的独立有序序列枚举测试通过。三项 V1 遗留问题在此版本关闭。结论仅覆盖相应概率表与采样设计。
