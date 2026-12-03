# 口沿份额簿 · Rim Account

交接陶器报告前，先用片数和克重复核全场实物，再看有多少口沿真正量过。工具读取一份陶片批次 CSV，生成地层报告、分组表和带原始批次号的核对清单。下面的例子取自 West Mersea 试掘。F07 登记了 12 片、18 g，占全场陶器重量的 42.8571%。原表没有给这批陶器口沿读数，报表在它的 EVE 栏显示破折号。

## 运行

Python 3.8 或更新版本，只用标准库。在本项目目录执行，输出路径请选尚未创建的目录。

```sh
python3 rim_account.py examples/west_mersea.csv --out output/site
python3 rim_account.py examples/west_mersea.csv --by context --out output/by-context
python3 rim_account.py examples/west_mersea.csv --fabric F48D --by context --out output/F48D
python3 rim_account.py examples/handcheck.csv --context C101 --by fabric,form --out output/C101
python3 -B -m unittest discover -s tests -v
```

打开 [全场地层报告](demo/west-mersea/report.txt)、[F48D 实物明细](demo/F48D/records.csv) 或 [教学样例中的不可测清单](demo/handcheck/unmeasurable.csv)。筛选同时接受地层和陶质，按原值匹配并取交集。默认分组键依次为地层、陶质、器形。控制台和 report.txt 总是按地层列示选区。

## 从实物记录到 CSV

UTF-8（可带 BOM），首行用下表所列英文列名。单行登记同一地层、陶质、器形、口沿状态的一批陶片，每批只登记一次片数和实重。一条已测记录对应一次单口沿观测，若来自多片拼接，则填实际片数、总重与拼合后的单个百分数。

|列|要求|
|---|---|
|batch_id|文件内唯一。一个原始袋号下有多组时，拆成可追溯、互不重叠的子批次号。|
|context、fabric、form|与批次号一样须为单行、无控制字符。均须有值，原登记缺失时可明确填“未载”。|
|sherds、weight_g|正整数片数、非负克重，分别至多 12 位整数，克重最多六位小数。|
|rim_status|measured 已测、unmeasurable 已见口沿且不可测、no_rim 已确认无沿、unrecorded 原表未载。|
|rim_pct|只在 measured 行填大于 0 且不超过 100 的显式百分数。25% 表示四分之一，0.25% 表示千分之二点五，最多六位小数。其余状态留空。|
|source|可选。建议填袋签、探方登记页或目录中能定位记录的行号，包括原记录的疑问符号。来源备注可含引号和换行。|

多个独立口沿可能合计超过 100%。先把每个观测对应的实物片数、实重分配给互不重叠的子批次，再逐条登记。缺乏分配依据的聚合行不能直接录入。程序只查批次号唯一性，实物重叠须由登记人据袋签核对。

## 核对输出

- **groups.csv** 汇总片数、克重、批次数和四类状态的批次数。一个批次可有多片，状态数的单位为“批”。measured_eve 为已测百分数之和除以 100。一组含未载或不可测批次且没有任何已测值时，该格为空。仅由确认无沿的陶片构成的组记 0。
- **site_eve_pct、site_weight_pct** 分别以全场已测 EVE 及全场所有批次的克重为分母。筛选后保留这两个全场分母。分母为零时份额留空。四位小数的百分比可因显示舍入产生尾差，以片数、克重、已测 EVE 列作精确核对。
- **coverage.csv** 按分组键及口沿状态细分批次、片数、克重、已测 EVE。group_weight_pct 是状态所占的组内重量百分比，site_weight_pct 是同一批实物所占全场重量百分比。将分组键选为 context，F22 的 2 g 中，1 g 有口沿读数，另 1 g 口沿情况未载。可将分组键与 rim_status 一起用于筛选 records.csv，取回具体批次。这是所登记批次的重量分布。[地层状态明细](demo/by-context/coverage.csv)
- **records.csv、unmeasurable.csv、unrecorded.csv** 分别保留选区全部、口沿不可测及原表未记状态的明细。input_line_start 和 input_line 分别给出原 CSV 记录起、止物理行，含多行来源备注时可据此逐格核对。结合 scope.json 的输入文件名和 SHA-256 可定位源版本。
- **scope.json** 保存筛选条件、分组键、全场与选区指标。输出先写同文件系统暂存目录，再一次性排他发布。并发出现的目录或符号链接均保留。Linux 需文件系统和 libc 支持 renameat2，macOS 使用 renamex_np，Windows 使用排他重命名；本轮实机验证为 Linux。发现重复批次、无效字段、空选区会报错并退出，退出码为 2。

## 样本与口径

[West Mersea 六行摘录](examples/west_mersea.csv) 依据 CAT 1499 附录 4 的数值整理。WM-A4-* 为本项目的行号。F22 盘的 EVE 栏为 2，直径栏为问号，计入 2% 已测口沿。另一行 DJ 的问号位于 Comments 栏，原表未解释。F07 的两组由表 6 与附录 4 合计为 18 g，同页正文给出 19 g；这里采用能与全场 42 g 对账的表值。CBM 在[原表合计摘录](examples/aggregate_targets.csv)中单列，不计入陶器。另一份 [West Mersea 教学重放](examples/west_mersea_teaching.csv) 仅使用公开且独立可核验的合计，其 J1–J3、陶质、状态和分配均为教学构造。[等重三条](examples/handcheck.csv) 用于手算缺失值。

[参照核对](SOURCES.md) · [各轮记录](HISTORY.md) · [独立评审状态](REVIEW.md)
