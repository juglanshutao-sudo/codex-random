# 工作场景与资料

均于 2026-12-01 实际查阅。此工具服务于整理实录乐器音色的制作者：确定持续段、把循环和调音写入可移交的 WAV、复查声音和厂商数据。

- 在 MBSI 2023 年 1–2 月期的 Ariston 项目记录中，作者将风琴的少数采样音用 Audacity 补齐，随后给 WAV 添加循环和释放标记，才能在 GrandOrgue 使用。这里交付一份可回放、可重新检查原样本字节的循环文件。释放标记沿用输入，不创建 cue。[原始工作纪实，第 305–311 行附近](https://mbsi.org/plaintextjournal/volume-69-no-1-january-february-2023/)
- Korg《Sample Builder Operation Manual》“Prepare your samples / Prepare your key mapping”说明了乐器制作者的下游流程：软件能导入现成循环，并按内嵌根音分配键盘。由此选择在 WAV 内写根音和循环；硬件导入效果没有实机认证。[Korg 官方手册，第 4 页](https://storage.korg.com/korgms/support/Sample_Builder/Sample_Builder_OM_E.pdf#page=4)

| 参照 | 查了什么 | 本项目对应能力与差距 |
| --- | --- | --- |
| [GrandOrgue LoopAuditioneer](https://github.com/GrandOrgue/LoopAuditioneer) | Features 的手动循环、实时试听、音高小数和位准确保存；该软件用于虚拟管风琴音色制备 | 可导出循环试听、精确保留音频与 32 位调音字段；图形波形、自搜接缝和交叉淡化由音频编辑器承担。 |
| [libsndfile](https://libsndfile.github.io/libsndfile/command.html#sfc_get_instrument) | SFC_GET_INSTRUMENT 的根音、循环次数、方向、起止以及固定的 16 项接口 | 本工具读取 RIFF 原字段和所有循环，保留厂商扩展；对其他文件格式的支持比该库窄。 |
| [SFZ Format](https://sfzformat.com/opcodes/loop_end/) | loop_end 为包含端点；播放器缺省使用文件的第一个循环；编辑器的索引偏移会造成末帧越界 | JSON 显式包含结束帧、支持末帧并检查文件长度；多循环需明确选取。 |

V3 按 Microsoft 的格式定义读取扩展头、有效位宽与声道掩码；另用 libsndfile 1.2.2 回读实例，观察它以 43103 作为右端输出，RIFF 原始含端帧为 43102。[WAVEFORMATEXTENSIBLE 结构](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatextensible) · [独立读取结果](evidence/readback.json)

## 示例与授权

长笛音频来自 Versilian Studios LLC 的 VS Chamber Orchestra 2 Community Edition，采用 CC0-1.0。样本版本为仓库提交 440300901dfe9275fd84e0b7763af1f8443ae62e，文件名 LDFlute_susNV_A3_v1_1.wav，原始 SHA-256 为 6fc8d707afddfaaf3003551b95a83b52f514adbe488bfea1c8c5250080a07278。保留原录音前 66,150 帧、fmt 和原始 bext，附加带 0xe7 填充的私有 xtra 块做字节探针。未重采样或改变 PCM 数值。原文件名的八度标法保留，测得主要频峰约 440 Hz，例子设置 MIDI 69。instrument.wav 和 audition.wav 是编辑与试听的派生件，同用 CC0。[授权说明](https://versilian-studios.com/vsco-community/) · [精确源文件](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/Woodwinds/Flute/susNV/LDFlute_susNV_A3_v1_1.wav) · [CC0 全文](https://creativecommons.org/publicdomain/zero/1.0/legalcode)

程序、测试和文档由本项目原创，按 [MIT 许可证](LICENSE) 提供。参照项目的代码与文字未复制入项目。
