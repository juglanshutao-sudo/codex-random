# 完整检查点的无损保存

V3 配对检查点包含两套 float64 染料与共享流场。原始 NPZ 约 17 MB；当前 GitHub connector 的单次请求体上限为 16 MiB，base64 编码后无法直接上传。实际失败是 HTTP 400 请求体大小限制，不是检查点或实验失败。

Git 保存每个原始 NPZ 的 6 MiB 分片及 `*.npz.parts.json` 清单。清单绑定每片大小、SHA256、顺序以及完整原始文件的大小与 SHA256。**只是切分原始 ZIP 字节，没有重新压缩、量化、改数组或修改检查点包络。** `outputs/v3/checkpoints/*.npz` 是可从这些已跟踪内容重建的运行缓存。

在项目目录中，首次克隆后执行：

```bash
python3 tools/checkpoint_parts.py restore
python3 -m tidal verify-comparison --output outputs/v3
```

恢复逐片和整体核对哈希，流式写临时文件，再以不覆盖已有路径的原子操作发布。已有原始文件完全相同时核对后保留；已有不同内容、符号链接、缺片、错序、大小错误或哈希错误时拒绝，不会覆盖外来文件。

只验证分片而不产生 NPZ：

```bash
python3 tools/checkpoint_parts.py verify
```

向独立目录恢复以检查原始字节：

```bash
python3 tools/checkpoint_parts.py restore --output-directory restored-checkpoints
```

完成新的分段后，作者可对已经关闭的完整检查点执行 `pack`。不要对正在写入的文件打包。清单和分片是完整交付内容，恢复工具只依赖 Python 标准库；运行实验仍使用原有 NumPy/SciPy 依赖。

这项包装是传输环境适配，不计作数值方法或 V3 科研改进。实验来源绑定、原始状态哈希和原始分段记录保持不变。实际恢复与故障验证保存在 `evidence/v3/checkpoint-transport-verification.json`。
