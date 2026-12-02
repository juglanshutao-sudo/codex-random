# A 独立评审 · 玑镂车床

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

先收到比较构图、微线可辨性、纸边的体验目标。仅以 view_image 逐一打开 prints/nocturne.png、prints/seed-bank.png 和 prints/two-tides.png，先将所见发回主控，之后才读项目说明、配方和源码。未获知作者自评。

| 作品 | 盲看所见 | 后测四边留白，像素（左、上、右、下） |
|---|---|---|
| 夜螺 | 三层的转折相互呼应，中心三瓣留负形，外双圈界定版心。薄荷色交叠处形成细网，近外缘弧束仍可循线。 | 62、50、60、62 |
| 两潮 | 两个偏心轮在横幅中相交，有双重中心。深蓝束收窄成近实色，中间红蓝叠压最容易丢失单线，右边较紧。 | 42、39、30、31 |
| 种匣 | 九枚由三瓣到多瓣的图形形成可比较的方阵，开口处单线最容易数清。中排中央和右格的距离较紧。 | 41、47、41、47 |

四边数值是将各 PNG 与左上角纯纸色作 RGB 差值后取非纸色的最小包围盒。三件均无切边。本轮建议负责人 /root/p12 减少两潮中央最密区域的实色合并，保留两轮交叠关系。纸面实物和刻制效果未经检测。

```sh
python -m unittest -v
python lathe.py recipes/two-tides.json ../tides.svg --report ../tides.json
cmp prints/two-tides.svg ../tides.svg
inkscape ../tides.svg --export-filename=/tmp/revA-d389ba24/raster.png --export-width=720
cmp ../raster.png prints/two-tides.png
```

5 项测试通过。渲染为 59 刀、26074 段。重做 SVG 和 720 像素预览均字节相同。检查 lathe.py 的分母最小公倍数回程、二阶曲率上界、刀宽纸边检查与 SVG 分组，和所述理想花轮机制一致。通过单测覆盖 bare 导出和三件 SVG 复刻。

A12（失败后旧作品被覆盖）。SVG 与报告各自以替换发布。报告路径无效时程序退出 2，而用户的既有 SVG 已被替换。项目目录下重现：

```sh
echo before > ../partial.svg
python lathe.py recipes/two-tides.json ../partial.svg --report ../missing/report.json
cmp ../partial.svg prints/two-tides.svg
```

最后一条返回 0，missing 目录从未存在。请先验证两个目的地并暂存两项，处理常见的部分发布失败，加入旧文件保持原文和修正路径后重试的测试。V1 需修复并复验。
