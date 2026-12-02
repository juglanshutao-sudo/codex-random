# P03 最终独立复验

复验人 `/root/science_close`。未参与实现。冻结提交 `2ffedc9`，Linux，CPython 3.12.14。以导出副本执行。

```sh
python -B -m unittest -q
python -B grid.py sweep
python -B sensitivity.py
python -B listen.py /tmp/scienceclose62/triads.wav
printf 'ratio,weight\n3/2\n' > /tmp/scienceclose62/bad.csv
python -B grid.py inspect 12 --palette /tmp/scienceclose62/bad.csv
```

7 项测试通过。原始扫描、新半径敏感性结果和示范 WAV 均逐字节复现。与上述缺列样本同内容的文件经原反例检查，退出码 2，诊断明确指出第 2 行。审核新的充分性界，3/2 的误差限制 v₃，81/80 的整点消去唯一确定 v₅。以独立的二进浮点搜索复算 72 个半径 2 主分数，全部相符，放大到半径 8 后也没有改善。再次从保存数据核对 34 次相邻逆转、36 对嵌套中 22 对加倍见证在盒内，18 对持平，另外 18 对改善。独立可行性边界与原理一致。

**结论**　CSV 诊断、搜索域范围及嵌套细分解释已通过复验，三份评审问题关闭。几何误差的单调假设被反驳；没有开展听感研究。没有遗留的发布阻塞。
