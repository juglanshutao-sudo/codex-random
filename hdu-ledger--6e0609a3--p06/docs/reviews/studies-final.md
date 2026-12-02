# P06 独立终审 · 通过

本人 `/root/review_studies` 签核 HDU Ledger 的常规传输审计、特殊尾部边界、多文件收据及输出错误处理。最终冻结提交为 `3641c40c55cd9c240c978628a686c9447c9f6d4c`。以下保留上一轮发现及该提交上的实际复验。

**修复复验。** 我从最终提交独立导出源码，执行 `python -B -m unittest discover -s tests -v`，13 项全部通过。再以独立 Python 子进程分别向已关闭读端的管道和 Linux 满盘测试设备 /dev/full 写入表格与 JSON。四种组合都退出 2，stderr 各有一行对应 errno 32 或 28；解释器结束时未出现二次错误。输入路径缺失也以 2 退出，并准确报告该路径。使用相同四输入复验多文件批次，四种状态各计 1、总退出 2，原先的特殊尾块仍在偏移 20160 给出严格范围内的失败。CFITSIO 对全部三个内置 HDU 的两项声明仍全部通过。原始审查意见已逐项关闭。

## 上一冻结版的诊断记录

以下记录绑定 V3 提交 `f9e593b0a515df18e6cc37676f9a604ce255f8fb`。

1. 在冻结副本实际运行 `python -B -m unittest discover -s tests -v`，12 项通过。运行 `python -B tests/reference.py examples/night.fits`，CFITSIO 的三个数据和仍为 983297、66、623180804，三个整单元和均为 4294967295，两项声明全部通过。
2. 初审的 os.pipe 读端先关闭复现，在表格输出与 JSON 输出中均准确返回 2。给正规样本末尾附加一个完整空格块时，仍在 20160 处停止。README 已明确对特殊记录权限及内容的不确定性。这满足初审的范围澄清。[FITS 4.0 §3.5](https://science.data.nasa.gov/sites/default/files/2026-05/fits-standard-version-4-le.pdf#page=11)
3. 用四种不同状况共同生成批次 JSON。截尾的标准输入、缺失路径、缺 DATASUM 的真实 Kepler 文件、通过的内置文件按原序得到 failed、io_error、unverified、verified 各 1 次，总退出 2；后续文件继续完成。
4. 本人另将正常的短文本报告和短 JSON 报告写到 Linux 的标准满盘测试设备。执行 `python -B hdu_ledger.py examples/night.fits > /dev/full` 及 `python -B hdu_ledger.py --json examples/night.fits > /dev/full`，两次最终都返回 120。stderr 先报告 errno 28，随后 Python 结束时重刷同一缓冲区再次失败。预期为 README 说明的输出 I/O 错误状态 2。建议将结束时阻止再次刷新的处理覆盖输出阶段的一般 OSError，并保留输入打开失败的原有诊断。需要针对修复提交再次执行两条命令。
