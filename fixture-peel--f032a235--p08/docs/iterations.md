# 自测与迭代

## V0 · 独立手算方向

风险是交换 S12 和 S21 后错误地通过自循环测试。加入两个人工测量矩阵、两侧夹具及完整的前/后向传输。运行 `python -B v0.py` 得到 [原始记录](../evidence/v0.txt)，两组最大误差为 1.11e-16、2.08e-18。手算点没有同时具备两个非零 DUT 反射，必须继续用复杂夹具验证。

## V1 · 回到 Touchstone 文件

新增三文件 CLI、逐频条件检查、重新级联、原子发布结果目录、部分成功状态和行级解析诊断。加入外部 scikit-rf 网络、非互易夹具和两端均有反射的 DUT。六波激励样本使初版 10/10 点暴露残差超限，首点为 0.00309；[当次质量表](../evidence/initial-complex-diagnostic/quality.csv)。按链方程修正从 T22 恢复 S12 的符号。相同输入修正后最大重建误差为 3.38e-16，最大 DUT 误差为 5.98e-16。

```sh
python -B v0.py
python -B -m unittest -v
python -B fixture_peel.py examples/hand/measured.s2p examples/hand/left.s2p examples/hand/right.s2p --left-outer 1 --right-outer 1 --out run-hand
```

[自测结果](../evidence/v1-tests.txt) 包含 7 组测试及其子例，覆盖格式、端口翻转、独立读取、新目录保护、噪声/坏值/错频/阻抗错误、条件数与零传输失败。只比较了独立生成的已知目标，未用台架作校准验证。下一步优先检验深陷波在良好夹具中能否通过其他表示恢复，以区分测量通道不可辨识和单一链坐标失效。
