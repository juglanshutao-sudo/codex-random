# 潮汐从灶台来

两个人隔着一条声道工作。左边的船工收缆、叩桩、放链，右边的家人抽屉、擦案、下米。最后，一高一低的两声轻响让船靠了岸，也让饭上了桌。作品长 **2 分 54 秒**，没有对白。六次手势用的都是同一份自制干声。

[立体声合演 WAV](audio/duet.wav) · [左场 WAV](audio/harbor.wav) · [右场 WAV](audio/galley.wav) · [单声道 WAV](audio/mono.wav)

## 怎么听

在项目目录执行下列命令，打开终端输出的本机地址。播放器不连接外部服务；用 Ctrl+C 退出。

```sh
python3 -B src/serve.py
```

戴上耳机，选“独听左场”并按播放。想知道两边如何借用同一个声音，可按“抽”从 00:15 起听，再按“独听右场”，时间线会继续向前。要精确比较，切换后再按同一个手势。独听版本会把所选场景居中播放。立体合演把左场送入左耳、右场送入右耳。单声道播放左右声道的算术平均。两轨图是每轨 500 个时间窗的均方根包络；纵向做了平方根压缩，以显示安静处的变化。浏览器键盘可用 Tab 选中控件，方向键调时间。

[桌面监听台](evidence/v3/main/desktop.png) · [手机暂停画面](evidence/v3/main/mobile.png) · [播放器入口](index.html)

## 匿名对听

直接进入“六段声音”，选一段，按任意顺序播放 A、B，写下想到的地点、动作和共同声音，也可留空。两轨都自然播完后，可以继续听其他段，或确认结束盲听。确认会锁定全部六段的首次原话，再开放本段演出谱和等时干声。稍后的想法可写进单独的补记。导出的 JSON 按全局顺序列出实际播放的匿名文件、播放进度及实收指纹。播放器会在解码前核对完整文件，截断或换错的片段可以在原页重试。已复验入口为本机 HTTP 服务。邀请首次听者时直接给匿名地址。[正序](listen.html?order=ab) · [反序](listen.html?order=ba) · [主持人操作单](evidence/v3/listening.md) · [R1 核验与复现](evidence/r1/README.md)

18 个片段由成品截取并施加常量增益。每组三个候选按 BS.1770 综合响度匹配，目标通常为 −24 LUFS，第 4 段为真峰值余量下调至 −24.68 LUFS。实际解码复测最大组内差 0.06 LU，最高真峰值 −1.50 dBTP。听觉上的响度仍取决于频谱与听者。完整母带和三声部分解保留可逐样本核对的干声；仅对听片段使用上述匹配增益。[逐段响度及增益](audio/windows/levels.json) · [最终 FLAC 读回](evidence/v3/windows.json)

厨房版的点火、刀落案板、近锅气泡、勺沿碗缘和叉碰盘面组成了 19 个新事件。固定 CLAP q8 对 17 段各十秒的二选一分类中，厨房版判为厨房从 V1 的 5/17 降为 V3 的 4/17，平均厨房分数从 0.362 降为 0.276；两版海港均有 17/17 判为海港。这项模型测量没有显示厨房辨识改善。成品六窗的场所辨认与共同动作识别仍待人体试听。

## 演出谱

|锚点|秒|起点帧（48 kHz，从 0 数）|左场 / 右场|
|---|---:|---:|---|
|抽|18.00|864000|粗缆过桩 / 拉开蒸屉|
|扣|44.50|2136000|舱扣落槽 / 锅盖转正|
|拭|71.25|3420000|收湿帆 / 擦净案边|
|敲|96.75|4644000|岸上接手 / 木勺叩盆|
|倾|128.00|6144000|余链滑尽 / 筛米入锅|
|合|166.50|7992000|靠岸铃 / 两碗相碰|

作品分为起手、换手、落定三幕。码头场用起伏水声、远船号、鸥鸣、柴油机和木板步声建立水面尺度；厨房场用切菜、倒水、煎炒声、水壶和近距离瓷器碰响围成室内。背景事件的距离用增益和早期反射塑造。左场反射间隔 137 与 283 毫秒，右场短反射 23 毫秒。干声直接加在整数环境轨上，不经过这些反射。每个锚点前后给环境轨留出渐变空间。

[两场完整调度及三幕脚本](scores/performance.json) · [六份源 WAV](audio/source/) · [共享时间码、样本数与 PCM 指纹](audio/anchors.json) · [共享干声 FLAC](audio/stems/shared.flac) · [左场环境 FLAC](audio/stems/harbor-context.flac) · [右场环境 FLAC](audio/stems/galley-context.flac)

## 从源码重做

