# 守梯人的三次点头

一辆装满纸箱的手推车、一束婚礼纸花、一把空椅子。守梯人在同一扇门前点了三次头。38.75 秒原创无对白动画，800 × 450，16 fps，附电梯铃、纸张、车轮和手杖声。

**首刷直接打开 [正片 MP4](film/three-nods.mp4)。** 看完再回想三次点头各给谁、你从哪一个动作作出判断。影像课可以先各自写下答案，允许留下“不确定”，再并排看片讨论。

**二刷打开 [三列同期样片](film/three-cuts.mp4)。** 从左至右是第一、二、三次。每列依照正片时码播完前后两镜，三段点头在样片 4–6 秒处同步。空栏表示该列的相邻镜组尚未开始或已经结束。三列均由发行 MP4 解码。需要停在一页上时可打开 [静态九格](film/comparison.jpg)。[剪接表](film/cut-list.md) 给出所有入点和出点。[看片课记录页](film/screening.md) 可打印，自由作答后再对照时码。

## 剪辑与原画

守梯人戴藏青色大檐帽，帽徽和衣领保留相同的黄铜色。运单、鲜花与椅子都从手部特写进入，货车和新人横穿门前。结尾让守梯人、敞开的门、椅子和用杖的乘客同时留在走廊反打里。第三次点头的方向因此有了可以回查的空间关系。希望前三次观看分别产生催促、许可、为后方乘客等门的读法。独立模型对初版分别读出了确认运货、向新人致意、为持杖人留座。收到回看意见后重新设计了敲表和撑门动作。真人首刷答案仍待采集。

制作文件可离线修改。[edit.json](edit.json) 给镜次、原画调用与帧数。[art/](art/) 的九幅 SVG 可直接用浏览器或矢量编辑器打开。[九幅分镜](art/storyboard.jpg) 展示画面顺序。姿态、路径、材质与颜色在 [artwork.py](src/artwork.py)，[raster.py](src/raster.py) 保持纸纹位置不动，[render.py](src/render.py) 生成帧、合成原声音响并剪接。相同的点头源片只编码一次，在三处复用。对该剪接选择的三篇实际参照与各项差距见 [参照记录](REFERENCES.md)。

## 重建和验片

免安装观看使用自带 H.264/AAC 解码的浏览器或播放器。生成步骤在 Debian 环境的系统 Python 3.13、Pillow 11.1、NumPy 2.2、GdkPixbuf 2.42（含 SVG loader/librsvg）、FFmpeg 7.1.5/libx264 上验证。Debian 软件包为 python3、python3-pil、python3-numpy、python3-gi、gir1.2-gdkpixbuf-2.0、librsvg2-common、ffmpeg。在干净检出的项目根目录运行以下命令，第二行直接检查新生成的影片。

```sh
/usr/bin/python3 src/render.py --out ./rebuilt
/usr/bin/python3 src/verify.py ./rebuilt/film/three-nods.mp4
/usr/bin/python3 src/check_comparison.py --out ./rebuilt
/usr/bin/python3 src/proof.py
/usr/bin/python3 src/check_edges.py
```

[干净目录重建记录](evidence/v3/clean-rebuild.log) 保存本环境的文件摘要，正片、对照片与点头 SVG 均逐字节复现。第一条命令在目标目录写 film 和 art。对照时码表也由这次运行生成。可用 `--edit 路径` 指定另一份剪接表。验证自定义表时给 verify.py 相同的 `--edit`。成功退出码为 0。影片内容不符合时退出 1。输入不存在、格式错误或无法解码时退出 2。可选浏览器播放复验需要 Python Playwright 及有 H.264 支持的 /usr/bin/chromium，用 `python src/watch.py` 运行。

## 阶段记录

|阶段|目标、动作及证据|仍需核验|
|---|---|---|
|V0|[预先写下的验收和失败条件](evidence/v0/criteria.md)。运行 src/proof.py 独立绘制三次点头。每次 32 帧、24 个不同 RGB 状态，三组逐位置一致。[无损逐帧原始摘要](evidence/v0/rgb-sha256.json)|光凭面孔一致无法判定观众读法。|
|V1|剪出十一镜，输出正片、三列动态对照、原画、剪接表。运行 render、verify 与错误用例。交付片 588 帧、时间戳连续。三个半开区间为 [112,144)、[248,280)、[388,420)，解码后比较 32 个位置均一致。检查两个相邻镜头各有三种不同签名。[交付片逐帧原始摘要](evidence/v1/release-frame-hashes.json) · [错误边界](evidence/v1/negative-tests.log) · [播放观察](evidence/v1/player.json) · [播放器取样](evidence/v1/player-observations.jpg)|二维小人物在小屏幕上的入座动作和持门动作仍需独立看片。[独立初审](reviews/visual-v1.md) 记录了第一次读法及证据。|
|V2|依独立初审，在运单上增设怀表，三次敲击逐次收紧，停顿后才点头。出镜时推车已停在门口，随即提速。走廊反打紧框重绘，门碰掌、重新打开、等候、老人坐下及收手都处于同一画面。运行 render.py、verify.py。[门与手的逐步动作](evidence/v2/door-motion.jpg) · [逐帧检验](evidence/v2/release-frame-hashes.json) · [制品摘要](evidence/v2/delivery.sha256)|先前 5 秒的三列样片在后动作显现前就结束，无法用于完整讨论。|
|V3|从发行片解码构成 14.5 秒的三列完整镜组。每列标出自己的源时间码及有效范围，第三列保留落座后的收手。修补怀表特写最右侧袖口遮幅。正片三段为 [128,160)、[264,296)、[404,436)，终版逐位置相同。核对三列全部 508 个活动画面，最大单幅 RGB 平均绝对误差 2.7701/255。[正片摘要](evidence/v3/release-frame-hashes.json) · [示范片与正片比对](evidence/v3/comparison-audit.json) · [错误边界](evidence/v3/negative-tests.log) · [制品摘要](evidence/v3/delivery.sha256)|独立终审和真人首刷测量另计。|

作者用 Chromium 各完整播放一遍终版 [正片](evidence/v3/player.json) 和 [三列样片](evidence/v3/comparison-player/player.json)，分别解码 620、232 帧。检查了敲表、停顿、推车、手掌与门边接触、老人落座和空栏时码。[正片播放器取样](evidence/v3/player-observations.jpg) · [三列播放器取样](evidence/v3/comparison-player/player-observations.jpg)

V1 每秒抽取正片解码帧的 [顺序检查图](evidence/v1/playback-1s.jpg) 保留了从开门到合拢的画面。末行的黑格是接触表空位。H.264 在相同姿势连续多帧时可产生微小的解码差别，因此解码片段独特帧数与无损原画独特帧数不同。核心验收是三个区间对应位置的画面完全一致。

## 来源与许可

本项目自行编写角色与道具的矢量线条、分镜、运动、声音合成与程序。没有采样第三方电影、照片、配乐或字体。源码按 [MIT](LICENSE) 分发，原创 SVG、视听成片和示范制品按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 分发，署名“《守梯人的三次点头》制作组，2026”。论文作为研究参照，相关权利归原作者。

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
