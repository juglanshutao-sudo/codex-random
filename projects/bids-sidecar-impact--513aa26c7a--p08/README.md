# 侧车溯源簿

研究数据管理员准备修改一份共享 BOLD JSON 时，可以用本工具核对每个采集实际会读到什么值、值来自哪份文件，以及哪些采集有下层覆盖。命令只读取元数据和文件名，所有更改先在内存中演练。

## 演示

需要 Python 3.9 或更高版本及标准库。在本项目目录运行下列命令。提案文件包含目标 sidecar 修改后的**完整 JSON 对象**，目标路径相对于 raw 根目录。输出目录应为尚未存在的路径。

```sh
python3 -B impact.py examples/raw task-rest_bold.json examples/proposal.json --key RepetitionTime --out /tmp/bids-preview-first
python3 -m json.tool /tmp/bids-preview-first/impact.json
```

| 采集 | 修改前 → 修改后（秒） | 原因 |
|---|---|---|
| acq-default | 1 → 2 | 直接从根层读取 RepetitionTime |
| acq-longtr | 3 → 3 | 根层变化被 func 下的本地 sidecar 覆盖 |

去掉 `--key` 可核对所有顶层键。两份采集的 EchoTime 均为 0.04 秒。去掉 `--out` 可仅在终端阅读。已有的完整样例可直接打开 [CSV](evidence/v1/example/impact.csv) 和 [JSON](evidence/v1/example/impact.json)。

## 预演侧车改名或移动

同一份 JSON 上移一级，可能让原本仅读取根层参数的其他扫描也继承这份文件。在下面的演示中，提案与原件内容完全相同。将 longtr 局部侧车移动到参与者层，并删掉文件名中的 acq-longtr 限定，适用采集数从 1 扩至 2。默认采集的 TR 由 1 秒变为 3 秒；longtr 的 TR 仍为 3 秒，生效来源路径改变。

```sh
python3 -B impact.py examples/raw sub-01/func/sub-01_task-rest_acq-longtr_bold.json examples/move-proposal.json --move-to sub-01/sub-01_task-rest_bold.json --out /tmp/bids-relocation-first
```

移动仅在内存预演。新路径须位于已有普通 raw 目录，且未被其他文件占用。一次计划支持一个已有侧车及一个新路径，可以同时修改 JSON 内容。报告分别计算两版候选组；以 groups/after_groups 与 target_applies/after_target_applies 查看原件与提案各自适用范围。两版任一侧发生同层冲突，该扫描为 ambiguous，conflict_transition 区分 introduced、resolved、persistent；解析成功的另一侧保留完整键链。退出码 1 也覆盖移动后已消除冲突的情况，因为此前的值无法唯一确定。[扩大范围样例](evidence/v3/broaden/impact.csv) · [引入冲突样例](evidence/v3/conflict/impact.json)

## 读报告

CSV 每行对应一份采集与一个键，两列 chain_json 的最后一项给出生效来源和有效值。空数组表示该键不存在，链中出现 value 为 null 表示该键明确存在。JSON 还保存输入 sidecar 的完整解析对象和原文件 SHA-256、提案及其 SHA-256、逐采集候选分组、编辑键与分类计数。所有来源字段均为相对路径。

| outcome | 判据 |
|---|---|
| value_changed | 生效值改变，或该键出现、消失 |
| source_only | 生效值相同，最终来源改变 |
| protected | 该键在目标文件发生编辑，生效值和来源均被下层覆盖保护 |
| unchanged | 目标适用，该键的值和来源保持一致 |
| out_of_scope | 目标对该采集不适用 |
| ambiguous | 同一目录有多个适用 JSON，保留候选分组并停止推断整份采集 |

扫描汇总优先显示歧义、值变化、仅来源变化、覆盖保护。按键模式仅按所选键汇总；JSON 的 edited_keys 始终列出整个提案的改动。歧义行的两版键链留空，原件和提案仍可在 JSON 中回查。退出码 0 表示已算出结论，1 表示结果含歧义，2 表示输入或导出失败。

## 范围与依据

