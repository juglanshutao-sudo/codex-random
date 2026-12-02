# Lantern Gores · 球形纸灯笼裁片

用家用打印机打出一张可重复描摹的球瓣母版。示例目标直径 300 mm，裁 8 瓣，右侧胶舌最宽 6 mm。PDF 第一页是排页图和工序，后两页在赤道附近重叠 12 mm。把两页拼成一瓣，再按同一方向描出 8 份。

**[下载 A4 实际尺寸 PDF](demo/300mm-a4/pattern.pdf)**　·　[连续母版 SVG](demo/300mm-a4/master.svg)　·　[逐页 SVG](demo/300mm-a4/tiles)　·　[分纬度尺寸表](demo/300mm-a4/measurements.csv)　·　[毫米坐标与胶舌清单](demo/300mm-a4/layout.json)

![由示例 PDF 直接栅格化的三页校样，依次为装配说明、上半瓣及下半瓣](evidence/printed-pages.png)

## 用样板制壳

1. 选 A4 纸，打印 PDF 时设为「实际大小 / 100%」。先量第一页页脚标尺两端，应该相距 50 mm。若比例有误，检查纸型与「适合页面」缩放后重印。印出的每张裁片页也有同样的标尺。
2. 页码 R 表示行、C 表示列，左上角为 R1C1。以示例为例，保留 R1C1，沿 R2C1 的浅灰色**上框线**修掉页头，把 R2C1 盖到 R1C1 上，重合两组绿色十字后用胶带固定。整张纸样按行从左到右铺放。第二行起每张沿上框线裁掉页头，第二列起每张沿左框线裁掉左纸边。**第二行及以下、第二列及以右的内页两边都要裁**，然后压在左邻和上邻页的重叠区。每张页头用 TRIM TOP、TRIM LEFT 或 TRIM BOTH 标明裁边，青绿色虚线框边指示裁切位置。先拼好母版，再剪裁片轮廓。
3. 沿深色连续线裁剪每一瓣。橙色短虚线是胶舌根部，在此轻压折痕，将舌片向内折。灰色点划线是中线。绿色短刻线用笔转印到每瓣，两瓣之间以相同数量的刻线对准，保留纸边完整。
4. 所有胶舌朝右。让下一瓣光滑的左边压在本瓣胶舌上，沿胶舌根部对接。从赤道的双刻线向两极粘接，单刻线朝北、三刻线朝南。最后闭合第一瓣与最后一瓣。两端舌片为避开积纸会逐渐缩窄。

当前完成了数字回读和印版目检，尚未进行实体打印、折粘或成品直径测量。首轮制作可先试两瓣，再判断纸的厚度与湿胶收缩是否适合。这个样板生成两极会合的封闭纸壳。

## 生成自己的尺寸

Python 3.10 及以上。生成只需 ReportLab。先在项目目录中安装依赖，再指定一个新的输出目录。

```bash
python3 -m pip install -r requirements.txt
python3 lantern.py --diameter 360 --gores 10 --tab 7 --paper Letter --margin 12 --overlap 14 --out my-lantern
```

| 参数 | 单位及范围 | 默认值 |
|---|---|---:|
| `--diameter` | 目标球直径，40–1600 mm | 300 |
| `--gores` | 整数瓣数，4–36，赤道瓣宽至少 6 mm | 8 |
| `--tab` | 胶舌法向深度上限，1–18 mm | 6 |
| `--paper` | A4 或 Letter | A4 |
| `--margin` | 四边打印留白，5–32 mm | 12 |
| `--overlap` | 相邻页共用区域，8–35 mm | 12 |

输出包括带说明的 PDF、毫米单位的整瓣 SVG、每张打印页的 SVG、CSV 尺寸表与 JSON 拼页坐标。相同 N 瓣共用一张母版。输出目录已存在或输入超范围时，命令返回 2 并给出原因。直径较大或瓣数较少时，印版可同时横向和纵向拼页。

## 纸样几何与误差

以从北极沿中线的距离 `s` 为纵坐标。半径为 `R`，瓣数为 `N`，中线长 `πR`，该处的成品宽度为 `2πR sin(s/R)/N`。各瓣合计保留每条纬线的长度；把宽度沿中线积分，各瓣总面积为 `4πR²`。胶舌属于搭接用料，在成品面积以外单算。

球面具有正高斯曲率，平纸无法处处保距。向外弯的平面拼缝比球面上的子午线长。示例中线长 471.24 mm，赤道宽 117.81 mm，平面边长 488.91 mm，比中线长 3.75%。宽度吻合和面积吻合均不能预测实物褶皱或接缝起伏。CSV 同时给出每隔 5° 的局部边缘经向伸长倍率，JSON 给出整条边长和极限倍率。

胶舌沿右边线的外法向伸出，在每段两侧渐入、渐出，近极端按局部瓣宽缩短。示例共有 18 个胶舌，深度约为 0.95–6.00 mm。左右两侧的单、双、三道匹配刻线互为镜像。每页坐标都可由 `页坐标 = 母版坐标 − 页窗原点 + 印框左上角` 逐点重建。

## 来源与取舍

