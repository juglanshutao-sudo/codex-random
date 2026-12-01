# 批次主智能体整包复测

从提交 `7fb09c34bcd1a3a746821f6d0737ad874ee1885f` 单独导出批次与 16 个项目，在新目录执行 `python3 -B _lab/batches/20261201-891262b57f/reproduce.py --browser --out run-logs`。16 个项目共执行 29 次公开命令，退出码均为 0。每个项目的终端输出见 P01.log 至 P16.log，逐命令退出状态见 [summary.json](summary.json)。复测包含五个项目的真实 Chromium 操作。后续元数据、审查汇总和入口文字更新没有修改已复测程序。

各项目独立评审另有自己的固定提交、反例、科学计算与复验结论，见[批次作品与证据](../report.md)。
