# 重试采石场 · Retry Quarry

CI 维护者拿到三个构建的 JUnit XML 后，可在终端查出哪个测试重试后通过、哪个连续失败、哪个在本轮缺席。每个判断能追溯到报告文件和其中第几个测试。CLI 从本地读写，运行只需 Python 3.10+ 标准库。

## 立即试用

在本目录运行，已附三个 Node.js 测试报告及一份 Surefire 格式夹具。

```sh
python3 quarry.py examples/history.json
python3 quarry.py examples/history.json --limit flaky=0 --limit ambiguous=0 --json result.json
```

第一条退出 0。第二条仍保存结果，退出 1。示例有 8 个测试身份，其中 2 项成败混合，2 项持续失败，1 项在已采集的运行中缺席，1 项出现重名冲突。查看 [终端实录](evidence/demo.txt) 与 [同次生成的 JSON](evidence/demo.json)。

| 示例轨迹 | 调查线索 |
| --- | --- |
| `arrival` 的 `F + +` | 首次断言失败，随后两次通过。从对应构建的代码和环境差异开始排查。 |
| `recovered` 的 `. . R` | 只有第三次构建采集了 Java 模块。该次 XML 显示两次失败后通过，单看最终状态会漏报。 |
| `legacy receipt` 的 `+ - +` | 第二份 Node 报告存在，却没有这个测试。可检查该次筛选条件或分片。 |
| `duplicate` 的 `. . ?` | 同一次运行内两个同名身份结果相反，两条原始记录均可定位。 |

## 接入已有 CI

按由早到晚的顺序编写清单。每次构建有唯一的 `id` 和至少一份报告。报告路径相对清单解析。每次构建要留存自己的报告文件，同一文件路径在一份清单中只能出现一次；如果构建系统会重写同一个文件名，请先按运行 ID 分目录保存。一个逻辑运行可有多份分片，用相同 `scope` 归组。给不同仓库、模块或矩阵环境分配不同且跨运行稳定的 `scope`。完整例子见 [运行清单](examples/history.json)。

```json
{"runs": [
  {"id":"main-810","reports":[{"scope":"billing-linux","path":"810/TEST-billing.xml"}]},
  {"id":"main-811","reports":[{"scope":"billing-linux","path":"811/TEST-billing.xml"}]}
]}
```

身份包含 scope、带 XML 命名空间 URI 的套件层级、用例命名空间 URI、classname、file 和 name 全文。含参数的名称会保留。不同前缀指向相同 URI 仍是同一命名空间。套件名、路径或参数名变化会分出新轨迹；CI 产出机的绝对路径应在归档时统一为仓库内路径。同一运行的重复身份记为歧义，避免靠文件遍历顺序猜测谁先执行。

| 门禁指标 | 计数依据（单位为测试身份） |
| --- | --- |
| `flaky` | 任一可信的显式重试恢复，或跨运行同时有通过和失败。跨构建变化也可能来自正常修复，此标记提示调查。 |
| `persistent` | 有至少两次可判定失败尝试，所有已知实际执行均失败。可来自多个运行或同一次显式重试耗尽。 |
| `single-failure` | 仅一次可信失败尝试，尚未观察到通过。 |
| `missing` | 某轮已采集对应 scope，该身份未出现。缺失整份分片无法从 XML 单独辨认。 |
| `skipped` | 至少一轮有明确的 skipped 元素，或报告器在 status/result 中记录了未运行或跳过。 |
| `ambiguous` | 至少一轮出现身份冲突、缺少测试名、互斥状态或已知状态标签跨 XML 命名空间等歧义。 |

指标允许重叠。跳过、缺测、歧义和未采集不会产生成功或失败尝试。未采集 scope 在视图中显示 `.`。门禁比较实际数量与上限，等于上限可以通过。重复使用 `--limit 指标=N`，默认只出报告。退出 0 表示分析成功且门禁通过或未配置，1 表示超限，2 表示输入、参数或输出错误。机器读取可用 `--json -`。写文件时先写入同目录临时文件，再原子替换，解析失败时已有报告保留。

JSON 的 `run_order` 定义顺序。每个 `tests[].runs[运行 ID].records[]` 保存报告路径、从 1 开始的用例序号、按执行顺序排列的尝试、原始状态标签及简短消息。索引按 XML 文档顺序计算。采用 testcase 的标准直接子元素、Surefire 的四类重试扩展及 GoogleTest 的 status/result 属性。原始属性保存在可选的 attributes 字段。无法识别的属性值和相互冲突的执行证据进入 ambiguous 门禁。通过由有效空状态或显式恢复推断。汇总计数、自由文本日志、厂商自定义状态和时间戳均不用于反推出重试。适用前提是输入为这些约定的 JUnit 报告。

## 需求与参照