| 参照 | 公开资料与本项目的取舍 |
|---|---|
| [CCNY Planetarium 地球日活动](https://ccnyplanetarium.org/posts/2021/04/16/Globe-Drawings-for-Earth-Day.html) | 制过地球仪的教育者 James Hedberg 描述了印十余张曲瓣并与球体贴合给小朋友带来的困难。该次活动采用虚拟地球。本项目处理这项具体手工任务中的印版校尺、拼页和接缝对齐。 |
| [Metrifold 球面及穹顶模板](https://metrifold.com/crafts/sphere-dome-pattern-generator/) | 公开页提供球瓣宽度公式、材料选项、成品线、宽度表及 100% 打印方法。这里采用薄纸整球模型，增加可回放的页面平移、逐段胶舌深度和可计算的边长误差。厚材料中面、穹顶及开孔未建模。 |
| [BoxTemplate 纸球模板](https://boxtemplate.app/sphere-template) | 公布逐瓣搭接顺序和整片一页的分配方式，单瓣过大时建议换纸。本工具允许一瓣跨多页，提供页间重叠区和十字配准；也可导出整瓣 SVG。 |

上述核对基于公开页面内容，未试制这些产品的样板。项目没有使用第三方模板图像或数据，示例全部由源码生成。

## 复现与证据

```bash
python3 -m pip install -r requirements-verify.txt
python3 evidence/spike.py
python3 lantern.py --out regenerated
python3 verify.py regenerated
python3 -m unittest -v test_lantern
python3 evidence/preview.py
```

V0 先制一份跨页 PDF，读回 50 mm 线段与同一个页间坐标，再以数值弧长试探整球误差。[探针](evidence/spike.py) · [实测输出](evidence/v0.txt)

V1 回读真实 PDF 的页框、50 mm 矢量标尺、渲染像素与页外留白，再逐点回算分页 SVG 和连续母版。示例覆盖 1,060 个裁切顶点，PDF 上 157 个轮廓探点和 4 个十字探点通过。另测 360 mm 四瓣的 Letter 纸版，跨 2 列 × 3 行，以及 40 mm 的密瓣、超宽舌片、非法输入、重复路径和一个故意偏移 2 mm 的坏 SVG。数字证据取自 Python 3.12.14、ReportLab 4.4.9、PyMuPDF 1.26.6、Pillow 13.0.0。[PDF 回读](evidence/v1-readback.json) · [测试日志](evidence/v1-tests.txt) · [栅格校样](evidence/printed-pages.png)


V2 修复双向拼页。原版英文封面要求二选一裁边，在 2×3 纸样的内部页只裁一边会遮住轮廓。修正后的每张 PDF 和 SVG 都标出该页要裁的框边与裁边文字，封面和本指南给出相同的逐行铺页顺序。[V1 独立审查](evidence/review-v1.md) · [2×3 Letter 双向拼页示例](demo/360mm-letter/pattern.pdf) · [逐页回读和验证](evidence/v2-readback.txt)

## 预演拼页与定位错位

```bash
python3 assemble.py demo/360mm-letter --preview assembled.png
python3 assemble.py demo/360mm-letter --shift R2C2 3 0 --preview shifted.png
python3 assemble.py demo/360mm-letter --leave-edge R2C2 top --leave-edge R3C2 top
python3 -m unittest -v test_lantern test_assembly
```

第一条命令将已导出的六张 Letter 页按裁边、平移、叠放的实际顺序合成。第二条让中排右页向右偏 3 mm，预览中红点是母版轮廓上缺少深色切线的位置。第三条模拟两张内部页保留上纸边造成的遮挡。预演只要发现缺口就返回 1，输入错误返回 2。报告列出首个缺口的母版毫米坐标，以及每张表层纸盖住的缺失采样点数。对照对应页号的上边和左边是否均已修剪、十字是否对齐，再按正确位置重铺。

V3 将逐页的数字校验延伸到整张不透明纸的叠放。CCNY 的制作经验指出了小片对位的困难；Metrifold 的打印说明强调校尺；BoxTemplate 示例按整片分张。本项目的整瓣跨页方案需要直接观察纸边叠放以后还剩下哪些裁切线。预演从 PDF 像素取墨、从独立导出的 SVG 读取母版，以最多 0.4 mm 的步距采样，在 4 像素/mm 图像中检查每个点附近 5×5 像素窗。它能发现可见轮廓缺口，亚毫米偏差可能落在探测窗内。结果描述数字叠页，纸张伸缩、人工压痕和胶水干燥仍待实物测量。

| 2×3 Letter 预演 | 找到裁线的采样点 / 全部 | 缺失 |
|---|---:|---:|
| 按标记裁边并贴合 | 4,153 / 4,153 | 0 |
| 内部页只裁上框 | 4,106 / 4,153 | 47 |
| 内部页只裁左框 | 3,941 / 4,153 | 212 |
| R2C2 向右移 3 mm | 3,332 / 4,153 | 821 |

[正确叠放的数字拼页](evidence/joined-letter.png) · [R2C2 错位及红色缺口](evidence/shifted-letter.png) · [逐例 JSON](evidence/v3-assembly.json) · [回归测试](evidence/v3-tests.txt)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)

V4 修正 Letter 双位数瓣数的页眉。按上方 360 mm、10 瓣的命令输出时，旧印版的页眉距右侧纸边仅 9.92 mm。新版 PDF 和 SVG 将文字右端锚在印框边，实测为 12.00 mm。胶舌渐细时，将裁线画在压痕上层，数字拼页保留此例的全部 4,033 个裁线探点。复验还覆盖 A4 和 Letter 各自 5 与 32 mm 的留白设置。[版本前后回读](evidence/v4-readback.txt)
