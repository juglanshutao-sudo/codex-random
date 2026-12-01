# 步道里程桩

把巡线员记录的一条或多条 GPX 轨迹按米放桩。输出的 GPX 可在地图或手持机上叠加原轨迹和新航点，CSV 则把每个桩号对应到段里程、同轨总里程和原始观测点。适合为步道巡检、沿线拍照或图上里程标注准备清单。

![Stone Mountain 实测片段和间距 250 米的沿线桩位](evidence/stone-stations.png)

图中折返部分在空间上靠得很近，两次经过仍分别计入步道里程。该片段来自 HikeAlong，共 2,400 个连续实测点。球面沿线长 2,647.612852 米。250 米网格含起点至 2,500 米的 11 桩，加上段末点共 12 桩。[实测清单](evidence/stone-final/stations.csv) · [带桩 GPX](evidence/stone-final/stations.gpx) · [HikeAlong 来源与 CC BY 4.0 署名](examples/SOURCES.md)

## 运行

Python 3.10 或更新版本，核心命令只使用标准库。在本项目目录运行以下命令，每次指定一个新输出目录。

```sh
python trail_stations.py examples/stone-mountain.gpx --spacing 250 --out field-sheet
python trail_stations.py examples/gaps.gpx --spacing 100000 --mode cumulative --out split-sheet
python trail_stations.py examples/stone-mountain.gpx --spacing 250 --offset 125 --grid-only --out survey-shifted
```

第三个命令只留下 125、375、625 米等网格桩，样例里最后一桩在 2,625 米，共 11 桩。[偏移桩清单](evidence/offset-final/stations.csv)

| 选项 | 含义 |
|---|---|
| `--spacing` | 必填，单位米，最小 0.001。输入为有限数。 |
| `--mode segment` | 默认每个轨迹段重新从零起算网格。 |
| `--mode cumulative` | 在一条轨迹的全部段上延续网格；每条新轨迹重新归零。两段之间只继承里程数。 |
| `--offset` | 起算点至第一网格桩的距离，默认 0，须小于间隔。在 segment 模式下每段应用，在 cumulative 模式下每轨应用。 |
| `--grid-only` | 只生成网格桩，适用于定距观测采样。若轨迹太短而没有网格交点，CSV 仅保留表头，GPX 保留源轨迹。 |
| `--out` | 必填，新目录。程序备齐 GPX 和 CSV 再一次移入目的地。已有目录会报错。 |

**中断示例。** 解析样例第一段在赤道自东经 179° 向东跨越反经线，末点里程为 222,390.160467 米。第二段从东经 20° 重新开机；同轨累计模式下其起点也为 222,390.160467 米，下个十万米整桩在这段内 77,609.839533 米处。默认保留断点两侧可定位的端点，即使同轨里程相同也是两个不同的观测位置。[输入](examples/gaps.gpx) · [累计结果](evidence/gaps-final/stations.csv)

## 读取结果

`stations.gpx` 增加顶层 `wpt`；原有航点、轨迹段、轨迹点及原数据中的高程和时间随 GPX 一并写出。生成的航点名称与 CSV 的 `id` 对应，描述中含段内和同轨里程。重复处理已生成的 GPX 时，会保留旧桩并给重名新桩加 `~2`、`~3` 等后缀。新桩超出已有元数据 bounds 时会扩大边界。

| CSV 列 | 解释 |
|---|---|
| `id`, `track`, `segment` | 新桩名，原文件从 1 起的轨迹和段序号，空段仍占原序号。 |
| `segment_m`, `track_m` | 沿完整原折线累计的段内和同轨距离，单位米。 |
| `boundary`, `on_grid` | start、end、both 或空；1 表示同时落在所选网格上。网格与端点相遇时在该段只记一桩。 |
| `lat`, `lon` | 十进制度数，东为正，经度范围 [-180, 180)。 |
| `source_from`, `source_to`, `fraction` | 桩位所在原始段的点号（从 1 起，包括原重复点）和沿该短弧的比例；落在原顶点时，两点号相同且比例为零。 |

## 模型与边界

每两个相邻观测点间使用半径 6,371,008.8 米的球面短弧，以向量叉积和点积求角，以弧长定位。公里网格固定在同一条折线的累计距离上。GPS 漂移和折返均随观测记录进入测量；坡面真实步行距离取决于额外的高程与地形信息。这个实测样例若改用 WGS84 椭球逐边计算，全长为 2,646.451491 米，较当前模型少约 1.16 米。[独立 PROJ/GDAL 核对](evidence/reference.txt)

支持有 GPX 1.1 命名空间的 `trk/trkseg/trkpt` 输入。只有 route 或 waypoint 的文件会提示缺失轨迹。空段跳过；单点段和全重复段可产生一个两端合并的桩。遇到精确或数值上难以区分的对跖点（接近对跖位置约 6 微米内）时，程序给出原轨迹、段、边号，由制图员添加真实中间观测后重跑。单次导出至多 250,000 个新桩。新航点提供平面定位，海拔和时间留在原始观测中。

## 验证与研发记录

```sh
python -B -m unittest discover -s tests -v
python tests/probe_v0.py
# 可选：安装了 pyproj、GDAL Python 绑定时，用独立实现逐桩核对
/usr/bin/python3 tests/check_reference.py evidence/stone-final examples/stone-mountain.gpx
```

- **V0** 以反经线和高纬中点实验否定平面经纬度平均，记录了对跖线段的中点退化条件。[实验](tests/probe_v0.py) · [结果](evidence/v0.txt)
- **V1** 完成两种里程模式和成对导出，按实测轨迹和解析边界从 CLI 验证。[10 项入口测试](evidence/v1-tests.txt)
- **V2** 独立评审在重复采样中发现 15 个新桩号全部重名，并复现高纬新桩超出输入 bounds。修正后歧义为 0/15，北界从 70° 扩到 75.561990774°，两项均通过独立回测。[独立审查与复验](evidence/independent-review.md) · [回归](evidence/v2-tests.txt)
- **V3** 增加偏移、只取网格和源观测点回查；在同一公开片段上复算每个导出桩，默认 12 桩对独立球面正解的最大坐标差为 0.062 毫米。此数值衡量程序间一致性，现场 GPS 定位精度取决于采集。GDAL 重开导出文件，五份输入输出文件通过官方 GPX 1.1 XSD 检查。[15 项回归](evidence/v3-tests.txt) · [外部地理库](evidence/reference.txt) · [格式验证](evidence/schema.txt)

需求依据、参照对比和验收约定见[立项说明](DESIGN.md)。代码采用 [MIT 许可](LICENSE)，实测数据与衍生地理成果采用 [HikeAlong CC BY 4.0](examples/SOURCES.md)。
