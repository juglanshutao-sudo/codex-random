# 齿间盐 · Salt in the Teeth

一把钥匙、一扇门、同一笔失而复得的墨。V3 发行版，五镜无声动态字诗，27 秒，中文原诗附英文诗译。

[播放 H.264 短片](film/salt-in-the-teeth.mp4) · [逐镜联系印样](film/contact.jpg) · [退潮海报](film/ebb-poster.jpg) · [钥匙到盐的修订对照](evidence/v3/handoff.jpg)

![从编码成片抽取的逐镜印样](film/contact.jpg)

门槛先尝到咸。  
水把门字含在嘴里。  
退潮时，少了一笔。  
我摸到钥匙的齿间，  
那一笔结成了盐。

The sill tastes salt first.  
Water holds the word for door in its mouth.  
When the tide goes out, one stroke is missing.  
My finger finds the teeth of the key.  
That single stroke has turned to salt.

## 分镜

| 时间（秒） | 可见的动作 |
| --- | --- |
| 0–5 | 暖纸上一座实心门。木纹似的水平门槛先碰到海水。 |
| 5–10 | 水面从门槛涨至门腰。浸水的字身分出细条，只有门顶一点保持铜色。 |
| 10–15.5 | 门身退成多重空印。点顿了一拍才脱落，顺着弧线卡到水面上。 |
| 15.5–21 | 一把横置的匙，将点带进钥匙齿间。中文的逗号悬在匙把上方。 |
| 21–27 | 缺口处的铜点上行，在原位留下晶痕。它触到字底，整枚“盐”从接触处长出。 |

## 放映与重印

播放成片只需支持 H.264 的播放器。本次复验用 Python 3.12.14、Pillow 13.0.0、NumPy 2.3.5、FFmpeg 与 ffprobe 7.1.5。项目随附的小型字体子集包含本片所用的全部字形。命令从本目录运行。

想核验随片所附发行文件，可先运行 `python make.py check` 和 `python verify.py`。`reprint.py` 在临时目录用两个新进程各重印一部完整影片，比较发行片、两次重印的 MP4 和全片解码 RGB 散列。单独试印可用 `python make.py render --film /tmp/salt-proof.mp4`。

```sh
python make.py all
python make.py poster 12.75 ebb.png
python make.py contact --output contact.jpg
python make.py check
python verify.py
python handoff.py
python reprint.py
python v0.py --same-ink
```

`all` 从分镜编码、完整解码检查并生成十五格印样。海报从已有 MP4 中抽取指定秒数的显示帧，时间范围为 [0, 27)。`score.json` 控制片长、阅读停点、诗句和固定种子。`artwork.py` 保存印版、门点分离、逐字节奏与转场。`make.py` 保存交付的编码和解码参数。改变诗句、使用新汉字时，先安装 fontTools 与 Debian 的 fonts-noto-cjk，再用 `python assets/subset.py` 重建子集。画布尺寸与构图坐标成组设计，更换画幅时需要同步调整构图。

[创作立项与验收判据](docs/charter.md) · [查阅过的三份艺术与动画参照](docs/references.md) · [V2/V3 修订与重印边界](docs/iterations.md) · [V1 作者放映记录](evidence/viewing.md) · [V0 双栏小试](evidence/v0-comparison.mp4) · [字体许可](assets/OFL.txt)

中文诗、英文诗译、合成程序与画面为本项目原创。字体由 Noto Serif CJK SC Regular 取子集并改名为 SaltStudySerif，按 SIL Open Font License 1.1 随附。画面没有外部摄影或音频。
