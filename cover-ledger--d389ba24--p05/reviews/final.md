# P05 地类流转账 · 独立终验

**通过。** 初审 A05 的轴序错误已关闭。GDAL 的两种合法轴映射对同一地块给出了相同的面积，单期可见的像元也能按类追到原图。

评审者 `/root/check_b`，2026-12-02 UTC。旧版为初审 [A.md](A.md) 指定的 `11444a2274abc611b71e03772b61dcdacc522e62`，终验为 `61afe625692af72ea6b0cd543125c3253c0c5e91`。两版均以 `git archive` 从提交提取，在独立临时目录运行。下列命令从终验项目目录执行，D 为新建的临时输出根目录。系统 Python 3.13.5、GDAL 3.10.3。

## 初审反例

依照 A.md 的 GDAL 脚本创建 EPSG:4326 单像元 VRT。axis.vrt 的数据轴映射为 [1,2]，仿射参数为 (60,1,0,10,0,1)。trad.vrt 的映射为 [2,1]，参数为 (10,1,0,60,0,1)。两者均覆盖 60–61°N、10–11°E。另建 mismatch.vrt，使用 axis.vrt 的仿射参数与 trad.vrt 的轴映射。

```sh
/usr/bin/python3 cover.py "$D/axis.vrt" "$D/axis.vrt" "$D/axis"
/usr/bin/python3 cover.py "$D/trad.vrt" "$D/trad.vrt" "$D/trad"
cmp "$D/axis/transitions.csv" "$D/trad/transitions.csv"
/usr/bin/python3 cover.py "$D/axis.vrt" "$D/mismatch.vrt" "$D/bad"
```

旧版在首条命令输出 12,108,188,648.308094 m²。终验两种轴序均得到 6,123,140,878.7457075 m²，与初审按 WGS84 椭球计算的该纬带面积一致。两份 CSV 逐字节相同。混合两种映射返回 1，指出坐标参考系或尺寸不同，输出路径仍可使用。

## 新增分账与实际交付

```sh
/usr/bin/python3 cover.py "$D/a.tif" "$D/b.tif" "$D/disjoint" --tile 1
/usr/bin/python3 cover.py sample/2020.tif sample/2021.tif "$D/esa"
diff -rq evidence/worldcover "$D/esa"
sha256sum -c evidence/v3-sha256.txt
/usr/bin/python3 -B -m unittest -v
```

新建 EPSG:6933 的 3×2 栅格，像元面积 100 m²，NoData 为 −1。前期两行为 `[0,-1,2],[-1,2,-1]`，后期为 `[-1,3,-1],[3,-1,-1]`。以下为重新读回 unpaired.csv 的全部数据，每个见证均指向该类首个像元。

| 可见期 | 类 | 像元 | 面积 m² | 见证（行，列） |
| --- | ---: | ---: | ---: | --- |
| 前期 | 0 | 1 | 100 | (0,0) |
| 前期 | 2 | 2 | 200 | (0,2) |
| 后期 | 3 | 2 | 200 | (0,1) |

audit.json 对应前期独有 300 m²、后期独有 200 m²、均缺测 100 m²、共同有效 0 m²。真实 ESA 样本复得 12,288 个共同像元、2,537 处标签差异与 17 对转移。用 GDAL 重读原始数组，以 NumPy 对 17 对逐一计数和定位，均与输出相符。四份产物与 evidence/worldcover 完全一致。重复导出到相同路径返回 1。代码、测试与两期样本的四个交付哈希全部匹配，7 项测试通过。两期 WorldCover 使用不同分类算法，面积账记录地图标签差异，真实地表变化仍需独立资料判定。
