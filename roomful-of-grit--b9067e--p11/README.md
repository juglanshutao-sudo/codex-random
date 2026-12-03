# 空床上的一捧沙

**[播放短片《空床上的一捧沙》](film/room-seven.mp4)**　30 秒 · 原创沙画动画与双声道拟音 · 无对白

旅店只剩最后一间空房。夜班员平了平床单，把七号房的门牌带下楼。柜台的小钩接住它时，窗上的月牙已经不见了。观看成片只需能播放 H.264 / AAC 的本地播放器。成片没有字幕，建议第一次按正常速度观看并打开声音。

![从影片抽取的十二幅接触印样，依次是空床、钥匙、楼梯、交还的七号牌与窗外晨光](film/contact.jpg)

接触印样每格的时间写作“秒 + 帧”，每秒 18 帧。前三行分别给出一次变形开始前、进行中和到达后的画面。末行是手提牌越过钩尖、绳圈坐入钩底、手撤走后的余光。另有六格原尺寸局部，可跟看绳圈落座和指尖张开。[07 号牌交还细节](evidence/handoff.jpg)

## 复演

在本目录运行。重绘需要 Python 3.10+、NumPy、Pillow、SciPy、提供 libx264 和 AAC 编码器的 FFmpeg。验证媒体参数另需 ffprobe。实际导出的环境为 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、SciPy 1.17.0。沙粒种子默认为 70197。若需要逐字节匹配证据中的 RGB 散列，请用这组版本。

```sh
python3 -m pip install numpy==2.3.5 Pillow==13.0.0 scipy==1.17.0
python3 render.py movie
python3 render.py sheet
python3 render.py frame --number 118 --out fold-to-key.png
python3 render.py frame --number 118 --seed 70198 --out second-pour.png
python3 render.py audit --out audit.json
python3 evidence/v0.py
python3 evidence/verify.py
python3 evidence/handoff.py
```

帧号从 0 到 539。MP4 在编码成功后替换目标文件。要另存一次完整演出，可使用 `python3 render.py movie --seed 17 --out room-17.mp4`。改变种子会重新布置每颗沙和录音中的合成摩擦噪声。手势时序、人物行动和挂回的房号由谱面保留。

| 时间 | 画面的动作 | 画面中的同一批沙 |
| --- | --- | --- |
| 0–4.75 秒 | 夜班员俯身，双手把床单推平 | 凸起的三个折角被梳成平缝，夜窗还挂着月牙 |
| 4.75–10.25 秒 | 手捏起钥匙和 07 号牌 | 床单暗缝被推到钥匙的轴和齿，床头架卷成匙环 |
| 10.25–17.25 秒 | 钥匙齿逐级展开，她提牌下楼 | 匙齿摊成踏面，靠下的余痕拖出楼梯第二根斜梁 |
| 17.25–23.50 秒 | 楼梯被刮成柜台和窗框；手提绳越过钩尖，再下放到钩底 | 踏面的沙分成两条地平线，中间留出透光缝 |
| 23.50–30 秒 | 门闩压住最后一声布刷；指尖松开，人手退去，牌独自悬着 | 手的位置最后压进帘边；窗外露出半轮日光和两只鸟 |

[手势与声音谱](score.json) · [原创造型](drawings.py) · [颗粒迁移与透光渲染](render.py) · [声音合成](sound.py)

## 哪些东西守恒

同一次演出为 128,500 个编号各分配一次质量。23,200 个属于床缝这一组。每个目标剪影只提供落点分布，组内的一一匹配把落点分配给原来的编号。动作时，各组按手势抵达新位置，留在原处的群不动；侧边的 21,000 颗始终保留。玻璃背光逐渐变暖，厚沙投下深影，光从清出的部位透出。一个像素可叠许多颗沙，屏幕上的可辨亮点数与物理编号数分别统计。

[逐帧审计](evidence/grains.json) 包括占据像素数、总质量、最大帧间位移、各组的位移与第 17,991 号粒子的起落点。[成片参数](evidence/media.json) 和 [实际验片输出](evidence/verification.txt) 便于复核片长、声道、抽查帧和越界报错。声音以布刷为拍子，金属轻碰和三级脚步较短；木门闩于 23.16 秒响，最后一声布刷在 40 毫秒后止住。其后只剩房间底噪和窗外鸟声。

## 创作参照

2026-12-02 检查以下公开资料。构图、房号、手势、人物、声音与源码均为本项目原创，以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 许可提供。本片采用计算机生成的沙面及合成拟音。以下作品与照片均未作为素材收入。

| 资料与查看方式 | 资料记载 | 本片借鉴与差距 |
| --- | --- | --- |
| [AWN，《Animating Under the Camera》](https://www.awn.com/animationworld/animating-under-camera)，阅读 Caroline Leaf、Eli Noyes 两节 | 底光玻璃让沙成为深色剪影，刷子及刮具移动沙，工具留下的痕迹可以进入下一幅 | 以透光差呈现薄层和密堆，保留窗沿与床褶余痕。真实刷毛会挤走邻近颗粒，本片用编码的时差与弧线近似 |
| [匈牙利国家电影学院，《Ab ovo》](https://nfi.hu/en/core-films-1/films-3/animations-1/ab-ovo.html)，阅读制作段落 | 上半部从上方拍摄底光玻璃，沙层厚度产生不同琥珀色；创作者以手与工具逐相塑形 | 将每像素叠沙质量映射为透光率，并安排停顿。侧面受光、立体沙堆与现场即兴不在这一平面模型内 |
| [Harvard Film Archive 馆藏指南，第 7 页](https://hollisarchives.lib.harvard.edu/download_collection_pdf/hfa00031.pdf#page=7)，查阅馆藏检索摘文，并以[馆方收藏介绍](https://harvardfilmarchive.org/collections/caroline-leaf-collection/1)交叉核对 | 《Sand or Peter and the Wolf》条目记录细海沙在白玻璃上直接移动，编号为 HFA 2627。指南直连在本环境显示网页验证，条目信息取自搜索索引 | 每粒保留相同身份，能定位上一镜进入下一镜的具体沙粒。这是可审计的数字复演，不能再现原片实际沙粒的身份或物理手感 |

历史邻近项目来自本批目录及登记检索。直接读过《鸣砂实验台》和《伞骨下的四时》的 README。前者改变驱动频率把砂送到振动节点，后者让伞在四季的多个镜头中重现。本片把粒子身份与同一场交班绑定。这段关系是作者的创作判断。感知识别仍需观众独立看片，粒子守恒只证明连续性。[阶段记录](JOURNAL.md)
