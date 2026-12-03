# Azimuth Scene

耳机声景作者可以用一条干声、自己的双耳方向脉冲响应和时间关键帧，离线导出可剪辑的双声道 PCM WAV。适合比较侧面静止、穿过正前方和抵达另一侧时，同一敲击的耳间时差、响度和音色。

## 试听《瓷雨》

建议使用耳机。全套使用同一条原创六秒陶片敲击合成乐句与相同增益。内置 8 个方向全部由公式生成。它们含双耳到达时间、头影近似和短反射，未采集人体或假人数据。

|文件|用途|
|---|---|
|[移动版](demo/travel/stereo.wav)|开头在左侧，约 2.83 秒从前方通过，5.35 秒到达右侧|
|[左端点](demo/left/stereo.wav) · [右端点](demo/right/stereo.wav)|和移动版使用同一乐句，分别固定在 270°、90°|
|[单声道干声](demo/dry.wav)|检查音源本身，包括敲击和共鸣的衰减|
|[轨迹清单](demo/travel.json) · [导出报告](demo/travel/report.json)|查看分段、增益、方向使用帧数、浮点峰值及输入文件 SHA-256|

## 导出自己的作品

运行环境为 Python 3.11+、NumPy 1.24+。命令在本目录执行。可把输出目录放在任意可写位置，目录名须为新名称。

```sh
python -m pip install -r requirements.txt
python azimuth.py demo/travel.json renders/my-travel --block 1024
python verify.py
```

1. 准备普通单声道整数 PCM WAV，支持 8、16、24、32 位。声源和所有响应必须采用相同采样率。
2. 把每个水平角度的双耳响应列入 bank.json。角度自正前方向右增加，90° 在右，180° 在后；由采用左正方向的来源导入时将方位取负。两耳依次为听者左、右。时延须计入 WAV 的前导样点。单耳文件或不同角度文件可长度不同，末端补零。
3. 场景文件指定 source、bank 和关键帧。声源及方位表路径以场景文件为基准。响应路径以方位表为基准。以下是两个方向的合法表结构，实际音频路径由作者提供。

```json
{"provenance":"measured","credit":"记录测量者、数据集及许可",
 "directions":[{"deg":270,"left":"west-L.wav","right":"west-R.wav"},
               {"deg":90,"stereo":"east-LR.wav"}]}
```

程序生成的响应使用 synthetic，实测文件使用 measured。两类来源分别建表。两角度归一化到同一方向会报错。角度稀疏的表会在更宽范围混合两组响应；内置示例的间隔为 45°。

```json
{"source":"voice.wav","bank":"bank.json","keyframes":[
  {"time":0,"deg":350,"gain":0.8},{"time":1.5,"deg":10,"gain":0.8}]}
```

time 以秒表示，严格递增。gain 是无量纲线性输出增益，默认 1，范围 0–16。关键帧间按最短圆弧匀速移动，恰好 180° 时向正方向；350°→10° 只转过 20°。连续加入小于 180° 的转折可以编写完整绕圈。首帧之前、末帧之后保持端点，在声源结束后的滤波尾段仍按输出时刻读取轨迹。输出包含源长度加最长响应长度减一的样点。

## 数值与回放

引擎按输出样点计算方位，取包围它的两个方向；左右耳分别卷积，再按环形角距离线性交叉混合。各块共享足够覆盖最长响应的源历史，新激活的方向直接取得同一历史。输出为双声道 16 位 PCM，无自动归一化或抖动。report.json 的 clipped_channel_samples 计超出 PCM 范围的通道样点；有削波可减小各关键帧 gain 重导。active_output_frames_by_degree 统计每个方向具有非零权重的输出帧，相邻方向的计数可以重叠。

耳间时延相差大的响应直接混合时，中间角可能出现梳状着色。听者、耳机和响应来源影响定位体验；本项目以输出音频与时变 FIR 直接求和的一致性核验引擎。模型描述水平运动，渲染单声源。详细参照与开发记录见 [依据](evidence/references.md)、[V0](evidence/V0-plan.md) 和 [V1](evidence/V1.md)。

```sh
python make_demo.py
python azimuth.py demo/left.json renders/my-left
python azimuth.py demo/right.json renders/my-right
python evidence/risk.py
```

代码、生成器、内置原始轨迹及生成的 WAV 使用 [MIT 许可证](LICENSE)。NumPy 独立安装，采用 BSD-3-Clause 许可。项目没有捆绑实测响应或外部录音。

## 复验交付的音频

运行 `python replay.py demo/travel.json demo/travel`。工具按存档的块长重新读取素材并渲染，逐字段核对报告，再读取交付 WAV 核对 SHA-256。更改素材时可在报告差异中查看 input_sha256，更改 WAV 会返回退出码 2。往返验证依赖相同的渲染与数值环境；跨环境可用 verify.py 的时域对照检查样点误差。[复验实例](evidence/v3/replay.json) · [修订和边界](evidence/revisions.md)

[独立评审与复验记录](reviews/README.md)
