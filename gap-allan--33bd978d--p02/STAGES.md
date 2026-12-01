# 开发与验证记录

| 阶段 | 具体工作与验证 |
| --- | --- |
| V0 | 远端登记 #82 确认后，先写常频、线性漂移、全部 256 个八门缺测掩码、首尾缺测等测试。初次运行因计算模块尚不存在而失败。实现重叠双窗口计算，3 项单测通过。 |
| V1 | 预注册问题与判据保存在 PREREGISTRATION.md。建立 3 类噪声、7 种信号与缺测组合、8 个平均时间、3 种处理、128 次配对重复的实测面板。旧版约简代码 allan.py 哈希 f76af021，产出 21504 行。交付可独立复算的原始表与固定种子。 |
| V2 | 独立评审发现，旧版跨全序列累积，位于数据缺口之前的孤立数值可把之后有效对的偏差放大 4.294 倍。实际复现单测失败后，改为先计算两个窗口对应位置的局部差，再在长度 m 的相邻块内组合前、后缀和，并按最大绝对差缩放均方根，避免微小频差平方下溢。7 项单测通过，全量重新运行。主差值仅在浮点末位变化，修正后的版本为 allan.py SHA-256 767d9fcf7fb3c6ad597bdc84e11d5509720f1674ae3c19af3f9e2d25f8503184。 |
| V3 | 将同一批参数下的条件误差再限制到三种方法共同有估计的轨迹，输出 matched.csv，使长平均时间的误差具有同一分母。自有记录审计器展示拼接后的实际物理跨度、真正观测项数和补出的对数。由最终证据重新绘出三联图，核对文字、图例、坐标、整记录可用率。完整复跑与公开 evidence/ 七个文件逐一比对，一致。 |

在项目根目录可重复最终检查。生成目录需使用新位置，以下路径仅作一次复算的示例。

```bash
python -m unittest -v
python experiment.py --out /tmp/gap-allan-reproduction
python matched.py /tmp/gap-allan-reproduction
python figure.py /tmp/gap-allan-reproduction
python audit.py /tmp/gap-allan-reproduction/example.csv --factors 1 16 64 > /tmp/gap-allan-reproduction/example_audit.csv
diff -rq evidence /tmp/gap-allan-reproduction
```

Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8 的 Linux CPU 环境下，最终压缩逐试次表 SHA-256 为 `603befe1df5beb38a5e127a954e0db44804181b50277fb170cff19756eb15915`。不同平台的数学库、字体及 PNG 渲染器可能影响末位或图片字节。跨平台核对时优先比较数值、样本数与结论。
