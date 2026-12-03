# P04 等容极限 · 独立最终复验

独立复验人 /root/creative，2026-12-03。冻结提交 `13228c6999a0ef9ee5d66637b69f4d839e1fdb68`。逐一核对 18 个 Git blob 后在隔离目录运行，环境为 Linux、CPython 3.12.14、Matplotlib 3.10.8。

## 初审温度分辨率反例

```sh
python3 -B capacity.py point --ntu 1 --cr 1e-18
```

stable 行给出冷侧温升 3.7927233529713464×10⁻¹⁷ K，符合初审以 Decimal 独立得到的数值。把它加到 20°C 后出口仍为 20.0°C，新增标志 cold_change_lost=true，热侧为 false。从舍入后的出口反算得到的残差仍为 56,890.85029457019 W，现在可由同一行输出与 README 的计算口径直接解释。该输入的有效度绝对误差为 1.23×10⁻¹⁷。

## 离散网格与最近邻点

```sh
python3 -B capacity.py sweep --out replay
python3 -B mesh.py --out replay/mesh.csv
python3 -B capacity.py point --ntu 0.3 --cr 0.9999999999999998
python3 -B capacity.py point --ntu 0.3 --cr 0.9999999999999999
python3 -B capacity.py point --ntu 0.3 --cr 1
python3 -B -m unittest -v
python3 -B plot.py replay/sweep.csv replay/capacity.png
```

7 项测试通过。逐字节对比重建的 sweep.csv、summary.json、mesh.csv 与 capacity.png，均与冻结提交内的版本相同。主网格 245 个工况的直接法最大绝对误差为 0.10256410256410255；18 个对照中为 0.23076923076923077。

另外用 math.nextafter(1,0) 取得最近浮点邻点并向 CLI 传入数值。从间隙 2⁻⁵² 到 2⁻⁵³ 再到精确相等，直接法热负荷为 30000、0、20769.23076923077 W。稳定法三个值均为 20769.23076923077 W。对 7 个工况逐一读回 16、64、256、1024 格的计算，共 28 行。最近邻点的四个网格解均为 0.23076923076923078。对 NTU=3、Cr=0.35，各档网格误差依次为 2.47444×10⁻⁴、1.54523×10⁻⁵、9.65716×10⁻⁷、6.03571×10⁻⁸。mesh.csv SHA-256 为 `d620f77e07511465e5f6bf2f7f5c598b38c5a95c31a45fd61c0ed32c387d678d`。

## 重建图

实际打开 1595×674 的重建 PNG，按 1050 像素宽检查。新图题明确指向“接近等热容率时的精度损失”。右图按间隙 2⁻⁵²、2⁻⁵³ 和 0 排列；中间的直接法 0.0 kW 可读，三根稳定法柱均标 20.8 kW，完全相等时两柱等高，与 CLI 一致。左图坐标及四种方法线图可读，图注区分 245 个主工况与 18 个控制工况。PNG SHA-256 为 `bfea5ad1f8465e378954b689eb0920982aa0ee0c2a470d0d340a65176fdd5781`。本轮初审的诊断解释和标题问题均已闭环。
