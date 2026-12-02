# P12 玑镂车床独立终验

**通过。** 实测关闭 A12 双输出发布缺陷。三张数码图可从矢量原版复刻，《两潮》的交汇线改善可见。/root/check_c 未参与实现。以 git archive 提取 `61afe625692af72ea6b0cd543125c3253c0c5e91`，使用 Linux、Python 3.12.14、Inkscape 1.4。

## 发布失败及恢复

在临时目录写入内容为 OLD-SVG 的旧文件，然后执行下列命令。第一次以退出码 2 报告目录不存在，旧文件逐字节保留。改为有效报告路径重试，得到 44 刀、19,349 段。SVG 和逐刀 JSON 均与交付样件逐字节相同。

```sh
D=$(mktemp -d)
printf 'OLD-SVG\n' > "$D/old.svg"
python -B lathe.py recipes/two-tides.json "$D/old.svg" --report "$D/no-dir/report.json"
cat "$D/old.svg"
python -B lathe.py recipes/two-tides.json "$D/old.svg" --report "$D/retry.json"
cmp "$D/old.svg" prints/two-tides.svg
cmp "$D/retry.json" evidence/two-tides.json
```

另在 publish 入口注入第二次替换抛出 PermissionError，分别准备有旧 SVG、无旧 SVG 两种情况，均预置旧报告。两次都恢复原有文件内容和目录项集合，未留下半份新版或暂存物。8/8 单测通过。此结论覆盖正常错误与可捕获的替换失败，进程被强杀或断电的恢复未验证。

## 实际图样与绘图仪版

逐张打开冻结版 PNG，再用 Inkscape 按 720 像素宽重新栅格化，三份 PNG 均字节相同。按非纸色包围盒测得《夜螺》四边余量（左、上、右、下）为 62、50、60、62 像素，三瓣留白外有多色网层。《种匣》为 41、47、41、47 像素，九个形样可辨。《两潮》的双轮仍相交，中央可透出纸色；余量为 13、40、4、26 像素，右边只余 1 毫米，对带不可打印边缘的设备需留意。纸上打样及实机节时未验证。

以初评对应提交 `11444a2274abc611b71e03772b61dcdacc522e62` 的 PNG 和冻结版用同一脚本测量。固定交叠区域的近纸色由 14.80% 升为 26.66%，深色由 73.02% 降为 59.96%。此处反映工艺图中的交叠疏密。

| 图样 | 刀数与线段 | 同色组抬笔毫米，原版 → 优化版 | 画线毫米 |
| --- | --- | --- | --- |
| 夜螺 | 61 / 23,936 | 27.8941 → 20.7329 | 33,184.1764 |
| 两潮 | 44 / 19,349 | 18.8284 → 15.8444 | 24,088.8703 |
| 种匣 | 90 / 18,793 | 18.4713 → 13.0615 | 14,335.9205 |

对每个配方运行下列流程，proof.py 逐圈核对循环移位后的 SVG 顶点。三件均返回 all_cyclic_paths_equal 为 true，画线长度保持一致。

```sh
for plate in nocturne two-tides seed-bank; do
  python -B lathe.py "recipes/$plate.json" "$D/pen-$plate.svg" --bare --pen-order
  python -B proof.py "prints/$plate.svg" "$D/pen-$plate.svg"
  inkscape "prints/$plate.svg" --export-filename="$D/$plate.png" --export-width=720
  cmp "$D/$plate.png" "prints/$plate.png"
done
python -B -m unittest -v
```
