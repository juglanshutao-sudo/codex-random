# Night Submission · 测光报告预检

向 AAVSO WebObs 批量提交变星测光观测前，在本机用一条命令检查 Extended File Format v1.2 文件。每条诊断给出物理行号、字段、原值以及修正办法。汇总按观测者、日期体系和滤镜拆分，单列未检出目标的星等限值。

## 第一次使用

需要 Python 3.9 或更高版本，仅使用标准库。进入本目录运行下面的命令。两份样例使用虚构的测量和示例编号，供练习使用。

```sh
python3 night_submission.py examples/night.txt
python3 night_submission.py examples/issues.csv
```

第一份有两名观测者，文件中途将日期体系从 JD 切换至 HJD。三行均可通过本地规则，其中两条探测、一条限值。第二份在第 9 行将差分测光的比较星记成了 `na`，在第 11 行把逗号写进带引号的逗号分隔备注。运行命令可看到这两处以及同批其他问题。

```text
examples/night.txt   3/3 rows accepted locally   0 errors   0 warnings
  TST01  JD  B   1 detections   0 limits
  TST01  JD  V   1 detections   0 limits
  TST02  HJD  CV   0 detections   1 limits
```

批处理可同时传入多个文件，或用 `-` 读取标准输入。输出 JSON 始终包含独立的逐文件结果和读取失败清单。退出码 0 表示没有格式错误，1 表示存在错误，2 表示文件读取或命令调用失败。附加 `--warnings-as-errors` 会让警告触发退出码 1，同时保留原有级别、行统计和证据。

```sh
python3 night_submission.py --json examples/night.txt examples/issues.csv
python3 night_submission.py --warnings-as-errors - < examples/night.txt
```

## 规则及计数

- 按物理行解析 ASCII 文件。识别六项头部参数。数据区允许切换 OBSCODE 与 DATE。非法的日期体系或观测者更新会使相关状态失效，后续行直到正确更新才可计入汇总。其他参数在数据区的更新会报错并维持原值。规则文档给出了 OBSTYPE 缺省为 CCD 的行为，因此漏填时提示警告。
- 每条观测应有 15 项。分隔符接受一个允许的字面字符、表示 ASCII 可打印字符的十进制码、`comma` 或 `tab`。文件不区分参数键、枚举值的大小写。写在引号内的分隔符仍会切列。可以换一种分隔符，使备注保留逗号、管道和等号。
- 检查 v1.2 所列滤镜、变换标识、星等与误差、比较星和校验星字段、分组号及字段长度。星等 `<15.8` 表示目标暗于给定限值。差分测光需要比较星，采用星组比较时应给出独立校验星及其测量值，并将 CMAG 置为 `na`。单颗比较星允许不填其测量值。变换过但未说明方法会得到警告。
- 日期支持正数 JD/HJD 及月/日/四位年加时分秒的 EXCEL 表示，可用 24 小时或 am/pm（含缩写点）。按表头解释原值。JD/HJD 保留 16 字符上限；规范的 EXCEL 示例本身更长，对该形式按日历和时钟合法性检查。
- 文件级错误和警告独立计数。行本身无错误且头部状态齐全，才能进入 accepted、detections 或 limits。只带警告的观测仍计入。文本或 JSON 内的“accepted”均表示通过本地实现的规则。网络端对观测者注册、目标名、星图编号的核对及科学测量质量判断仍需观测者与 AAVSO 完成。日期转换、测光拟合和上传属于外部流程。

## 设计依据与参照

AAVSO 的 DSLR 手册在批量上报流程中提到观测者会用测光软件或电子表格生成文本文件。一个输入夜跨越多颗星、多个滤镜时，逐行定位错误能帮助操作者在原软件中修正、重新导出。[AAVSO DSLR Observing Manual，提交章节](https://www.aavso.org/sites/default/files/publications_files/dslr_manual/AAVSO_DSLR_Observing_Manual_V1-4.pdf#page=81)

| 参照 | 在项目中的具体作用 |
| --- | --- |
| [AAVSO Extended File Format v1.2](https://archive.aavso.org/aavso-extended-file-format/) | 采用其中的参数、字段、比较星组合和日期格式。保留文档示例的 CCD 缺省行为。 |
| [VPhot 结果查看器](https://vphot.aavso.org/app/Help/Results.aspx) | 实际上游测光流程会单列比较星与校验星。本工具检查导出记录中这两种引用的搭配。 |
| [TransformApplier](https://vphot.aavso.org/app/Help/TransformApplierHelp.aspx) | 变换软件会产生供最终复核的报告。允许变换备注携带多组管道子字段，保留调用者计算的原始星等。 |

输入规则钉在上述公开版本。未覆盖其他 AAVSO 观测文件格式。目录 `night-submission--af1d--p06`，负责人 P06。

## 复验

```sh
python3 -m unittest -v test_submission
```

V0 用独立手写的正反样例锁定退出码、行号、比较星关系、限值计数和 EXCEL 日期切换，随后实现第一版逐行解析。这一阶段的 5 项命令行测试通过，正常样例输出 3/3。

V1 增加无效头部状态的隔离、逐行归因、警告退出策略、负值气团质量提示和多文件 JSON。九项命令行测试通过，其中成组检验生成 72 行并独立预期 6 组各为 9 条探测与 3 条限值。错误样例的预期是 4 行拒收、7 项错误、1 项警告。该测试集通过真实子进程运行 CLI。

### 多文件提交核对

V2 根据 v1.2 规范对 O 滤镜提示文档记载的 WebObs 提交限制，仍单独检查观测者是否写了滤镜说明。V3 可用 --check-overlap 在同一批文件内核对已通过格式检查的观测者、目标、日期格式、观测时刻及滤镜。重复整行与同键不同测量产生不同的警告，并指向第一次出现的文件和行号。JD/HJD 按十进数比对，EXCEL 按输入文本比对。提示保留原记录，最终取舍由观测者决定。运行 `python night_submission.py --json --check-overlap examples/night.txt examples/night.txt` 可复现三处重复。[实算 JSON](examples/overlap-report.json)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P06-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
