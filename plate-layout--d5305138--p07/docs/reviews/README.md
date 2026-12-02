# 独立审查入口 — 当前待审

项目 `20261202-d5305138-P07`，作者 `/root/p07`，恢复 V1 版本 1.0.1。

**状态：等待根负责人冻结确切源码并派发独立评审。** 作者没有自行签署独立通过，也没有自行执行 Git。确切 Git 提交、评审者和评审报告由根负责人在交接后绑定；本文件不虚构这些标识。

## 审查目标

先阅读本项目 `README.md`、`docs/owner-report.md` 和批次 `briefs/P07.md` / `briefs/REVIEW.md`。产品是可复现 CLI 和图册；无浏览器验证。按冻结提交审查，勿以目录当前头部悄悄替代该版本。

建议独立检查：

- `python3 -m unittest discover -s tests -v`，以及 `scripts/reproduce.py` 的 5 个实际端到端案例。
- 手工推导容量不均衡的行/列目标；与空表、单占用行的 Cramér's V 分母区别。观察 `test_v0.py` 的独立 oracle。
- 预留/边缘/控制/固定单位交互、重复名、跨样本记录的处理内生物分组、不可行证明与搜索耗尽措辞。
- 阅读 `verify.py` 的独立物理孔遍历、候选校验及 CSV 全字段比对；它不导入 core/io。执行 `scripts/check_adversarial.py` 或自行构造“改内容再重算 SHA”的反例。
- 从 CSV 或 JSON 实际重开；检查手工候选选择的原因、父方案散列和更改后的选择策略；观察 `--force` 只删除上一份清单里的旧生成文件。
- 先直接打开 `evidence/preview-96.png`、`preview-384-detail.png` 与全部联系表再看渲染源码；查看中文 SVG/PDF 字形。渲染清单不是图像观察的替代品。
- 复核 `docs/v3-feasibility-probe.md` 与六个已知可行棋盘的失败证据；这是真实算法缺口，而不是新方法已完成的宣称。

## 已知范围和交接材料

五份当前冻结成品在 `examples/output-*`，执行摘要在 `evidence/v1-results.json`，全测试在 `evidence/tests-current.txt`，安装在 `evidence/installed-smoke.json`。源文件的内容清单将写入 `evidence/source-manifest.json`，以方便审查者验证待审代码与运行证据的内容对应；根负责人仍需绑定不可变 Git 目标。

本轮 Git 工作仅由根负责人负责。评审报告应包含准确源版本、真实操作、发现/严重性/复现路径和仍未验证的部分；发现后回派同一负责人修正，保留原始反例和新复验结果。
