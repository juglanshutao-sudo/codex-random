# 边码纪年 · Edge Year

为胶片编目人员生成一张逐段的制造年份核查单。输入片幅、厂商、边缘符号和可追溯的日期凭证，报告会列出每个可能年份、对应的厂表行和排除理由。正常使用完全离线，Python 3.9+ 标准库即可。

## 从一个馆藏条目开始

```sh
python edge_year.py examples/hoogerhyde.json
python edge_year.py examples/bench.json
python edge_year.py examples/border.json
python edge_year.py examples/bench.json --json > my-review.json
python -B -m unittest -v
```

Hoogerhyde 098650 是 Prelinger Archives 的 16 mm 反转原件。目录记录了单圆、Kodachrome 和拍摄年 1957，未给出生产地。本例根据 Kodachrome 采用 Kodak 表，保留 1957 作为目录背景。边码单独给出 1936、1956、1976。1976 与目录时序的张力提醒编目员核查原件身份和拍摄年代出处。把“电影条目写着 1957”直接当成“这一片段于 1957 入藏”会使原始证据失真。[原馆藏资料的目录转录](https://16mmfilmography.org/film/home-movie-dr-p-hoogerhyde-collection-098650-silent/) · [保存的真实案例报告](evidence/hoogerhyde.txt)

第二个命令展示七个独立的合成观察点。A 段的圆三角在美国表中有 1923、1943、1963 三个候选。收据证明这一段在 1948–1950 之间已入藏，因此 1963 被排除，1923 与 1943 均可成立。相邻的 B 段有三圆，只产生 1928、1948。C 段的双加号对应 1968。每段需要自己的凭证。[检查台核查单](evidence/bench.txt)

## 读片与录入

以片基上的厂商字样可正读为方向，逐字填写。正片和负片的标记明暗可互换。填实和空心的圆、方、三角共用形状代码。不要左右翻转、重新排序或补写缺字。一个观察点对应一个物理片段的一组边码。接片前后、不同拷贝、疑似母片透印各给一个独立的 id。[AMIM 编目手册附录 F](https://www.itsmarc.com/crs/mergedprojects/archmov/archmov/appendix_f_eastman_kodak_edge_date_codes.htm)

复制任一示例，改写顶层 `case` 和非空 `observations` 数组。

|字段|填法|
|---|---|
|`id`、`source`|互不重复的观察点编号与出处。出处可写实物位置、检查卡号或馆藏链接。|
|`manufacturer`、`gauge_mm`|填实测厂商与数值片幅，未知填 JSON 的 `null`。内置规则要求 Kodak 和 16。|
|`origin`|生产地用 US、GB（亦接受 UK）、CA、FR、DE。未知填 `null` 后取五地已收录行的并集。已知其他国家应照录。|
|`mark`|可填形状字符、按下列对照的紧凑字母，或空格分隔的英文名称，如 `circle triangle`。无法读全可填 `●?`，无转录填 `null`。|
|`mark_format`|`symbols` 表示人工辨读的图形，`literal` 表示胶片上直接读到的字母或数字，`unknown` 表示格式待查。此前版本省略此字段的记录按图形处理。|
|`attribution`|当前片基的标记用 `carrier`，透印用 `printed_through`，归属存疑用 `uncertain`。后二者保留原文，提示复查。|
|`notes`、`evidence`|可选的文字备注和该片段的证据列表。|

|规范码|英文录入|图形说明|
|---|---|---|
|O / S / T|circle / square / triangle|圆、方、向上三角|
|+ / X|plus / cross|正加号、斜交叉|
|L / -|corner / dash|直角、横线|
|H / D|semicircle / diamond|平直边朝上的下半圆、菱形|

证据条目需有 `kind`、`earliest`、`latest`、`verified`、`source`。日期采用包含端点的整数年份，未知的一端填 `null`。仅经核实且明确属于此片段的凭证填 `verified: true`。

|kind|作用|
|---|---|
|acquisition|仅以已核实的最晚取得年设上限。只有最早取得年时，全部候选保留。|
|manufacture|按已核实的片基制造年代范围取交集。可记录有文件依据的片种投产或停产年。|
|context|保留片盒题签、场景、影片拍摄年代等背景资料；对候选集无影响。|

`ambiguous` 表示表内存在多个年份。`one_in_scope` 表示当前表、当前假设只剩一年。来源缺失、透印或不支持的片幅给 `unresolved`。可读符号无对应行给 `no_table_match`。一度有表内匹配、后被凭证全部排除给 `evidence_conflict`。JSON 中每个保留或排除项都有年份、生产地、行名和带页码链接，排除项还列出所有命中的凭证编号。有效报告退出 0，输入错误退出 2。任何层级出现重复 JSON 字段，整份输入拒绝导入并指明字段名。

## 跨产地同码与半年

德国 1935 和美国 2002 的圆、方、圆完全相同。指定生产地可区分两行。未知生产地会同时给出两个年份；英、加 2002 年也使用美国规则。法国 1935 为下半圆、方、下半圆（HSH）。法、德表仅覆盖 1934–1939。限定地区和年代后，厂表允许用 FILM 的 M 到第一个年份符号的距离判断半年。[厂表，第 2 页](https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf#page=2) · [七种查询结果](evidence/border.txt)

在单个观察点添加如下一项。保留测量的原始字串和出处，英寸可用分数或小数，建议记录确知的设计间距。数值字符串每部分至多八位。测量、像素比例或读向存疑时填 `verified: false`；未测时省略此项或令 `inches` 为 `null`。

```json
"film_m_gap": {"inches": "3/16", "verified": true, "source": "检查卡 B，第 3 个重复边印"}
```

确证的 1/16 英寸对应 1–6 月，3/16 英寸对应 7–12 月。程序以有理数精确比对，因此 0.1875 与 3/16 等价。厂表未给间距测量公差。其他数值、未核实或未测均保留全年。推断在每条候选内进行；未知产地且有 1/16 英寸读数时，德国候选细分半年，而美国 2002 年候选继续保留全年。每条法德候选的 `within_year` 均含厂表链接及测量可用性。

## 表的适用范围

数据来自 Kodak 2013 年 4 月 TI-2660。内置文件仅涵盖普通商业 16 mm，按该片幅于 1923 年面市裁去更早的通用表格行。录入美国 1923–2005、英国 1923–1950、加拿大 1925–1950 的图形年份。英、加 1951–2005 根据厂方说明指向美国表并附两处出处。年范围表示表内有符号规则，具体产品使用的记号形式还受设备和年代影响。美国表从 1982 年进入三符号序列，早期已经存在 1928/1948 三圆例外。英国早期周期为 19 年，加拿大为 11 年，程序只匹配明确列出的行。[厂表，第 1–2 页](https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf#page=1) · [16 mm 场景起点](https://www.kodak.com/en/motion/page/100-years-of-16mm-film/)

法国、德国各收录 1934–1939 六行。全表共 259 个产地-年份组合（83 + 83 + 81 + 6 + 6）。其他法德时期、8/35/65 mm、KEYKODE 字母组、数值年号及 stencil 尚未纳入。转录中的 `O/S/T/L/H/D/X` 等是图形的代理字母，必须先辨认该标记确为图形边码。输入其他格式时保留原始记录并设置 `mark_format: literal` 或 `mark_format: unknown` 以提示人工复查。生产地未知时，表内唯一年份仍受覆盖范围限制。

## 版本和依据

- [V0 假设和失败条件](stages/v0/decision.md) 及 [运行结果](stages/v0/result.txt) 保留了周期外推的反例。
- [需求、实查参照与差距](evidence/sources.md) 记录原图核查细节及实际使用情境。
- [V2 评审修复与快照](versions/v2/README.md)，[V3 复现入口](versions/v3/README.md)，[V3 实际测试输出](evidence/v3-tests.txt)。
- [V1 源码快照与再现入口](versions/v1/README.md)，[原始测试输出](evidence/v1-tests.txt)，[数据表](data/kodak-ti2660-2013.csv)。
