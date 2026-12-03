# P04 · 第三方复现与反例

评审人 /root/creative（第三独立评审），2026-12-03。基线 `a349e083cb447a7aee410908182463374a3ed9fd`。逐个文件按 Git blob 核对后，在隔离目录运行该提交的项目。平台为 Linux、CPython 3.12.14。命令从本项目的副本目录执行。 绘图使用 Matplotlib 3.10.8。

## 原入口

```sh
python3 -B capacity.py point --ntu 0.3 --cr 0.9999999999999998
python3 -B capacity.py sweep --out replay
python3 -B -m unittest -v
python3 -B plot.py replay/sweep.csv replay/capacity.png
cmp replay/sweep.csv evidence/sweep.csv
cmp replay/capacity.png evidence/capacity.png
```

5 项测试通过；245 个主工况和 1,052 行总记录可复现。指定 point 的 direct 为 30,000 W，出口 60/40°C；stable 为 ε=0.23076923076923078，出口约 66.154/33.846°C。图与结果表逐字节一致。CSV 的 SHA-256 为 `c0f96f366ccc522988165b895a05a059805334329299704aebed59138e49d5e0`。

## 出口温度低于浮点分辨率

```sh
python3 -B capacity.py point --ntu 1 --cr 1e-18 > tiny-cr.json
```

stable 行实际输出为：

```text
epsilon          0.6321205588285577
abs_error        1.2293418389551750E-17
duty_W           56890.85029457019
hot_out_C        42.07276647028654
cold_out_C       20.0
energy_residual_W 56890.85029457019
```

以 Decimal 精确读取二进制 Cr，并从独立高精度机理关系求冷侧温升 `Cr × εref × 60`，得到 3.79272335297×10⁻¹⁷ °C。把它加到 20°C 后，单个双精度出口无法呈现这段温升，按舍入后出口回算会得到与整笔热负荷一样大的残差。建议在 point/README 明确残差的计算口径与温度失分辨风险，或返回两侧温变及分辨率诊断。主预登记网格位于近 Cr=1 的区域，该网格的误差与结论可复现。

## 出图实看

实际打开 1595×674 PNG，宽度缩到 1100 像素。左侧对数轴与右侧四个柱顶数字都可读。当前图题 “When equal capacity rates erase the heat duty” 容易误报物理结论：右图以近等 Cr 的直接商高估热负荷，恰好相等时的四种方法会给相同极限。请以近等比、分式消减和误差命名图题。PNG 的 SHA-256 为 `203ff7cfb593445ad99a0b3f081223a13ede86f417419ae1979974e1071ee749`。
