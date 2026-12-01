# 频域留白 · Spectral Void

在声音的时频图上用画笔移除一片频率，再试听被保留或被去除的成分。内置一段四秒合成乐句，零依赖运行。

## 使用

```sh
python3 -m http.server 3000 --bind 127.0.0.1
```

打开 `http://127.0.0.1:3000`。可载入浏览器支持的音频文件，选择笔刷半径，在图上拖动或触摸。键盘用户可聚焦画布，用方向键移动、Enter 落笔。可切换衰减和恢复，撤销最近 32 笔。播放选择原声、编辑成品或差分。保存项目包含重开所需 PCM 与掩膜。导出为 16 kHz 单声道 16 位 PCM WAV。

音频输入上限为 20 MiB 和 12 秒，在本地由 Web Audio 解码、降采样、混为单声道。频谱约为 31.25 Hz 每格，时间帧间距为 8 ms。掩膜针对有重叠的窗，同一格选区并非理想带通滤波。画布背景提供原始频谱，青色叠层表示消去区域。

## 机制与验证

512 点周期 Hann 窗，128 点跳距，实信号共轭对称，截取信号两边虚拟零扩展。用平方窗叠加作归一化。V0 验证全通重构、双音仅衰减低频保留高频及导出头和削波。V1 浏览器工作流、真实 Web Audio 输出、重开和导出字节一致性见证据。V2 已按独立评审修正自然结束和小屏操作布局，V3 新增实际音频时钟进度和减少动效模式。修订版独立复验待进行。见 [审查记录](REVIEW.md)。

```sh
node --test core.test.cjs
python3 -B browser_test.py
python3 -B transport_test.py
```

浏览器证据脚本依赖 Playwright 和 Chromium。示例为内部合成，没有第三方音频和外部请求。[桌面截图](evidence/desktop.png) · [窄屏截图](evidence/mobile.png) · [编辑后 WAV](evidence/edited-demo.wav)

## 参照

- Audacity 将选区扩展至频率轴并允许调整选区边缘。此处使用画笔路径、恢复和差分监听来检查操作。[Spectral Selection and Editing](https://manual.audacityteam.org/man/spectral_selection.html)
- SciPy 文档说明重叠相加的平方窗分母和 NOLA 条件，也提醒被修改的 STFT 未必有精确逆。本实现验证无编辑时边缘完整重构。[SciPy istft](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.istft.html)
- Web Audio 的 `decodeAudioData` 按音频上下文采样率重采样，`AudioBufferSourceNode` 为一次性播放源。本项目据此本地导入，并在试听时创建新源。[Web Audio API](https://www.w3.org/TR/webaudio/)
