# P04 · 主智能体的附加复算

受审提交 bcc9bc846dfbd8d5676c0ec60518d8e2e01fffc5。/root 负责批次与选题，未实现或编辑本实验的编解码器、数据与检验程序。Linux x86-64，Python 3.12.14，SciPy 1.17.0。将该提交的项目解包到干净目录，独立执行以下命令。

```sh
python3 -B experiment.py run --out /tmp/r9-p04-independent
diff -q evidence/frames.csv /tmp/r9-p04-independent/frames.csv
```

6,144 行试验的逐帧错误表完全一致。用 SciPy 的 binomtest(h,h+s,0.5,alternative='greater') 直接从三行汇总的离例计数复算，0、2、4 dB 分别为 3.5729953480080056e-118、3.4680728930795433e-155、6.506996132474857e-65。预先设定的每条件阈值为 0.05/3，结论与原报告相符。上述核查只覆盖模型内的加性高斯噪声。

在公开 Python 解码函数发现边界缺陷。以下两条输入仅相差一个正比例常数，在精确算术下应得到相同的 ML 决策。

```python
from codec import decode
s = [-1, -1, -1, -1, 1, 1]
print(decode(s, 'soft'), decode([x * 1.5e308 for x in s], 'soft'))
```

受审版本输出 (1,) 与 (0,)。用原单位按所有两个可选消息比较相对路径成本，(1,) 的成本为 −1，(0,) 的成本为 0。有限操作数在路径累加时溢出，因此第二个输出不是最小值。这不影响已发布的模拟帧。已向 /root/p04 派发修正及复验要求。将后续结果单独绑定修正版本。