2026-12-01 查阅下列一手资料。pytest 文档描述 CI 维护者反复重跑和调查误报的时间开销。GitLab 文档记载重名测试可能只保留第一条，并指出报告本身不会使 CI 作业失败。据此选择了三个可检验的目标：恢复失败尝试、在冲突处保留所有证据、让维护者能直接使用退出码。这些资料说明了工作流程与痛点，未开展用户访谈。[pytest 对间歇性测试的说明](https://docs.pytest.org/en/stable/explanation/flaky.html) · [GitLab 单测报告](https://docs.gitlab.com/ci/testing/unit_test_reports/)

| 参照及查看方式 | 借鉴的能力及实测边界 |
| --- | --- |
| [Apache Maven Surefire 格式文档](https://maven.apache.org/surefire/maven-surefire-plugin/examples/rerun-failing-tests.html)，核对恢复和耗尽两种 XML 示例 | 保留 flakyFailure/flakyError 后隐含的最终通过，及首个 failure/error 后各次 rerunFailure/rerunError。使用自制协议夹具及真实运行的 Surefire 3.5.2 报告核实了恢复与耗尽，[Java 案例](examples/maven/history.json) 可独立分析。 |
| [GitLab 报告文档](https://docs.gitlab.com/ci/testing/unit_test_reports/)，对照分支比较、重复名称和作业状态规则 | 本地报告显示每个运行和冲突源，并提供可配置退出码。要生成合并请求链接与分支元数据，需由 CI 外层接入。 |
| [Node.js 测试报告器文档](https://nodejs.org/api/test.html#test-reporters)，实际运行 node:test | 内置 junit reporter 用于生成多构建原始观测。本工具分析其输出，不启动被测项目；Node 报告器随版本演进，复现实测版本见下。 |

## 数据、复现和阶段证据

- 环境为 Linux，Python 3.12.14，Node.js 24.22.3。重新采集 Node 样例需要 Node；复现 C++ 样例需要 GoogleTest 源码和 C++17 编译器。运行 `python3 -B -m unittest discover -s tests -v` 可复验输入错误、身份区分、冲突证据、门禁与保存。
- 示例 JS 测试、Python 工具及协议夹具为本项目编写，三份 XML 由该 JS 测试实际执行产生。输入波次有意控制到货断言和用例选择，便于核实分类。采集器清除绝对工程路径和主机名，保留断言与尝试。没有导入用户日志或第三方源码。参考文档的权利归原作者。
- `python3 examples/node/regenerate.py /tmp/quarry-waves` 可独立重跑三波并生成 XML。三次 Node 退出 1 是演示断言失败的预期结果。时间戳和耗时会变化。要用新样例复验，复制 `examples/history.json` 与 `examples/surefire.xml` 到同一输出目录，再将新清单交给 CLI。
- **V0** 用真实 Node 产物和有意构造的重试片段核对尝试序列。Node 默认子进程隔离在该环境只报告文件级失败；转为同进程隔离并校验用例数量，获得三波 5、4、5 条实际用例。单文件抽取能恢复失败→错误→通过和错误→失败两条序列，重复行仍需运行级判决。[V0 输出](evidence/v0.txt)
- **V1** 增加按构建归并、同名冲突、缺测与未采集区分、JSON 原子保存和数量门禁。8 项自动化回归通过，验证报告在门禁超限时仍可重新读取。原始 XML 使用树解析，汇总按身份和运行创建完整矩阵，超大历史窗口尚无性能指标。该版本的评审记录见 [流程复核](REVIEW.md)。[验证日志](evidence/tests-v1.txt)

- **V2** 将评审提供的禁用→失败反例做成回归测试，并在真实 GoogleTest XML 上复现。修正状态属性判读后，2 次运行只计 1 次失败，`flaky=0` 的门禁由退出 1 变为 0。状态和子元素冲突时，JSON 保留二者。新增的兼容性测试也覆盖无属性空 testcase 通过。[V1 反例](evidence/googletest-v1.txt) · [V2 复现结果](evidence/googletest-v2.txt) · [10 项验证](evidence/tests-v2.txt)
- **V3** 真实 GoogleTest 的同一次执行可有两条失败断言。现在 `status="run" result="completed"` 中的多个 failure 计为一次失败，所有断言证据保留。还实际运行 Maven/JUnit 验证一次恢复和一次重试耗尽。[Surefire 输出](evidence/surefire-v3.txt)。24 次运行的压力试验验证了逐段写 JSON 的效果，3.12.14 Linux 本次峰值 RSS 从 111744 KiB 降至 44800 KiB，分类计数与 JSON 大小一致。[实测与复现](experiments/README.md) · [13 项验证](evidence/tests-v3.txt)

批次 20261201-68f0cdf3，P08，类别 C，负责人 `/root/p08`。独立目录 `retry-quarry--68f0cdf3--p08`。
