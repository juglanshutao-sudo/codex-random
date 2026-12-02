# 亮星来源

保留的上游文本为 Brandon Rhodes 的 PyEphem 文件 `ephem/stars.py`；此处以 .txt 保存，仅当作静态资料解析。Git blob 为 `0f02ab85331107a79917832d9f12862a13e91c41`。上游 LICENSE 的 Git blob 为 `0e17017f45419001863d75c3881ce0e73d0de1e5`。本目录保留其完整 MIT 许可。复现无需 Python ephem / Skyfield。上游文档标题称 115 颗，实际文件中有 116 条命名行；本作导入器按实际内容计数，去除 8 个同坐标别名得到 108 个天体。

- [PyEphem 源文件](https://github.com/brandon-rhodes/pyephem/blob/master/ephem/stars.py)
- [实际数据对象](https://api.github.com/repos/brandon-rhodes/pyephem/git/blobs/0f02ab85331107a79917832d9f12862a13e91c41)
- [PyEphem 的表格重建逻辑](https://github.com/brandon-rhodes/pyephem/blob/master/bin/rebuild-star-data)
- [ESA Hipparcos, VizieR I/239](https://cdsarc.cds.unistra.fr/viz-bin/cat/I/239)
- [IAU Working Group on Star Names](https://www.iau.org/public/themes/naming_stars/)

上游表取 Hipparcos 1991.25 数据，利用自行推算到 J2000.0，并采用 IAU 名称。本作保留坐标（赤经小时、赤纬度）、两轴自行（mas/yr）与视星等；不保留光谱型。固定名称清单见 tools/catalog.py。复制图盘请随附本说明及 PYEPHEM-LICENSE.txt。短连线与中文常用星名由本作整理，非官方星座边界。
