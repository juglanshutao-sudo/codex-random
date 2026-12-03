# 20261202-bd335369 素材、数据与依赖专项复核

复核覆盖本批 16 个项目的交付物、源码和来源记录。P05、P07、P08、P15 另外对照了发布者原始数据。P06、P10、P11 对照了本机软件发行包。功能终验和项目冻结由本批相应角色负责。

## 已核实并补齐的内容

- **P06 修订文档。** `examples/policy-review.docx` 中 8 个部件与 python-docx 1.2.0 的 `docx/templates/default.docx` 逐字节相同，未压缩合计 462,391 字节。其中有 438,131 字节的 `word/stylesWithEffects.xml`，以及主题、字体表、网页设置、应用程序属性、单色缩略图和两项参考文献元数据。已在 `SOURCES.md` 交代默认模板与评审者原作的归属，并将发行包 `python_docx-1.2.0.dist-info/licenses/LICENSE` 原件复制为 `licenses/python-docx-MIT.txt`。字节比对相同，1,104 字节，SHA-256 为 `7652f271e46d0d533e9dc463f3b5fcbdcacf4d6a9c8d6b554d15efd0f37f6132`。其中保留 2013 Steve Canny 署名。样稿 SHA-256 为 `377c25a35f3d1f9301dff5d8f892ae18df8a756b04cea66e0606256ce423b208`。其余七份 DOCX 中没有逐字节相同的默认模板部件。英文通告、脚注材料保有对应 RTF 输入，中文渡轮路线图由 `tests/make_fixture.py` 生成。用于复验的 Pandoc 上游原件未打包，README 给出链接、Git blob，探针另查其 SHA-256。[python-docx 1.2.0](https://pypi.org/project/python-docx/1.2.0/)
- **P10、P11 纸样。** 实检 `pdffonts`。P10 `flipbook.pdf` 的嵌入子集为 NotoSansCJKsc-Regular、NotoSansCJKsc-Bold、DejaVuSansMono、DejaVuSansMono-Bold 和 LiberationSans-Bold。P11 `print/toybook.pdf` 的嵌入子集为 NotoSansCJKsc-Regular、NotoSansCJKsc-Bold 和 NotoSerifCJKsc-Bold。主写者补充的两个 `REFERENCES.md` 均列出实测字体。P10 的三个 `licenses/fonts-*.txt` 和 P11 的一个许可文件逐字节匹配相应 Debian 字体包的 `/usr/share/doc/<包名>/copyright`。P10 路线图、文字和卡片，P11 十二幅窗景、带路图和装配纸样均有本地绘制或生成源码。
- **P15 公开棋谱。** 对读 FMJD 教材 “Opening traps”，印刷页 41、PDF 第 42 页。第 3 例 H. Jansen–W. Wesselink 的前九回合对照 18 手样本；第 7 例 A. Chizhov–I. Dan-Gur (1983) 的前十回合对照 20 手样本，其中第十回合为 37×17、11×22。两份样本只转录棋步。作者已将新例、回合数和正确 PDF 锚点写入 `SOURCES.md`。[FMJD 原页](https://www.fmjd.org/downloads/Course/en/Exercise_3.pdf#page=42)

## 与公开来源逐项核对

- **P05 河段。** USGS NHD 科学数据目录将该数据集标为 public domain。按各快照中的 OBJECTID 对官方 MapServer 的线层 6 和事件层 1 查询。Mahoning 河段 3 条、Chartiers 河段 8 条、两站各 1 条事件的属性及几何与随包快照完全相同。`samples/prepare.py` 清楚区分 2 条真实站点与 3 条练习记录。[USGS 数据目录](https://data.usgs.gov/datacatalog/data/USGS%3A630995a1-c554-4255-a4ed-4cc8e98369e1) · [MapServer](https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer)
- **P07 辩论席位。** 公开赛表的 Room 1 为 RPS 2 对 Team Qatar，Room 10 为 LIS Battle of Wits 对 SWS Great Debaters。两行各标 1 名 chair、2 名 panellist，与项目样本一致。项目仅转录两个房间的对阵事实和席位数，裁判在包内以席位代号出现。替补、缺席与回避在样本标为演练假设，来源页说明未核得赛事完整数据开放许可。[WWDC 2024 第一轮](https://wwdc.calicotab.com/wwdc24/results/round/1/?view=debate)
- **P08 实拍与留出帧。** Zenodo API 返回 Tollerud, Erik 与 Craig, Matthew，许可为 `cc-by-4.0`。实取 161,627,346 字节源包，实测 MD5 `6ea21afd854eac1da770daa1a548cf6e`。逐一比对来源清单中的 12 张原 FITS 的 SHA-256，并用独立内存解析器还原 ADU，比较原片 x=[552,616)、y=[1758,1822) 的每一个像素。10 张拟合/科学输入及 2 张留出帧全部吻合，共 49,152 个像素。项目的 `SOURCES.md` 列出署名、改动与 CC BY 4.0 链接，并说明实拍衍生物的许可。[Zenodo 原始记录](https://doi.org/10.5281/zenodo.3254683) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 其余项目及依赖边界

P01–P04 的输入与图表均由随包数学定义、固定种子或枚举生成。P01 可选外部对照使用 NumPy 2.3.5 和 SciPy 1.17.0，版本记录于 `evidence/lapack.json`。P09 牌面在 `art.js` 绘制，规则来自引述资料；P12 海图在 `art.js` 绘制，题局在本地编排并经搜索核验。P13 的 Pintos 课例重写为演示 JSON，来源记录映射锁序与教学改动。P14 从虚拟帧脚本计算位流与事件，P16 附自行编写的 Lisp 和 JSON 夹具，另列可选的实时 SBCL 对照。审查未发现这些项目打包来源不明的外部图像、棋谱、字库、上游二进制或数据集。

P05 的 GDAL，P06 的 python-docx、Pandoc、LibreOffice 与 Poppler，P08 的 CFITSIO 和 Matplotlib，以及 P09–P12 的浏览器、渲染和检查工具均已与主要运行路径区分。P01 可选数值对照和 P05 可选 GIS 检查的 README 可进一步列出依赖许可证标识，但涉及的库没有随项目再分发。以上材料复核不据此主张改变原创作品的项目级授权。
