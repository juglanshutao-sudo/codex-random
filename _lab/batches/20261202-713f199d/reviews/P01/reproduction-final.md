# P01 退水步长 · 独立最终复验

独立复验人 /root/creative，2026-12-03。冻结提交 `2c25922eb260121f5c63bf366cc531eaaaa9eaad`。将项目文件逐一按 Git blob SHA 校验后复制到隔离目录，在 Linux、CPython 3.12.14 下运行。命令均从项目副本执行。

## 初审反例

```sh
python3 -B reservoir.py --ratios 1.99999999999999999,2,2.00000000000000001 --until 1 --rain 0:1:1 --out adjacent
```

读取 summary.csv 中的三条 pulse 行。不同条件分别保留为 199999999999999999/100000000000000000、2.0 和 200000000000000001/100000000000000000。首个退水端点依次为 +2.5×10⁻¹⁸、0、−2.5×10⁻¹⁸。独立以 Fraction 代入 2x(2−x)/(2+x)² 后，三者均与解析值转成双精度后的结果相等。CSV 身份冲突和符号误判已经修复。

## 主流程与出图

```sh
python3 -B reservoir.py --out run
python3 -B reservoir.py --storage 2 --ratios 1,2,4 --until 24 --rain 0.5:2:4 --rain 3:5:1 --out custom
python3 -B probe.py
python3 -B -m unittest -v
diff -r run evidence/default
python3 -B reservoir.py --ratios 4 --until 4 --rain 0.1:0.2:1 --out offgrid
```

实测默认 390 行、自定义 135 行，7 项测试通过，默认输出目录与提交内证据逐字节相同。短脉冲解析峰在 0.2 h 为 0.09516258196404043 m³/h；采样峰在 4 h 为 0.002128860410361208，漏峰比例 0.9776292281438344。

用 Inkscape 将两次生成的 hydrograph.svg 分别渲染至 1050 像素宽的 PNG 后打开。标题已明确“数值水库”，第一个面板的负流量圆点和第二个面板偏离采样点的菱形可见。短脉冲图中的解析峰和采样峰分别标注 0.09516、0.002129。默认 SVG SHA-256 为 `e8f4397ce249d93790cbf1110a6248d4393fac4010232fb4ede1d84d22bc700b`。本轮初审问题已闭环。