监听现成文件只需 WAV 播放器，或 Python 3 和现代浏览器。离线合成用 Python 3.11+、NumPy、SciPy 及 PATH 中的 FFmpeg。测试环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。依赖安装好以后，生成过程不需要互联网。

```sh
python3 -m pip install -r requirements.txt
python3 -B src/render.py --create-sources rebuilt-input
python3 -B src/render.py --sources rebuilt-input --score scores/performance.json --out rebuilt
python3 -B tests/verify.py --project rebuilt
python3 -B src/serve.py --root rebuilt
```

第二个命令重制六个 48 kHz、16 位的单声道源样本，第三个命令按调度输出完整监听目录。也可以跳过第二个命令，将第三个命令的输入改为随附的 audio/source。选择新的输出目录可保留现成制品。源码用固定种子做带通噪声、短促接触、衰减模态和缓变音高等合成；没有采样外部录音。经实测，此环境从空目录复建的 37 个发布文件 SHA-256 均与成品一致。不同 FFmpeg 版本可能产生不同的 FLAC 容器字节，可用 PCM 验证命令核对内容。[复建指纹](evidence/v3/rebuild.json)

## 验收与局限

|问题|本次实际验证|
|---|---|
|两处是否真的用了同一份声音？|FFmpeg 解码 FLAC 后，两个独听 WAV 各减对应环境轨，全段 8,352,000 帧的残差分别与共享干声逐样本相等，最大误差 0。再将六个片段与各自源 WAV 核对，指纹与起点吻合。[数值](evidence/v3/audio.json)|
|合演与单声道能否还原？|合演左右各自等于相应独听 WAV。单声道每帧等于左右均值四舍六入五成双取整。两轨整段相关系数 0.07923，综合响度 −21.6 LUFS，真峰值 −5.1 dBTP。[测量](evidence/v3/loudness.txt)|
|播放、切换、跳转是否工作？|Chromium 156 经本地 HTTP 实际播放、暂停、切场、键盘跳转、折叠演出谱和缺失媒体错误提示；375 像素屏无横向溢出。另以 ffplay 播放两段完整 V0 和 V1 的 163–172 秒，经 SDL 虚拟输出设备回采，对齐后与源 PCM 完全相同。[播放器](evidence/v3/main/player.json) · [回采](evidence/v3/playback.json)|
|声音能否让听众稳定认出两个场所？|工单已交接六人 V0 匿名参与和主持材料。V0 的两段 20 秒音频与成品六窗是不同刺激。本轮只核验播放器，成品人体试听待验。[A 段](evidence/v0/A.wav) · [B 段](evidence/v0/B.wav) · [盲听方案](evidence/v0/protocol.md)|

复验命令如下。播放器自动化额外使用 Python 的 playwright 包与 PATH 中的 chromium。回采用 ffplay，写入临时虚拟音频设备；输出测试后自动清理。下列命令的输出放在新的 check 目录。

```sh
mkdir -p check
python3 -B src/trial.py check/trial
python3 -B tests/verify.py --out check/audio.json
python3 -B tests/rebuild.py --out check/rebuild.json
python3 -B tests/capture.py --out check/playback.json
python3 -B tests/player.py --out check/browser
python3 -B tests/windows.py --out check/windows.json
python3 -B tests/blind_player.py --out check/blind
```

## 三个参照

- Janet Cardiff 的《The Missing Voice (Case Study B)》借沿途声音和被讲述的线索改变听者对现场的判断。本作把这种空间推断压进可反复切换的两条时间线；它不具有真实街道与行走者身体位置带来的偶然性。[作品页](https://cardiffmiller.com/walks/the-missing-voice-case-study-b/)
- Warner Bros. Studio Tour London 的拟音练习把脚步、动作、具体事件分开，邀请学生用日常物件替画面配声。本作借这个切分法编排木击、擦动与瓷响，声音全部离线合成，少了实物表面的不可预测变化。[The Art of Foley](https://www.wbstudiotour.co.uk/schools/resource-hub/the-art-of-foley/)
- INA GRM 用舍费尔的铁路声练习说明，固定和重复能把注意力引向声音内部。本作借第二遍聆听带来的辨认机会，将同一段干声送回两个具名动作；未做闭锁唱槽的物理循环。[La boucle, révélateur sonore](https://sites.inagrm.com/parcours/co/Boucle_revelation_exploration.html)

## 许可

源代码和附带文档采用 MIT。原创声音、演出谱与聆听文字也可按 CC BY 4.0 使用，署名“潮汐从灶台来 / Tide from the Galley (2026)”。NumPy 与 SciPy 使用 BSD 许可。外部参考仅链接，FFmpeg、Chromium、Playwright 和系统字体均未随项目分发。[许可证](LICENSE)
