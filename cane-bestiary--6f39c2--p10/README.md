# 千花玻璃兽谱 · Cane Bestiary

一个可以改配方、切图版的玻璃截面工作室。角鸮的两只眼、灯蛾翅上的复眼和星鳐背部的星斑共享同一种眼棒结构。改变一枚瞳芯的颜色，它的每一份缩小副本都会改变。

![角鸮成品图版](works/owl.png)

## 开始创作

在本目录运行 `python3 -m http.server 8000`，用现代浏览器打开 `http://localhost:8000/`。浏览器只读取本地文件，无构建、账号或远程素材。

1. 选择角鸮、灯蛾或星鳐。点下方「逐代剖面」的一枚截面，或从右侧选框选择任意配方节点。
2. 改变「玻璃颜色」。展开「子棒组束」，选择一根子棒，改变在母棒内的角度与横向缩拉。外包层裁掉边界外部分。负缩放实例保持其镜像方向。
3. 点击图上的一个瞳孔或羽斑，看取样镜放大该位置并显示从外包到内芯的实际组束路径。点路径上的一层，可直接编辑对应子棒。键盘聚焦图版后用方向键移动、回车取样。手机调色控件旁保留同一局部的实时放大。
4. 在「版面切片」中选主片或副片，旋转它，展开「重新排布切片」改变圆心与半径。位置超出边框时可以一起改三个数再应用。
5. 导出 1440 × 1080 的 PNG 或可缩放 SVG。展开「配方与剖面文件」保存 JSON 和逐代剖面 SVG。重新载入保存的 JSON 可继续创作。标签切换保留本次内置作品的改动，刷新前请保存；手动载入的配方是独立工作副本。

## 三件作品

| 图版 | 构图与组束 | 可打开的作品 |
|---|---|---|
| I · 角鸮 | 左侧主片，乳白双角与环纹眼对峙。羽轴里的细芯被拉成细长椭圆。 | [PNG](works/owl.png) · [SVG](works/owl.svg) · [祖代剖面](works/owl-lineage.svg) · [JSON](recipes/owl.json) |
| II · 灯蛾 | 左右翼反向缩放，复眼以两种比例重复。两枚侧片顺着翼尖下降。 | [PNG](works/moth.png) · [SVG](works/moth.svg) · [祖代剖面](works/moth-lineage.svg) · [JSON](recipes/moth.json) |
| III · 星鳐 | 翼肋向背上的中心眼收束，尾尖向下。浅青翼面截住两侧的羽片。 | [PNG](works/ray.png) · [SVG](works/ray.svg) · [祖代剖面](works/ray-lineage.svg) · [JSON](recipes/ray.json) |

## 配方与命令行

`node render.js recipes/owl.json plate /tmp/owl.svg` 生成图版；用 `lineage` 替换 `plate` 生成沿着一条祖先链的剖面排列。命令行依赖 Node.js 18+。PNG 由浏览器导出。

格式版本为 1。每个命名节点有 `label`、六位十六进制 `fill`、有序 `children`；默认外形为单位圆，或以 `points` 列出归一化多边形顶点。子棒的 `ref` 引用另一个节点；先沿本地坐标缩放 `sx, sy`，再顺时针旋转 `angle` 度，最后平移 `x, y`。`root` 指定要切的棒，`layout` 在 720 × 540 的画面上给出圆心、半径和朝向。`stages` 由内向外列真实祖先，允许跳代，最后一项须为 `root`。后绘子棒遮住先绘子棒，所有后代都受祖先的形状裁切。点色查询使用相反变换顺序，在后绘子棒中优先取样。零缩放、循环、缺失节点、越出版心和超出展开预算均报错。输入上限 512 KiB、64 个节点、12 层深度、12 个切片。

## 验证与来源

`node test.js` 验证手算坐标、周期与镜像、裁切、错误处理、CLI 及三款作品的往返。可选 `python3 evidence/browser_check.py` 从本目录实际启动 Chromium，执行导入导出并用导出的 PNG 核对采样器。需要 Python、Pillow、Playwright 及可用 Chromium，环境变量 `CHROMIUM` 可指定路径。加 `--capture` 会刷新成品 PNG 和运行截图。浏览器验收仅绑定本机环回地址。[桌面现场](evidence/desktop.png) · [手机现场](evidence/mobile.png) · [真实运行结果](evidence/browser-result.txt) · [迭代记录](ITERATIONS.md)

2026-12-02 阅读了以下三项馆藏与工艺文献。作品表达目标来自公开展示的工艺，没有进行用户访谈。

- Adamjee 与 Carboni（2002）记载围芯集色、截面保留、圆片排布与熔接，并说明同心眼纹。它提供了截面不变量和芯棒结构的依据；本作以理想几何演绎，热塌、熔合及退火不在模型中。[大都会艺术博物馆工艺文献](https://www.metmuseum.org/essays/mosaic-glass-from-islamic-lands)
- 康宁馆藏 83.3.212 A（1983）记录一枚有昂首与弧尾的公鸡轮廓及部件尺寸。其可辨识的外轮廓启发了三种兽形；馆藏记录未给出这三件原创兽纹的配方。[康宁玻璃博物馆藏品](https://glasscollection.cmog.org/objects/64184/millefiori-cane)
- Moretti 约 1880 年的千花玻璃碗说明了多色棒切片后再排布、熔接成器的工艺。本作以平面多片构图呈现同棒的不同切向朝向，未模拟器壁弧度。[大都会艺术博物馆藏品 81.8.212](https://www.metmuseum.org/art/collection/search/186160)

所有图形、配方与构图均针对本项目编写。没有复制馆藏图像或第三方代码，也未捆绑字体。保留各馆所列著作权；运行时使用本机中文衬线及无衬线字体。界面设计使用 Codex Designer 的 feat/codex-wish-native 原生说明，按四方向比较、运行截图、自审流程执行。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)
