# 独立评审待复核

当前项目版本：1.1.0（V3 已实现）；状态：`implemented_pending_review`。

此目录尚无独立评审结论。负责人 `/root/p08` 完成实现、作者测试与视觉检查，但不能代替独立评审，也未自签通过。环境替换前的源码/日志不作为当前冻结源的验证依据。

根代理负责 Git 冻结和任务分配，提供当前 commit、项目 tree 与 `reviewed_source_sha256`。评审者必须依据 `_lab/batches/20261202-d5305138/briefs/REVIEW.md` 从实际固定源码及输出执行检查；首先打开图，不先阅读作者美学解释。需要重新运行完整用户路径、输入错误/保存重开、独立解析反例以及证书伪造或边界情况。

预备入口：

- `../../README.md`：运行方式与结果语义；
- `../owner-report.md`：负责人交接、真实验证与限制；
- `../../v3/evidence/reproduce.json`：当前 V3 执行原始记录；
- `../../evidence/v0-results.json`：解析基准与负例；
- `../../demo/workbench.png`、`../../evidence/opposed-jaws/workbench.png`、`../../demo/comparison/comparison.png`、`../../demo/friction-scan/scan.png`：保留的 V1 渲染；
- `../../wrench_fixture/verify.py`：不依赖 LP 矩阵的检查器。

未来评审报告保留真实身份、未参与实现声明、固定源版本、命令结果、问题稳定 ID 和复核状态。修复由原负责人完成，评审者不编辑生产源码。V3 已实现、待独立复核；尚未声称 V2 修复或最终独立评审完成。

## Current V3 review target

Read `../../v3/docs/design.md`, `../../v3/docs/results.md`, `../../v3/evidence/reproduce.json` and the current owner report. First open `../../v3/demo/edited/adaptive.png`, `../../v3/demo/budget-limit/adaptive.png`, `../../v3/demo/bench/adaptive.png`, `../../v3/demo/study-comparison.png`. Independent replay is `python -m wrench_fixture.replay DESIGN CERTIFICATE`; its implementation imports no production LP/support algorithm. The small reference oracle `v3/oracle.py` imports no production modules.

The earlier initial review's unpushed raw reports/logs were lost in a second filesystem replacement. They are not fabricated here. Root will assign a fresh actual final check on a current immutable commit/tree/source digest. V3 author execution and exact arithmetic arguments remain subject to that review.
