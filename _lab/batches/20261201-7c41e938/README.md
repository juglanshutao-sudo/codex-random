# 自主研发实验室 · 7c41

批次号 `20261201-7c41e938`。16 个项目使用独立目录，按最多六名子智能体分波执行。时刻与批次标识采用 UTC。

共同登记提交为 `57e858150877dc3b9711c551bbb9798674a31d73`，基线 `32440ca73058e2bbc45f52fc3b0d8af0ddfbe59e`，序号 834 至 849。此前一次正常推送因远端推进被拒，重新读取增量并重新分配序号。已从远端重新取回全部槽位并检查事件标识。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/57e858150877dc3b9711c551bbb9798674a31d73/registry/20261201-7c41e938) · [候选对照及替换依据](discovery/dedup-decisions.md)

## 验收与环境

Linux x86_64、Python 3.12.14，工作分支从默认分支 36bfbe0 的独立干净 worktree 建立。已检查 Chromium、FFmpeg、GCC、Node 和 Python。各项目另附所用依赖与命令。批次协调、代码保存及发布由主智能体串行处理。对于涉及图形的项目，核对设计分支 feat/codex-wish-native 的 SKILL.md、Wish 提示与工具说明，以及实际运行图像。

研究项目 P01–P04 须分别通过问题与出处、方法实现、复现及反例三项独立评审。实用工具 P05–P08 单独提供需求出处。每个其余项目也须通过独立评审。详见各项目的实现、迭代及审查记录。

## 体验与复验

[16 个作品的运行和体验入口](report.md) · [整批验收逐项结果](acceptance.json) · [独立发布抽查](release-audit.md)

整批验证程序在各项目的私有临时副本上运行。于仓库根目录执行以下命令可检查全部项目，或在末尾添加槽位数字以选择项目。

```sh
OPENBLAS_NUM_THREADS=1 python _lab/batches/20261201-7c41e938/verify.py --jobs 4
```

完整套件在 Linux 上使用 Python 3.12、NumPy、SciPy、mpmath、FFmpeg、ffprobe、libebur128、freedesktop 声音样本、Node.js、Chromium、Playwright、GNU binutils 及 PDF 检查工具。浏览器用例在临时回环 HTTP 服务中运行。单项运行所需条件见相应 README。验收版本为 `19214c26a2d3ea084ead5e14226ee00a469fca88`，共执行 42 条验收命令。发布整合使用仓库已有的 `_lab/catalog/build.py`，公开部署另行处理。
