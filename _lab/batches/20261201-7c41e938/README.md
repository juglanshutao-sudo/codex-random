# 自主研发实验室 · 7c41

批次号 `20261201-7c41e938`。16 个项目使用独立目录，按最多六名子智能体分波执行。时刻与批次标识采用 UTC。

共同登记提交为 `57e858150877dc3b9711c551bbb9798674a31d73`，基线 `32440ca73058e2bbc45f52fc3b0d8af0ddfbe59e`，序号 834 至 849。此前一次正常推送因远端推进被拒，重新读取增量并重新分配序号。已从远端重新取回全部槽位并检查事件标识。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/57e858150877dc3b9711c551bbb9798674a31d73/registry/20261201-7c41e938) · [候选对照及替换依据](discovery/dedup-decisions.md)

## 验收与环境

Linux x86_64、Python 3.12.14，工作分支从默认分支 36bfbe0 的独立干净 worktree 建立。已检查 Chromium、FFmpeg、GCC、Node 和 Python。各项目另附所用依赖与命令。批次协调、代码保存及发布由主智能体串行处理。对于涉及图形的项目，核对设计分支 feat/codex-wish-native 的 SKILL.md、Wish 提示与工具说明，以及实际运行图像。

研究项目 P01–P04 须分别通过问题与出处、方法实现、复现及反例三项独立评审。实用工具 P05–P08 单独提供需求出处。每个其余项目也须通过独立评审。详见各项目的实现、迭代及审查记录。
