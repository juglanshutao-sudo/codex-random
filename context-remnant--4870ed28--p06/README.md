# 测试余迹 · Context Remnant

删除旧测试前，先看哪些源码行会失去最后一个执行见证。输入一份 coverage.py 上下文报告，或同一版本源码的多份 CI 分片报告，选择计划移除的上下文。每个源码行都能查到移除了哪些见证、还剩哪些、各来自哪个报告。

## 跑一遍

需要 Python 3.9+。下列命令使用仓库内实际采集的 JSON，无需安装依赖。

```sh
python -B run.py list examples/reports/full.json
python -B run.py impact examples/reports/west.json examples/reports/east.json \
  --drop-test 'test_tariff.py::test_rate[night]' --drop-test 'test_tariff.py::test_rate[storm]'
```

示例计算运费。去掉夜间和风暴两个测试，13 个可计数语句中，9 行仍有见证，2 行失去见证，2 行原本就没运行。第 4 行的附加费曾被两个待删测试共同执行，第 6 行仅有风暴测试，员工测试继续见证第 2 行的基础定价。第 10、15 行本来就缺少覆盖。第 18、19 行有排除标记或属于该排除块，单列显示。可以打开[源码](examples/source/tariff.py)、[分片与实跑报告](examples/reports/)及[逐行证据](evidence/impact.json)核对。

## 分析自己的报告

1. 用 pytest-cov 采集每个测试与阶段，例如 `pytest --cov=your_package --cov-context=test`。也可用 coverage.py 的静态或动态上下文。每个分片执行 `coverage json --show-contexts -o shard.json` 并保存报告。
2. 用 `list` 查完整名称及它见证的可计数行数。精确上下文用可重复的 `--drop '名称'`。pytest 节点可用 `--drop-test 'tests/t.py::test_x[参数]'` 同时选中对应的 setup、run 和 teardown。阶段前存在静态上下文前缀时，把前缀一并写进节点名。`--drop ''` 明确选择测试之外的空上下文。省略选择器得到原始基线。
3. 加 `--json -o impact.json` 保存。已有结果仅在本次分析全程成功后替换。加 `--fail-on-loss` 时存在损失返回 1，分析成功且未触线返回 0。参数、输入或写入出错返回 2，错误指出报告或文件；保留原输出，修正输入后重跑。

JSON 中 `lost` 的 `removed` 是失去的全部最后见证，`surviving` 的 `remaining` 列出剩余见证，`never` 表示输入报告范围内原先就缺少覆盖。上下文名映射到报告编号，每个编号附带来源路径、采集器版本与原始字节 SHA-256。分片没有列出的文件记入 `absent_from`，只对测量过的文件下结论。所有输入都没有测量的文件不会出现在结果里。

## 范围与取舍

报告须来自相同的源码、包含规则和行号体系。路径按报告中的字符串逐字匹配，生产端应统一工作目录。工具核对同名文件的语句及排除行集合。原始 JSON 缺少源码哈希，行号集合相同的代码变更只能由调用者依提交号或制品来源核对。执行轨迹可能随顺序、共享夹具、随机性变化。结果表示对已有轨迹做集合减法，最终删除测试要实际重跑；断言价值也不能由行覆盖推知。分支报告可作为输入，审计对象限于语句。

coverage.py 的可执行行号和上下文的物理行号可能不同，模块文档字符串也可能执行却不计入分母。V1 对物理行与可计数语句不一致的报告给出错误；适用于行号已对齐的 Python 文件。

## 验证与维护

```sh
python -B evidence/v0.py
python -B verify.py
# 独立重采集需 coverage.py，建议在虚拟环境安装
python -m pip install 'coverage==7.12.0'
python -B verify.py --fresh
```

重采集在临时目录中分别执行西、东、全体、仅保留员工测试四轮。两分片分别覆盖 10、9 行，全体覆盖 11 行，删后实跑覆盖 9 行。验证通过命令行逐行比较删后实跑的缺失与预演分类，并检查联合见证、跨分片替代、空上下文、未知选择、无上下文数据、行表冲突、路径别名写入保护和报告中缺失文件。[V0 核心试验](evidence/v0.txt)保留独立重跑的新增盲区结果。

## 需求与三个参照

以下均于 2026-12-02 实读。维护者可以用现有 HTML 点击单行查执行它的测试。删除一组测试时，还需跨文件、跨分片检查是否同时删掉该行的全部见证。这个问题来自已文档化的测试工作流，尚未做用户访谈。

| 参照与查看方式 | 借鉴与差距 |
| --- | --- |
| [coverage.py Measurement contexts](https://coverage.readthedocs.io/en/7.12.0/contexts.html)，实读文档、7.12.0 的 jsonreport.py 与 results.py，并运行采集器 | 保留空与静态、动态上下文；源程序将已翻译的行号及原始记录分开输出，需要专门验证多行映射。 |
| [pytest-cov Contexts](https://pytest-cov.readthedocs.io/en/latest/contexts.html)，实读插件文档及参数化示例 | 测试身份和执行阶段共同组成精确标签，参数中的中括号按文字匹配。工具只读取测量报告，采集仍由测试环境负责。 |
| [Testmon 的测试依赖分析](https://www.testmon.org/blog/determining-affected-tests/)，实读函数块与执行行示例 | 同样以执行证据建立关联。Testmon 从代码变化找应重跑的测试，本工具从拟移除的测试找源码行，保留报告出处；跨版本块识别由其他工作流负责。 |

负责人 `/root/p06`，批次 `20261202-4870ed28`。分析器、样例运费函数及测试均为本项目编写。运行工具为 Python 标准库；独立采集使用 [coverage.py 7.12.0（Apache-2.0）](https://github.com/coveragepy/coveragepy)。V1 的完整体验、证据和边界已就绪，独立审查由批次组织。
