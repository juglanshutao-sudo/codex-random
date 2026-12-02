# Ripple Lantern · 水上印相

在接收板上放置波源，看水面怎样把平行光折成会移动的浅色纹路。挑选喜欢的时刻、颜色与角度，保存其中一帧，也可保存参数以后再改。

![实际桌面工作台](evidence/desktop.png)

## 打开和创作

工作台的静态入口是 [index.html](index.html)。在目录中运行 `python3 -m http.server 8000 --bind 127.0.0.1`，再访问本机 8000 端口。界面为英文，运行时没有网络请求、后端、构建步骤或第三方依赖。

1. 点击或轻触接收板添加波源，每幅最多八个。**Add wave** 按种子和当前数量给出一个位置，**Remove last** 移除末个，**Show positions** 查看所有落点。
2. 使用波强与光线入射角滑杆，再从 Estuary、Cyanotype 和 Ember 三种色版中选择。Phase seed 改变各源的波数、相位、强度和伸展。三个源的几何位置仍保存在处方中。
3. **Play** 启动，**Pause** 停住，也能拖动时间寻找某一帧。入场静止；当系统切换到减少动态效果时，正在播放的画面会停住。键盘用 Tab 聚焦画面、方向键移动光标、Enter 落点、空格播放。Shift 加方向键可大步移动。其他控件支持浏览器原生键盘操作。
4. **Save recipe** 下载可携带的 JSON，包括波源点位、相位种子、角度、波强、时间与色版。**Open recipe** 可重开，错误文件会保留原作。**Export PNG** 下载当前纯画面，不含定位圆和界面。保存或导出会暂停当前帧。可直接使用[蓝晒处方](evidence/blue-study.json)与[实际印相](evidence/blue-study.png)。

## 折光与颜色

以 3 × 2 个模型单位为一块周期性水面，底板在平均水位下 0.72 单位。每个波源发出径向正弦波，源间高度和一阶导数线性叠加。通过周期性的弦距离避免边界法线突变。三维单位法线为 normalize(−∂h/∂x, −∂h/∂y, 1)，平行光束沿 x/z 平面入射，空气到水的折射率比取 1/1.333。按 Snell 向量公式折射，与共用底平面求交。在规则表面网格采样并投影，对网格单元内的光束端点做双线性插值，随后将每束等权光的通量按双线性核分给四个接收像素。离开画幅的光束在相邻重复单元接续。聚焦处累积到更大辐照度，映射到各色版较浅的颜色。当前格式 ripple-lantern/2 会按投影网格的拉伸增密光束，并按本格的光束数分摊固定通量。在每个方向，采样数均不超过固定密度的三倍。旧 ripple-lantern/1 配方保持旧采样器；新格式保存、自身重开和旧图复现均经真实导出验证。

这是单次透射的几何光学图像。曲面是预设波函数，没有真实流体边界与动力学、吸收、体散射、多次反射或波长色散。输入光通量按平面采样均匀设定。模型让每个网格样点都发出等权光束，包括在极陡波面上背朝斜入射光的部分；不追踪自遮挡、投影余弦通量或 Fresnel 界面反射。当八个波源叠在中心、入射角 50°、波强为 1 时，180 × 120 的半格采样中有 4452 个样点背光。因此斜光和大振幅画面只可用作艺术输出。色版和高光压缩用于艺术表达，不能当作实测辐射亮度。网格与离散采样会在窄折叠边缘留下采样误差。缺少跨浏览器像素相同的保证；相同版本 Chromium 的处方重开已有字节级 PNG 对照。

## 三项实查参照

|2026-12-01 实查内容|对照与实际取舍|
|---|---|
|[NVIDIA GPU Gems 第 2 章](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-2-rendering-water-caustics)的 2.2、2.3 节|章节解释汇聚和接收面积，也说明作者的逆向近似。本作品从水面向底面投射等权光线，通过通量测试区分均匀光与焦散。|
|[PBRT 第四版 §9.3](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)的折射率材料表与 Snell 讨论|采用水的近似折射率，并单独比较平水面斜入射落点。该书另行讨论界面能量分配，本作当前默认模型只累积透射路径。|
|[Evan Wallace 的 WebGL Water](https://madebyevan.com/webgl-water/) 的作者演示说明与交互清单|作者记录了直接制造涟漪、暂停、改变光源方向。本工作台用放置源、保存精确时间和导出印相构成一条完整创作流程。未运行该 WebGL 演示，也未复制其代码与贴图。|

设计与技术假设详见[立项与四方向比较](docs/design.md)。工具采用 Codex Designer 的原生自主创作方法（8485e3b）、原生 JS 和 Canvas。源码与样例图为本项目原创；代码按 MIT、仓内原创印相按 CC0 提供，见 [LICENSE](LICENSE)。使用本机系统字体，不打包字体资源。

## 实测与复现

```sh
node tests/model.cjs
node tests/incidence.cjs
node tests/sampling.cjs
python3 -m pip install playwright==1.62.0 Pillow
python3 tests/browser.py
```

浏览器脚本需要系统 Chromium，或用 `CHROMIUM` 指定可执行文件。`RIPPLE_EVIDENCE` 可将新结果定向到单独目录。实测 Chromium 156.0.8078.79、Node 24.22.3、Python 3.12。模型单测仅依赖 Node 内置模块。[早期探针](evidence/v0.json) · [当前模型](evidence/model-v3.json) · [斜射压力算例](evidence/incidence.json) · [采样精度对照](evidence/sampling-v3.json) · [浏览器原始结果](evidence/browser.json) · [小屏操作截图](evidence/mobile.png) · [原色印相](evidence/estuary.png) · [迭代记录](docs/iterations.md)。

项目负责人为 20261202-a9f31e / P16。目录为 ripple-lantern--a9f31e--p16。

[独立评审、修正情况与最终复验](docs/review.md)
