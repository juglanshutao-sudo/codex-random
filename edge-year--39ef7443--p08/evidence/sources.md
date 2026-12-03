# 证据与参照

**观察。** 华盛顿大学的保存检查单把卷号、入藏信息、片幅、代次、接片数和边码分列。表单要求按原样录字并列出大致制造年。Hoogerhyde 098650 的公开条目只给出单圆、拍摄年、片幅和反转原件等信息，没有制造地字段值。这两份实物工作记录体现了现有资料的粒度。[UW Special Collections 保存检查表，第 1 页](https://lib.uw.edu/wp-content/uploads/specialcollections_collections_film-condition-report.pdf#page=1) · [Hoogerhyde 098650](https://16mmfilmography.org/film/home-movie-dr-p-hoogerhyde-collection-098650-silent/)

**推断。** 编目员需要逐片段保留出处、原始符号及未消歧候选，以便后续交接。这里推断的是可用工作方式。未对实际馆员做可用性试验，馆藏案例使用公开转录；抄录正确性和原件身份仍可回查。

|实查参照|已具备的能力|本工具采用及边界|
|---|---|---|
|[Kodak TI-2660](https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf#page=2)|第 1、2 页按地列图形；后续页另列 8 mm 与其他记号。|表内按行和年份枚举，英加 1951 年后需引用两页。V1 录入美英加普通商业 16 mm 适用部分；V3 增补同页法德 1934–1939 年。|
|[AMIM 附录 F](https://www.itsmarc.com/crs/mergedprojects/archmov/archmov/appendix_f_eastman_kodak_edge_date_codes.htm)|说明正确读向，正负片的明暗、制造与曝光的差别。|人工辨读、记录来源。不执行图像识别；后期年份以有明确版本日期的厂表为准。|
|[NEDCC Preservation 101](https://www.nedcc.org/preservation101/session-6/6identifying-your-collections)|把厂商边缘标记、片基线索和媒体识别结合起来。|保留厂商、片幅、背景和制造年四类资料。没有片基光学鉴别器。|
|[UW 保存检查单](https://lib.uw.edu/wp-content/uploads/specialcollections_collections_film-condition-report.pdf#page=1)|检查员按实物记录边码和约略制造年。|一份观察可得到多行有出处的候选，报告可附入现有检查单。|
|[Kodak 16 mm 历史](https://www.kodak.com/en/motion/page/100-years-of-16mm-film/)|商业 16 mm 系统在 1923 年面市。|从通用表移除 1916–1922，避免给 16 mm 样本不适用的早年。|

## 厂表的版次与独立目读

核查文件为 4 页，编号 TI-2660，2013 年 4 月。获取文件的 SHA-256 为 `b60e00ca356b8b38d236c1e7a1cdbf63d38b910ad4948cfff8fb85eb80bdd7c3`。本项目只保存事实转录。若需要重查，请下载出版社文件后运行以下命令并打开生成图像。

```sh
sha256sum kodak.pdf
pdftoppm -f 2 -l 2 -scale-to 1500 -png -singlefile kodak.pdf page2
```

实际打开第 1、2 页栅格图检查过符号。第 2 页左栏“1923”一行是**圆、三角**，对应 1923、1943、1963，栏下照片里 KODAK 后也紧随圆和三角。“1928”行只有 1928 和 1948，图形是**三个圆**。紧接其下另起一行，1968 对应**两个加号**。单圆在左栏第一行。只读 PDF 的文本层会丢失部分符号，尤其是英国和加拿大表的直角和半圆；离线侧使用逐行转录。V1 三国收录总量为 247 个产地-年组合（83 + 83 + 81）。一个年份在不同生产地可能对应不同符号。


## V3 跨表复核

2026-12-03 再次打开同一文件的第 2 页 1500 像素栅格。逐年目读右侧的 France / Germany 两栏，特别留意法国的下半圆与德国的整圆。下表是为复验记录的图形顺序。半圆 H 表示平边向上。德国 1935 与 2002 年美国行同码，德国 1936 与 2005 年美国行也同码。地区未知时以所有覆盖表取并集。[厂商原图与图表上方的间距规则](https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf#page=2)

|年份|法国|德国|
|---|---|---|
|1934|HHH|SSS|
|1935|HSH|OSO|
|1936|SHH|SOO|
|1937|HHS|OOS|
|1938|SSH|SOS|
|1939|HSS|SSO|

这张地方表适用于法国 Vincennes 与德国 Kopenick 的 16 mm 胶片，适用年份为 1934–1939。第 2 页只列 1/16 与 3/16 英寸两种 FILM 字样末尾 M 至首符号的距离。其他值或读数误差没有厂方在该页定义的规则。示例中的间距及核实状态是构造的边界测试。馆藏案例仍只含目录转录。
