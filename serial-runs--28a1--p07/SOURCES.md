# 样本依据与三项参照

2026-12-03 通过 Library of Congress 网页与 PDF 文本核对下列段落。随仓库保留字段数据和自行封装的 XML，不附载原手册。

|依据|可定位的材料与需求|本项目给馆员的能力|差距及验证|
|---|---|---|---|
|CONSER SCCTP《Serials Holdings Workshop》Instructor Manual，2009 前言版|Session 3 幻灯片 3-19，PDF 第 139 页提出用 853 的题名和 863 的四个数值为读者显示馆藏。紧接的 3-23 演示同一种 853 服务多个 863。|SCCTP-3-19 的卷期 3、1 与年、月 1999、06 经匹配得到 `v.3:no.1(1999:June)`。|教学投影片省略指示符，转录为两处空白，保留“形式未注明”。测试比较完整显示字符串。未使用本地化词库。 [原页](https://www.loc.gov/aba/pcc/conser/scctp/documents/pdf/Holdings_Instructor-Manual_2009.pdf#page=139)|
|MARC 21 Holdings 863–865，June 2021|Second indicator 定义显示权限，Subfield Codes 的 $w 定义中断起点；Input Conventions / Unpublished parts 同时给出未出版与馆缺范围。|LOC-BREAK 按原字段取值与指标转录。明示 8–9 未出版，两边整数端点 9、12 与 g 可手算 10–11 馆缺。LOC-TEXT 转录第二指示符 2 的 866 逐条替代示例；LOC-TEXT-ALL 转录指示符 3 的全局例。|输出能追溯两个端点，不能由序号从 .2 跳至 .10 推断中间有七期。合期 08/09、日期区间原样显示；规范的季日和索引覆盖范围更广。 [规范](https://www.loc.gov/marc/holdings/hd863865.html)|
|MARC Discussion Paper 2020-DP09，OCLC，2020-05-29|第 1.2 节讨论只用日期编号却存入 $a 的历史约定，第 3、4 节讨论允许用 $i 起始及其对转换的影响。讨论状态列出社群对旧资料相容性的考虑。|DP09-YEAR 转录第 1.2.1 节的年报，正确显示 1964-1981，避免添加“卷”；日期写在 $i 的合成测试也覆盖年月。|只解释可以辨识的题名和值。本工具没有 BIBFRAME 映射或批量改写模块。该文件是讨论稿，当前 863 定义以 2021 年规范为据。 [原文](https://www.loc.gov/marc/mac/2020/2020-dp09.html)|

866 的额外依据为 MARC 附录 A 中的 *Application of Subfield $8 for Fields 866-868*。0 可替代整份结构化馆藏，整数关联组可对应多个 863。还可用重复的整数 $8 令一条文字涵盖多个组，这些整数须连续。另有独立整数声明。863–865 定义自身另列 866 使用 1.2 的示例，因此支持精确到序号。这两种写法均有测试。 [附录 A](https://wwws.loc.gov/marc/holdings/echdcntf.html)

## 本地采样

- `examples/scctp.xml` 与 `examples/loc-break.xml` 是可独立处理的两个真实教材或规范示例。转录采用原有数据值，仅增补 XML 封装、001 和被省略的空白指示符。
- `examples/desk.xml` 汇合这两例与上表的 LOC-TEXT、LOC-TEXT-ALL、DP09-YEAR，还有一份 **DESK-SYN**。DESK-SYN 的字段、馆员备注和中文合刊声明均为本项目合成，故意将 .10 放在 .2 前面，并放入按第二套 853 编排的 pt.、没有 866 的条目以及未知关联号。
- 各例用于验证材料解释，不代表现实某家图书馆的当前可借库存。测试 oracle 中的字符串取自教材显示与人工对规范的逐字段推导，未用程序输出自动覆盖预期值。

## V3 新增对照

|馆员要核实的问题|材料与原始输入|本地结果|
|---|---|---|
|末端的第 12 期属于哪一卷？|DP09 1.2.1 节给出 `$a 1-7` 与 `$b 1-12`，第二层题名为编目员补记的 `[no.]`。 [原文](https://www.loc.gov/marc/mac/2020/2020-dp09.html)|DP09-PAIRED-ENDS 逐字吻合例示的两个完整端点。四个数字直接取自该 863，保留题名方括号。|
|报告第 113–123 卷时，能否查询换卷规律？|863–865 页 *First indicator / 3* 的范例只有 863 的卷和年；配套 853 含 `$x 01,07`。853–855 页 *$x – Calendar change* 解释多个点以逗号分隔。 [样本](https://www.loc.gov/marc/holdings/hd863865.html) · [代码语义](https://www.loc.gov/marc/holdings/hd853855.html)|LOC-CALENDAR 有一行压缩馆藏。CSV 可查每年一月与七月换卷的原始代码，所报范围内没有人工生成的月期。|
|1915 与 1917 之间属于馆缺吗？|863–865 页 *$w / n – Nongap break* 中的两个区间为 1900–1915、1917–1940，上一条有 n。 [规范实例](https://www.loc.gov/marc/holdings/hd863865.html)|LOC-NONGAP 输出“非馆藏缺口 1916年”。该年份从两端算出，来源仍是两条 863。一般情况下 n 也可表示编号不连续。|

三条记录均为 [从公开例子转录的字段](examples/reference-cases.xml)，001 为本地编入。[评审反例 XML](examples/review-cases.xml) 根据 V1 独立复查重建，另加一条正常记录验证失败隔离，均为合成数据。
