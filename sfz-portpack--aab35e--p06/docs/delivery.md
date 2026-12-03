# SFZ 乐器交付包 · 交付与复验

从一个 SFZ 入口追踪映射和采样，校验收件卷上的路径，定位并恢复丢失的录音。

打包示例，然后运行 python3 sfzpack.py check studio.zip 核验收件。

[演示或可用原件](../docs/progress.md) · [验证材料](../examples/library/Keys/Studio.sfz) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
python3 sfzpack.py pack examples/library Keys/Studio.sfz studio.zip
```

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

扫描范围是支持的字面量路径及内置采样。实际播放器的扩展 opcode 与渲染听感仍由目标环境决定。

[实用软件终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-practical.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/practical-v1.md)。

## 立项依据

sfizz 用户以分立映射和不同采样路径说明了跨目录打包的实际情况。 [需求来源](https://github.com/sfztools/sfizz/discussions/1231)

[ToolQuill SFZ Auditor](https://toolquill.net/music-production/sfz-sample-keymap-auditor) · [Polyphone](https://www.polyphone.io/en/documentation/manual/menu) · [sfizz](https://github.com/sfztools/sfizz)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)

Linux 发送的同一个乐器 ZIP 已在 macOS 15 和 Windows 2025 上实际重开，两端恢复第三个采样后均通过全库存校验。两端与发送方记录了相同 SHA-256。[三系统日志](../../_lab/batches/20261202-aab35e60dc/runs/instrument-transfer.md)
