# 独立评审待开始

当前项目恢复版：1.0.1；状态：`implemented_pending_review`。

此目录尚无独立评审结论。负责人 `/root/p08` 完成实现、作者测试与视觉检查，但不能代替独立评审，也未自签通过。环境替换前的源码/日志不作为当前冻结源的验证依据。

根代理负责 Git 冻结和任务分配，提供当前 commit、项目 tree 与 `reviewed_source_sha256`。评审者必须依据 `_lab/batches/20261202-d5305138/briefs/REVIEW.md` 从实际固定源码及输出执行检查；首先打开图，不先阅读作者美学解释。需要重新运行完整用户路径、输入错误/保存重开、独立解析反例以及证书伪造或边界情况。

预备入口：

- `../../README.md`：运行方式与结果语义；
- `../owner-report.md`：负责人交接、真实验证与限制；
- `../../evidence/reproduce.json`：当前执行原始记录；
- `../../evidence/v0-results.json`：解析基准与负例；
- `../../demo/workbench.png`、`../../evidence/opposed-jaws/workbench.png`、`../../demo/comparison/comparison.png`、`../../demo/friction-scan/scan.png`：当前实际渲染；
- `../../wrench_fixture/verify.py`：不依赖 LP 矩阵的检查器。

未来评审报告保留真实身份、未参与实现声明、固定源版本、命令结果、问题稳定 ID 和复核状态。修复由原负责人完成，评审者不编辑生产源码。V2/V3 尚未完成。
