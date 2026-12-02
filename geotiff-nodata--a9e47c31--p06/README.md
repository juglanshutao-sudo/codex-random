# 拼幅溯源簿 · Seam Ledger

把具有相同分辨率的 ESRI ASCII 高程格网拼成一幅 DEM。输出中的每个有效像元都能查到采用了哪份测量，还能看到同一位置有几份有效观测。两份观测发生分歧时，可以在 CSV 中看到原值、像元中心坐标和最终选择。

## 运行一次拼接

在本目录使用 Python 3.10 或以上版本，主程序和校验器仅依赖标准库。第一条命令选择输入顺序在前的有效值，并把完整结果发布到新的目录。第二条命令重新读取成品，校验输出及原始输入。也可以直接查看已经生成的[示例结果](examples/first/)。

```sh
python3 -B seam.py --policy first -o my-mosaic examples/west.asc examples/east.asc
python3 -B verify.py my-mosaic examples/west.asc examples/east.asc
```

这个例子使用 Matplotlib Jacksboro Fault 地形样本的 16 行 × 24 列实测地形数据。两幅切片有四列重叠。为了检验异常处理，从两张切片各遮蔽一个观测，再将东片第 2 行、第 0 列的高度增加 7。坐标是此次裁剪的本地像元坐标，原点是西南角，像元边长为 1。原始高程值来自数据集，掩膜和差值由本项目加入。这里和输出 CSV 均从零计算行列，行号自北向南增加。[原始数据](https://github.com/matplotlib/matplotlib/blob/main/lib/matplotlib/mpl-data/sample_data/jacksboro_fault_dem.npz) · [裁剪脚本](examples/derive.py) · [数据许可证](examples/MATPLOTLIB-LICENSE.txt)

预期结果为 384 个有效像元，62 个有多份有效观测，1 个存在数值分歧。输出第 2 行、第 10 列的中心位于 (10.5, 13.5)，西片值为 418，东片值为 425。采用 first 后恢复了原裁剪的全部 384 个高程值。第 8 行、第 11 列由东片补足。[分歧记录](examples/first/conflicts.csv) · [GDAL 重开结果](evidence/reopen.json)

## 选择规则

| 参数 | 多个有效观测的处理 |
| --- | --- |
| `strict`，默认 | 相等时采用首个，发现数值分歧即返回退出码 2，并报告位置 |
| `first` / `last` | 按命令行输入顺序选择首个或最后一个有效观测 |
| `min` / `max` | 选择最低或最高有效观测，极值相同时采用首个 |

NoData 按各输入自己的头部解释，省略时使用 Esri 默认值 −9999。后输入的空值会跳过。无有效观测的像元在 DEM 中保持 NoData。若输出 NoData 恰好等于选中的有效高程，请改用其他值，例如 `--nodata=-32768`。默认 strict 会在本示例故意设置的冲突处停止，可以选用 first 重新运行。失败的运行会清理临时目录，现有成品目录受保护。

## 在 GIS 中检查成品

| 文件 | 用途 |
| --- | --- |
| dem.asc | 选定高程。用 GIS 打开或用作下一次拼接的输入。 |
| source.asc | 获选来源 ID 对应 manifest 中的顺序，从 1 开始，0 表示无来源。 |
| coverage.asc | 有效输入观测的数量。0 是有意义的计数，这个图层以 −1 声明 NoData。 |
| conflicts.csv | 每个存在分歧的位置一行。observations 列使用 JSON 保存来源编号和十进制字符串。 |
| manifest.json | 保存源文件名称、SHA-256、原点形式、单片位置、输出网格尺寸、策略、摘要及输出文件哈希。 |

三个图层具有相同的网格和范围。每个输入均携带字节相同的 `.prj` 时，三个图层都附上投影文件。部分缺少、相互不同或重复的投影文件会导致输入校验失败。所有投影都缺少时，清单记录坐标系未指定。用户需确认各输入的水平坐标系、垂直基准和高程单位。

```sh
python3 -B verify.py my-mosaic
gdalinfo my-mosaic/dem.asc
```

移动目录后仍可用 verify 校验四个输出文件。若有投影，还会校验三份投影文件。附上传入拼接命令的源文件时，会核对每个输入的顺序、内容及投影。清单用于检测相对已保存清单的变更；需要确认发布者身份时，应从可信渠道保存清单。

## 格式与规模

采用十进制精确比较，接受成对的中心或角点原点，输出统一使用左下角原点。输入像元必须是正方形且严格对齐，同一网格中的半像元位移会被识别。程序按头部列数读取空白分隔的数据，允许跨行折叠。每个输入同时占用一个文件句柄。计算按输出行进行，内存亦受最长输入文本行和重叠量影响。为避免误把远隔的瓦片铺成巨大矩形，默认限制 2000 万输出像元，可通过 `--max-cells` 更改。

ASCII 文本保留有效数值的十进制精度。高程、NoData 和边长最多 48 位有效数字，最高有效数字的位置不超过 10¹¹¹，最小有效小数位为 10⁻⁶⁴。原点单独支持到 10¹⁵⁰ 的数量级及 128 位小数，可保存由中心换算出的角点。GDAL 的 AAIGrid 驱动默认推断 Int32 或 Float32，大整数或高精度值应在读取时指定 `--config AAIGRID_DATATYPE Float64`。Float64 能表示的十进制有效位约为 15 至 17 位。工具的原生逐十进制值重开独立于 GIS 的像素类型。[GDAL 驱动选项](https://gdal.org/en/stable/drivers/raster/aaigrid.html)

## 复验与来源

```sh
python3 -B -m unittest -v
python3 -B evidence/origin_probe.py
python3 -B evidence/reopen.py
```

后两条命令需要 GDAL CLI，实测版本为 3.10.3。单位测试、示例拼接和 verify 均可离线运行。重新派生切片时需要 NumPy 和原始 NPZ 文件。原始 DEM 摘录遵循所附 Matplotlib 许可，示例目录中的脚本列出了全部修改。

- V0 在 GDAL 中独立比较中心原点与角点原点，并在编写拼接器前保存原始地形窗口的逐行哈希。[原点验证](evidence/v0.json) · [原始窗口校验值](evidence/terrain.json)
- V1 完成拼接、四种选值策略和严格检测，保存 GIS 图层及分歧审计。GDAL 重开后逐像元还原了原始窗口。[输入输出及需求依据](DESIGN.md) · [实际输出](examples/first/)
- V2 修复评审发现的宽数值重开问题。1e50 高程和半像元换算出的长角点数值均可精确重开。[独立审查](docs/review-p05.md)
- V3 将来源溯源延伸至保存后的完整性校验。改动任一高程文件、投影或原始输入都会在 verify 中报告对应文件，已有证据还可在未保留源瓦片时核对。[校验器](verify.py) · [测试记录](evidence/tests.txt)
