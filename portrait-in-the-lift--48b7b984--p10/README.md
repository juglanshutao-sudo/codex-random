# 守梯人的三次点头

一辆装满纸箱的手推车、一束婚礼纸花、一把空椅子。守梯人在同一扇门前点了三次头。36.75 秒原创无对白动画，800 × 450，16 fps，附电梯铃、纸张、车轮和手杖声。

**首刷直接打开 [正片 MP4](film/three-nods.mp4)。** 看完再回想三次点头各给谁、你从哪一个动作作出判断。影像课可以先各自写下答案，允许留下“不确定”，再并排看片讨论。

**二刷打开 [三列同期样片](film/three-cuts.mp4)。** 从左至右是第一、二、三次。每列先看点头前最后 1.5 秒，再同步看完整点头 2 秒，最后看接续镜头的前 1.5 秒。需要停在一页上时可打开 [静态九格](film/comparison.jpg)。[剪接表](film/cut-list.md) 给出所有入点和出点。

## 剪辑与原画

守梯人戴藏青色大檐帽，帽徽和衣领保留相同的黄铜色。运单、鲜花与椅子都从手部特写进入，货车和新人横穿门前。结尾让守梯人、敞开的门、椅子和用杖的乘客同时留在走廊反打里。第三次点头的方向因此有了可以回查的空间关系。希望前三次观看分别产生催促、许可、为后方乘客等门的读法。当前阶段的证据记录了剪辑、播放与作者验片，观众答案需另行采集。

制作文件可离线修改。[edit.json](edit.json) 给镜次、原画调用与帧数。[art/](art/) 的九幅 SVG 可直接用浏览器或矢量编辑器打开。[九幅分镜](art/storyboard.jpg) 展示画面顺序。姿态、路径、材质与颜色在 [artwork.py](src/artwork.py)，[raster.py](src/raster.py) 保持纸纹位置不动，[render.py](src/render.py) 生成帧、合成原声音响并剪接。相同的点头源片只编码一次，在三处复用。对该剪接选择的三篇实际参照与各项差距见 [参照记录](REFERENCES.md)。

## 重建和验片

免安装观看使用自带 H.264/AAC 解码的浏览器或播放器。生成步骤在 Debian 环境的系统 Python 3.13、Pillow 11.1、NumPy 2.2、GdkPixbuf 2.42（含 SVG loader/librsvg）、FFmpeg 7.1.5/libx264 上验证。Debian 软件包为 python3、python3-pil、python3-numpy、python3-gi、gir1.2-gdkpixbuf-2.0、librsvg2-common、ffmpeg。在干净检出的项目根目录运行以下命令，第二行直接检查新生成的影片。

```sh
/usr/bin/python3 src/render.py --out ./rebuilt
/usr/bin/python3 src/verify.py ./rebuilt/film/three-nods.mp4
/usr/bin/python3 src/proof.py
/usr/bin/python3 src/check_edges.py
```

[干净目录重建记录](evidence/v1/clean-rebuild.log) 保存本环境的文件摘要，正片、对照片与点头 SVG 均逐字节复现。第一条命令在目标目录写 film、art 及证据目录。可用 `--edit 路径` 指定另一份剪接表。验证自定义表时给 verify.py 相同的 `--edit`。成功退出码为 0。影片内容不符合时退出 1。输入不存在、格式错误或无法解码时退出 2。可选浏览器播放复验需要 Python Playwright 及有 H.264 支持的 /usr/bin/chromium，用 `python src/watch.py` 运行。

## 阶段记录

|阶段|目标、动作及证据|仍需核验|
|---|---|---|
|V0|[预先写下的验收和失败条件](evidence/v0/criteria.md)。运行 src/proof.py 独立绘制三次点头。每次 32 帧、24 个不同 RGB 状态，三组逐位置一致。[无损逐帧原始摘要](evidence/v0/rgb-sha256.json)|光凭面孔一致无法判定观众读法。|
|V1|剪出十一镜，输出正片、三列动态对照、原画、剪接表。运行 render、verify 与错误用例。交付片 588 帧、时间戳连续。三个半开区间为 [112,144)、[248,280)、[388,420)，解码后比较 32 个位置均一致。检查两个相邻镜头各有三种不同签名。[交付片逐帧原始摘要](evidence/v1/release-frame-hashes.json) · [错误边界](evidence/v1/negative-tests.log) · [播放观察](evidence/v1/player.json) · [播放器取样](evidence/v1/player-observations.jpg)|二维小人物在小屏幕上的入座动作和持门动作仍需独立看片。待独立审查。|

每秒抽取正片解码帧的 [顺序检查图](evidence/v1/playback-1s.jpg) 保留了从开门到合拢的画面。末行的黑格是接触表空位。H.264 在相同姿势连续多帧时可产生微小的解码差别，因此解码片段独特帧数与无损原画独特帧数不同。核心验收是三个区间对应位置的画面完全一致。

## 来源与许可

本项目自行编写角色与道具的矢量线条、分镜、运动、声音合成与程序。没有采样第三方电影、照片、配乐或字体。源码按 [MIT](LICENSE) 分发，原创 SVG、视听成片和示范制品按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 分发，署名“《守梯人的三次点头》制作组，2026”。论文作为研究参照，相关权利归原作者。
