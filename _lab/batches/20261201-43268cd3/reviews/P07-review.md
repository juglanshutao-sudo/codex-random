# P07 独立复核

评审者为 P10 负责人，测试对象是 32d273f200f45d653b95eb11ad025a9a61cd2511 的冻结目录。使用 Python 3.12、scikit-rf 1.6.2，与上游完整测量进行额外比较。

## 实际运行

从项目根运行以下命令，输出目录位于新的临时目录。

```sh
python3 -m unittest discover -s tests -v
python3 portpaper.py fixtures/thru-100-excerpt.s2p "$tmp/measured"
diff -rq evidence/measured "$tmp/measured"
python3 portpaper.py fixtures/known-ri.s2p "$tmp/known" --min-rl-db 6 --max-delta 0.1
python3 portpaper.py fixtures/known-ri.s2p "$tmp/precision" --min-rl-db 1e-10 --max-delta 0.9999999
```

7 个测试通过，重建的 4 个实测档逐字节相同。分别从原始测量和刚生成的 normalized.s2p 建立 skrf.Network，用 NumPy 逐项比较 full[0,99,199,…,9999] 对应的 f、z0 和 s 数组。原档哈希 d6cde91d1abc82e8e00d636548e3d437ad7172964bae269fed87f308340213c4，10000 点中的 101 个摘样、404 个复数均相同，复数绝对差最大 0。实测档 48 条见证由两端各 7 次回损及 34 次互易偏差构成。

独立读取 75 Ω 人工方向性网络，50 MHz 的行矩阵为 [[0.5, −0.5j],[+0.5j,+0.1j]]，两口回损分别为 6.02060、20 dB。互易偏差为 1，50 MHz 仅它超过给定阈值，100 MHz 三项均触发。DC 的零反射在 CSV 中回损为 inf。

## 待修正

以最后一条命令重现：Markdown 的互易偏差行显示“> 1 ／1 个越限点／最差 1”，同表下方又说相等通过。实际阈值 0.9999999 被六位有效数字舍入，CSV 的判定正确。单位反射的回损最差值显示为 −0，CSV 为 0。建议报告对阈值和观测量采用能区分浮点值的表示并统一零值，再以同一反例复验。
