# 执行环境替换与恢复记录

2026-12-02 05:09 UTC，主代理确认原 `/workspace/scratch/d530513807aa` 已不可见，exec 运行时也报告被替换。三个新负责人独立遇到了同一缺失路径。没有把它当作项目失败或新批次，也没有更换登记身份。

## 已核实的持久保存

工作分支 `lab/20261202-d5305138` 仍指向 `d93e2565cd5b1b334e6e398466f1ddda1c24565e`。其完整树 `a25f4704284e4a4ed771d4f580224b2714c520e1` 曾与原本地 `591965a40cb82e776d7f3324ad8d642f01fa451d` 比较相等。P01–P06 的 V1 源码、输入、结果和批次的 16 份项目约定均由此恢复到原路径。Designer 分支重新读取的提交仍是 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。

共同登记最初成功提交为 `c5d1c1c403fdc54e439498305f5ecaf6950990f3`，槽位顺序 1124–1139。后续进度事务 `ef764d1ad2e9ee7352dd03c333157c3d465bf6aa` 已成功并读回。题目、机制、负责人和目录不变，不重新占号。

## 不得直接算作当前文件的历史成果

替换前，P07、P08、P09、P13、P15 分别交回完整 V1；P01 另交回校准模型 V3；科研 A 对 P01–P04 实际运行了独立核验并给出范围内 pass。这些代理的交接消息是历史工作记录，但尚未确认推送的文件不能从旧消息直接当作现存交付。

原本地提交 `8dd59cc72f9042f33cde21861db50eb593be3917`、`1ad90f37db7f6c5b6afc789b189e6a99ec664218`、`cadbf92b56840142a512706724abc1bf5811205c` 没有获核实的远端分支保存。第三次检查点当时只开始了不可变二进制 blob 上传，没有创建并发布完整树或更新工作分支。其内容摘要不能替代远端文件证明。

## 恢复规则与继续工作

- 原负责人使用自己的原代码和工具调用上下文恢复未保存文件，并实际重新运行测试、示例和媒体导出。旧日志不得复制为新执行证明；不能逐字节恢复时明确记录新版本。
- 科研 A 的最终报告将重新绑定恢复后、深化后的实际版本，重新执行相关独立检查。旧的 pass 不自动批准新源码。
- P10、P14、P16 在恢复后的原目录继续首次实现；P11、P12 仍待按真实并发派发。所有项目仍由原身份负责，完成交付数量仍为 0。
- 先保存可复原的源码与配方检查点，再补较大的媒体和原始输出。明确区分文本检查点、完整快照和最终交付；最终仍须 16 项完整文件、独立评审、V3、公共索引和远端回读全部满足。

恢复后的 exec 使用 `shell="bash"`、`login=false`；必要时命令使用绝对路径。Python 3.12.16、NumPy、SciPy、Matplotlib、Pillow、ReportLab、mpmath 和 FFmpeg 在新环境重新确认可用。


## Second filesystem replacement — 2026-12-02T10:37:27Z

The original working directory was actually absent after the execution environment returned. This is distinct from the earlier orchestration-only resets. The same batch was restored from verified remote commit `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`; all sixteen production source directories survived remotely. Some unreferenced artifact uploads and the latest uncommitted independent review evidence did not survive locally. Their completion messages remain historical observations, not proof of present files. Original reviewers are restoring clearly marked historical summaries and performing fresh checks where evidence is needed. Original project/owner/claim identities are retained; no new claims were made.

The saved `review-freeze-232a981f.json` records the prior complete project tree and source fingerprints. Missing artifacts will be reproduced from preserved inputs; any byte identity claim requires a hash/tree comparison. Current branch equality alone is not evidence that all originally pending artifacts are present.
