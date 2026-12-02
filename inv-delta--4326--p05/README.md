# 文档失链预检 · Inv Delta

维护 Sphinx 手册时，同一个跨项目引用可能因为升级依赖而失去目标。Inv Delta 比较两个 Sphinx v2 符号库存，可只检查自己的文档依赖的精确键，并定位到引用所在的文件和行。运行于 Python 3.10+，实测 CPython 3.12.14，仅用标准库。

## 试一次依赖升级

```sh
python3 inv_delta.py examples/old.inv examples/new.inv --watch examples/watch.tsv
python3 inv_delta.py examples/old.inv examples/new.inv --watch examples/watch-repaired.tsv
python3 inv_delta.py examples/old.inv examples/new.inv --watch examples/watch.tsv --format sarif > result.sarif
python3 -m unittest discover -s tests -v
```

第一条返回 1。函数 harbor.open 消失，消费方手册有两个引用位置；工具找到了同类型、同原 URI 的新增函数 harbor.read，把它列为人工核查的候选。第二条换成修复后的关注清单，返回 0。类与同名函数分别比较。退出码 2 指输入或选项无效。默认仅阻断消失/不存在的目标，使用 `--fail-on loss-or-move` 也可阻断 URI 移动。输出支持人读文本、JSON 和 SARIF 2.1。关注表每行是制表符分隔的类型、完整名称、可选消费位置。[原始关注表](examples/watch.tsv) · [机器报告](evidence/harbor-watch.json) · [SARIF 输出](evidence/harbor.sarif)

## 复核两次实际的 Python 文档构建

```sh
python3 inv_delta.py examples/cpython/python-3.12.inv examples/cpython/python-3.13.inv --format json --fail-on never > full.json
python3 inv_delta.py examples/cpython/python-3.12.inv examples/cpython/python-3.13.inv --watch examples/python-watch.tsv --format json
```

两个库存各含 16,733 与 18,683 个目标。实测 586 个目标移除、476 个 URI 变化、2,536 个新增、15,671 个未变。旧库和新库的 SHA-256 及准确计数随报告保存。它们来自 Python 3.12 与 3.13 官方文档的 objects.inv，抓取于 2026-12-01 UTC。随附的两个二进制文件可离线重跑，官方地址会随文档维护更新。原始库存及许可说明在 examples/cpython，权利归 Python Software Foundation 与各贡献者。自制 Harbor 测试数据可用 examples/make_fixtures.py 重建。[完整快照统计](evidence/python-full-summary.json) · [3.12 原始出处](https://docs.python.org/3.12/objects.inv) · [3.13 原始出处](https://docs.python.org/3.13/objects.inv)

## 需求、参照和边界

- Sphinx 的 Intersphinx 在目标库存查找跨项目引用；文档给出了检查库存内容的工作流。此处增加两个发布版本之间按类型与限定名比较的能力。原生工具仍负责构建与解析下游文档。[Sphinx 官方文档](https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html)
- MyST 的跨引用文档描述域角色和严格构建诊断。这里保留完整域类型、重复消费位置和目标名，并向 CI 输出可定位的错误。动态生成的下游引用需要使用者补入关注表。[MyST 文档](https://myst-parser.readthedocs.io/en/latest/syntax/cross-referencing.html)
- sphobjinv 对 v2 的压缩正文、显示名与 URI 缩写有详细实例。读取器展开末尾美元符、验证 UTF-8 与 zlib 完整性，并保护合法名称中的空格。相同 URI 仅是可能迁移的线索。冲突重复定义会报错；本工具只支持 v2 格式。[sphobjinv 格式说明](https://sphobjinv.readthedocs.io/en/latest/syntax.html)

## 开发与复验

P05 负责人首先实际解压两份官方库存，核对记录列与实际数目（V0）。V1 加入 CLI、关注范围、可回读机器报告、策略退出码及损坏输入检查。独立评审发现一个有效标签名称中的“文字 数字 文字”会使解析器过早把普通单词当作域角色；V2 以完整角色和优先级识别边界并加回归。V3 加入 SARIF 的关注表行、消费位置与稳定指纹；下游仍须检查自身 CI 的展示方式。交付包含完整样本，以便复核无需依赖网络。[独立评审](../_lab/batches/20261201-43268cd3/reviews/P05-review.md)