采用 BIDS 1.11.2 规则 2、4、5。对每个 raw BOLD，先查祖先目录和当前目录中 suffix 为 bold、文件名实体键值均匹配的 JSON，再从根向下对顶层键求覆盖链。嵌套对象整体替换。原理示例中的共享 TR 与局部 TR 例外构成本工具的需求依据，也给出可手工核对的预期。[BIDS 规范及例 1](https://bids-specification.readthedocs.io/en/v1.11.2/common-principles.html#the-inheritance-principle)

BIDS Validator 说明了从数据文件回溯祖先并合并 sidecar 的机制；PyBIDS 的 BIDSLayout.get_metadata 提供解析后的元数据。本工具针对保存前的单文件替换，成对导出修改前后的来源链，并列出同层冲突。[Validator 原理说明](https://bids-validator.readthedocs.io/en/stable/validation-model/inheritance-principle.html) · [PyBIDS 接口](https://bids-standard.github.io/pybids/generated/bids.layout.BIDSLayout.html)

- 支持 `sub-*/[ses-*/]func/*_bold.nii[.gz]` 和从该目录至根的适用 JSON。要求根目录含 dataset_description.json，影像可为空占位文件。忽略衍生目录、其他 datatype 和其他 suffix。文件名实体按字面值匹配。该程序聚焦继承规则，不执行完整 BIDS schema 验证。
- 仅处理实际目录与常规文件，遇到候选符号链接文件会报告错误。不遍历符号链接目录。建议在静态 raw 树上运行；多文件读取不是数据库快照。UTF-8 JSON 中重复键、非有限数或顶层非对象会产生错误。小数使用 Python 双精度，适用于通常的 BIDS 参数精度。
- 测试数据采用规范例 1 的 BOLD 文件名、目录关系及参数，所有影像为空，新增用例为临时生成的合成数据。三个参考资料只作行为依据，未打包其软件或文档。运行仅需自有或已获读取权限的数据。本项目不含患者记录，未在真实采集设备或临床数据集验证。
- 与已有像素窗函数和切片几何项目的差别在于，本项目直接处理继承路径和键值，不分析影像内容。

## 验证与版本

```sh
python3 -B evidence/v0/check.py
python3 -B verify.py
python3 -B verify_move.py
python3 -B evidence/v2/index_probe.py --expect-diagnostics
sha256sum -c evidence/v3/sha256.txt
```

[开发记录](HISTORY.md)列出 V0 至 V3 的检查命令及剩余工作。[测试原始输出](evidence/v1/tests.txt)给出各项 CLI 回归的实际结果。

## V2 · 诊断索引拼写

终端 ZERO MATCH 和 JSON 的 target_diagnostic 显示精确命中数、目录范围内/外扫描数、实体差异计数。同一份扫描可计入多种实体差异。INDEX SPELLING 仅列出所有差异都属于 run、echo 数字补零的扫描，逐项给出目标和影像的原始拼写；有部分精确匹配时仍会列出混写。sub、ses、task 都按标签分别处理。分类继续使用字面匹配，近似项供管理员核对命名。

`python3 -B evidence/v2/index_probe.py --expect-diagnostics` 会生成一次三扫描演示。安装了可选 PyBIDS 0.22.0 的环境可追加 `--pybids`。实测同一个 run-1 sidecar 对 run-01 图像，PyBIDS 能取出 RepetitionTime；另一个 task 和写成 sub-1 的参与者均未命中。比较模式使用空影像并关闭文件名验证，核对的是元数据继承。两种工具对索引混写的差别应在移交数据前处理。[对照输出](evidence/v2/after.txt)


在有 PyBIDS 0.22.0 的环境运行 `python3 -B verify_move.py --pybids`，可对照真实文件树读取结果。该脚本复制两个临时 raw 目录，在其中一个实现移动，比较每个扫描的两版有效元数据。实测四次 get_metadata 与预演一致；来源路径与链另用已物化树的独立重读及手写预期校验。PyBIDS 的安装属于开发验证，应用本身无外部依赖。[实测记录](evidence/v3/pybids-move.txt)
