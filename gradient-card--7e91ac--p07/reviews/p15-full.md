# P15 独立端到端审查 · V1

审查人 P15，未参与该项目的设计和实现。取 V1 冻结提交 47bb36dcac9eb5cb79990cbe4579f7226d513ff5，在 /tmp/p15-review/p07 副本执行。范围包括公开采集、负例、错误和返回码；未下载完整图像或调用临床软件。

- `python -B -m unittest discover -s tests -v` 实测 9 项通过。公开样本命令显示 PASS，宽度 [31] 与 [31,31,31]，第 1 卷 low-b，第 2–31 卷进入 b=1000。故障输入退出 1，JSON 和证据文件逐字节一致。
- 优先修复压缩错误的分类。生成 `Path("bad.nii.gz").write_bytes(bytes.fromhex("1f8b0800000000000003") + b"\xff"*1024)`，以正常两张表加 `--image bad.nii.gz` 运行。抛出 zlib.error（invalid block type）、带 traceback 退出 1，与输入不可读应退出 2 的契约冲突。压缩错误应有短摘要，避免管线把不可评估样本计作已完成审查。
- 第二项负例：单卷 bval 填 `1_000`，bvec 为三行 1、0、0。实际输出 PASS、weighted 1000..1000。Python 的 float 接受编程语言数字分隔符，常规 ASCII 梯度侧车词法应明确允许的格式并报告坏词和原始卷号。加科学计数法和符号数对照。
- 形状不齐时保留宽度并停止逐卷分配，分壳锚定最小值，语义与 README 相符。完整方向坐标系与图像配对依赖外部元数据。建议改善受损图像头的可诊断性，并使 JSON 用户能按文件来源核对结果。

## V3 独立复核

复制冻结提交 d9f6bb90e0d405ccde44b16f9f371a7d82cad8ab 至 /tmp/p15-review/p07-v3。上述同一损坏 gzip 在 CLI 返回 2，只输出 invalid block type 摘要；同一 1_000 输入现在返回 1，指出卷 1 的 b 值为 invalid_number 并保留原词。对公开 31 卷执行 `python -B gradient_card.py samples/openneuro/run.bval samples/openneuro/run.bvec --volumes 31 --targets 1000 2000 --target-tol 50`，1000 唯一匹配 30 卷，2000 唯一匹配 0 卷并给出 target_without_unique_match，返回 1。重新运行全部测试 14 项通过。结论：两项 V1 反例修复，缺壳可追溯，接受该修订。
