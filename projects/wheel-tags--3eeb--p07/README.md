# 轮包择验

把待交付的 Python wheel 目录和目标环境的有序标签交给 CLI，得到逐目标、逐版本条件的覆盖矩阵。发布维护者可以在复制离线介质前发现缺少的架构、错过的新版本，以及实际会优先选中的构建。

需要 Python 3.10+ 和 packaging 26.3；本次验证使用 CPython 3.12.14。以下命令均在本目录运行。可先在联网环境执行 `python -m pip install -r requirements.txt`；隔离环境可通过公司 wheelhouse 提供同一依赖。

## 用示例完成一次验货

```sh
python wheel_tags.py check --inventory examples/wheels.txt \
  --target examples/linux-x64.json --target examples/windows-x64.json \
  --target examples/mac-arm64.json --target examples/linux-arm64.json \
  --require 'MarkupSafe>=3' --require 'MarkupSafe==3.0.2' --require 'packaging==24.*'
```

这次应报告 **9/12**。Windows 清单只含 MarkupSafe 3.0.1，宽松条件通过，精确锁定 3.0.2 留空。Linux arm64 缺两格；通用 packaging 24.2 覆盖四个目标。命令有空缺时退出码为 1。加 `--explain` 可看候选为何被排除，加 `--format json > audit.json` 保存全部候选、命中标签和优先序号。Windows 的输出会标出有更高的 3.0.2 却缺 Windows 标签；逐文件解释给出最近的一对实际标签和不同的维度。例如，Linux x64 包与 Windows x64 目标仅在 platform 上不同。可以用现成的 [JSON 报告](evidence/final-report.json) 对照结果。

## 用自己的目录

在可运行的目标解释器上采集，再把 JSON 带回验货机。目标名由你指定。

```sh
python wheel_tags.py capture production-linux > production.json
python wheel_tags.py check --wheelhouse ./wheelhouse --target production.json \
  --require 'MarkupSafe>=3,<4' --require 'packaging~=24.0' --explain
```

wheelhouse 只扫描当前层的 .whl 文件。也可用每行一个文件名的 UTF-8 清单，空行和以 # 开头的行忽略，重复文件名合并。每个目标 JSON 含 name 和 tags；tags 是从最优到最低的完整三元组数组，每项只写一个标签。可重复传入 --target、--require。同一项目可同时检查多个版本条件。

按 PEP 440 比较合格发行版本，优先新版本；同版本取目标序号最小的标签，再取最大的 wheel build 数元组；完全相同则按文件名字典序。默认只选正式版和条件明确启用的预发行版，`--pre` 允许所有满足条件的预发行版。名字规范化按 PyPA；条件支持项目名加版本表达式。错误输入退出 2，全部覆盖退出 0。

## 能力边界与验证

结论是文件名所声明的标签覆盖。没有打开轮包、读取 METADATA、校验内容或递归解析依赖。Requires-Python、缺少动态库、损坏或重命名的文件仍可导致实际安装失败。Linux 示例代表指定的一组兼容标签；采集生产主机可避免误用样本假设。

```sh
python evidence/probe.py
python -m unittest -v
```

实测另取清单中的五个原始轮包，核对 PyPI 的 SHA-256 后，以 pip 26.2.2 的离线 download 对照十二个目标条件。九次选中的文件名和三个空缺全部一致。把这五个包放进同一目录后，可运行 `python evidence/compare_pip.py ./wheelhouse` 重做。[实测文件散列与十二格输出](evidence/pip-parity.json)

[需求来源与三项参照](SOURCES.md) · [阶段实测](evidence/iterations.md) · [样本清单](examples/wheels.txt)

项目负责人 P07；源码入口为 wheel_tags.py。命令行程序在本地运行，无在线索引和服务调用。
