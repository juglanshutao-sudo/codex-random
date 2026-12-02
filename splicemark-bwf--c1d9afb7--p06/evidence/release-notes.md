# V2 / V3 工程记录

作者 /root/p06。独立方法审查的 V1 快照为 0b14b7b。针对 M06a/M06b 的复现、修正与作者复测如下。独立复验结论由批次评审另行记录。

| 阶段 | 改动及实测 | 剩余边界 |
|---|---|---|
| V2 · M06a | V1 在 N=1073741654 时误拒。计划和写入现在调用同一头部编码器，实际 RIFF size 字段为 670 + 数据长度 + 奇数长度填充。用两个各含 1 帧的单声道 50 kHz PCM16 BWF 生成计划，N=1073741654…1656 均通过；1657 溢出，返回 2。 | 只生成边界计划，没有实际写出 4 GiB 测试文件。 |
| V2 · M06b | V1 的测试在内核文件上限触发时观察到了半成品。私有同级目录完成输出后，Linux 以 renameat2 的 RENAME_NOREPLACE 发布。接收 SIGXFSZ 停住真实写入进程，强杀后最终路径仍不存在，原命令重试产生 3600682 字节完整文件。两个写者竞争返回 0 和 2。 | SIGKILL 遗留未发布的临时目录，试验只覆盖进程中断。 |
| V3 · 源录音核验 | verify 重读原始 bext 和 PCM，并从已导出的文件反向逐声道比较。归档样本的三声道 PCM 为 297000 字节。一个闰日跨午夜测试覆盖 81001 个三声道 PCM24 样本帧。翻转最后一个声道的值后，命令定位至输出 81000 帧 3 声道、来源 14000 帧。另一项在修改音频后同步伪造清单的 PCM 摘要，仍检测出不同。 | 核验所选样本与时间语义；裁掉的原件部分不包含在交集的证明范围。 |

V2、V3 在 Python 3.12.14/Linux 上运行。V2 首轮回归 9 项，V3 全量 16 项。归档的 V1 WAV 和 map.json 均保留，当前 verify 可直接打开。示例两段来源摘要的独立检查可用以下命令复现。两条结果的顺序对应存档 boom、room。

```sh
python3 -B -m unittest -v
python3 -B splicemark.py verify demo/overlap demo/inputs/boom.wav demo/inputs/room.wav
ffmpeg -v error -i demo/inputs/boom.wav -af 'atrim=start_sample=6503:end_sample=39503' -c:a pcm_s24le -f hash -hash SHA256 -
ffmpeg -v error -i demo/inputs/room.wav -af 'atrim=start_sample=0:end_sample=33000' -c:a pcm_s24le -f hash -hash SHA256 -
```

[evidence/v2-from-v1.patch](v2-from-v1.patch) 与 [V2 快照摘要](v2-checkpoint.sha256) 可从 V1 项目源码重建 V2 生产代码和测试。在 V1 项目的临时副本中用 `patch -p1 < /path/to/v2-from-v1.patch`，再运行 `sha256sum -c /path/to/v2-checkpoint.sha256`。
