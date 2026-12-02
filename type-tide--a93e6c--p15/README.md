# 齿间盐 · Salt in the Teeth

一把钥匙、一扇门、同一笔失而复得的墨。五镜无声动态字诗，27 秒，中文原诗附英文诗译。

[播放 H.264 短片](film/salt-in-the-teeth.mp4) · [逐镜联系印样](film/contact.jpg) · [退潮海报](film/ebb-poster.jpg) · [V0 双栏小试](evidence/v0-comparison.mp4)

![从编码成片抽取的逐镜印样](film/contact.jpg)

门槛先尝到咸。  
水把门字含在嘴里。  
退潮时，少了一笔。  
我摸到钥匙的齿间，  
那一笔结成了盐。

## 分镜

| 时间（秒） | 可见的动作 |
| --- | --- |
| 0–5 | 暖纸上一座实心门。木纹似的水平门槛先碰到海水。 |
| 5–10 | 水面从门槛涨至门腰。浸水的字身分出细条，只有门顶一点保持铜色。 |
| 10–15.5 | 门身退成多重空印。点顿了一拍才脱落，顺着弧线卡到水面上。 |
| 15.5–21 | 一把横置的匙，将点带进钥匙齿间。中文的逗号悬在匙把上方。 |
| 21–27 | 缺口处的棕点转盐白。晶粒逆着刚才的下落方向长出“盐”字。 |

## 放映与重印

播放成片只需支持 H.264 的播放器。重印需要 Python 3、Pillow、NumPy、FFmpeg 及 ffprobe。项目随附的小型字体子集包含本片所用的全部字形。命令从本目录运行。

```sh
python make.py all
python make.py poster 12.75 ebb.png
python make.py contact --output contact.jpg
python make.py check
python verify.py
python v0.py
```

`all` 从分镜编码、完整解码检查并生成十五格印样。海报从已有 MP4 中抽取指定秒数的显示帧，时间范围为 [0, 27)。`score.json` 控制片长、阅读停点、诗句和固定种子。`artwork.py` 保存印版、门点分离、逐字节奏与转场。`make.py` 保存交付的编码和解码参数。改变诗句、使用新汉字时，先安装 fontTools 与 Debian 的 fonts-noto-cjk，再用 `python assets/subset.py` 重建子集。画布尺寸与构图坐标成组设计，更换画幅时需要同步调整构图。

[创作立项与验收判据](docs/charter.md) · [查阅过的三份艺术与动画参照](docs/references.md) · [放映记录](evidence/viewing.md) · [字体许可](assets/OFL.txt)

中文诗、英文诗译、合成程序与画面为本项目原创。字体由 Noto Serif CJK SC Regular 取子集并改名为 SaltStudySerif，按 SIL Open Font License 1.1 随附。画面没有外部摄影或音频。
