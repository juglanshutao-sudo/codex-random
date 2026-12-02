# Ripple Plate

Ripple Plate 是一台离线干涉版画工具。移动二维波源，错开它们的相位，改变印面的疏密，再冻结喜欢的瞬间。三张原创起始版使用不同的源阵列与色组。

[打开工作台](index.html) · [桌面操作截图](evidence/v3-desktop.png) · [手机操作截图](evidence/v3-mobile.png) · [可重开配方](evidence/operated.ripple.json) · [实际导出的 PNG](evidence/operated.png) · [配套分色膜 ZIP](evidence/registered-films.zip)

## 启动及一轮操作

现代浏览器可从静态服务器打开本目录，无安装、构建、字体下载或远程素材依赖。最简启动命令如下，然后在浏览器进入 http://localhost:8000/ 。

```sh
python3 -m http.server 8000
```

1. 从 **Tidal fold** 开始。拖动 B，或用 **Edit Source B** 对应的 B 按钮选择源，再编辑 X/Y。画布上的源图钉处于键盘焦点时，可用方向键移动（Shift 加速）。X 取值 0–150，Y 取值 0–100，原点在左上角。
2. 改变 **Source phase** 与 **Wavelength**，观察相邻区域从增强变为抵消。**+** 可以增加波源，最多五个。点击 **Animate** 看波形传播，再用 **Freeze** 固定一帧。启动时总是静止。
3. **Export print** 冻结当前帧，按同一个连续场采样生成 1800 × 1200 的 PNG，包含原始墨面。图钉是独立的编辑控件。
4. 在 **Plate preview** 切换双色合印、波峰膜、波谷膜。**Export both films** 会固定当前帧，将两张 1800 × 1200 灰度覆盖图与精确配方打包为 ZIP。两张膜共享左上角原点和像素尺寸，可按原尺寸重叠。黑色为满墨，白色为无墨，灰色表示覆盖率。**Export print** 始终输出双色合印 PNG。
5. **Save to shelf** 将当前配方保存在当前浏览器来源的单个位置。它会替换之前的保存。刷新后用 **Reopen shelf recipe** 取回。用 **Download JSON** 保存多个文件或跨设备，**Open recipe** 可重开。导入有误时保留画布并在底部说明原因。

## 场与印版

平面为 150 × 100 无量纲单位。对距各点源的距离 r，叠加并归一化 `cos(2πr/λ + φ − t)`。所有源共享波长与时间相位 t，有独立位置与相位 φ。空间正余弦分量缓存后，动画每帧用一次点积重构位移。场在源点本身连续有界。每个符号对应一种墨色，零附近留纸，较大位移为实地，之间使用三条等值线。着墨只表达位移等级。模型假定等振幅、自由传播，无衰减、介质边界、折射、反射。

窄屏向下调设置时，控制面板顶部保留实时缩略印样；点缩略图可回到原幅。

每个配方含版本、作品名、波长、帧角、墨色及源阵列。渲染采用像素中心采样，桌面、移动端与导出共享相同世界坐标；不同分辨率的实际像素覆盖率可能不同。界面文字、程序、图标及内置配方均为本项目原创，图像由引擎生成。字体使用浏览器系统回退。应用运行依赖原生 JavaScript 和 Canvas；测试另用 Node、Python、Playwright、Chromium、Pillow。

## 复验

```sh
node tests/core.cjs
python tests/browser.py /tmp/ripple-proof
```

从任意静态服务器可演示。自动测试在临时本地 HTTP 来源打开工作台，加载后让浏览器离线，再控制桌面与触摸视窗。它实际下载文件、读取 PNG 像素、刷新并恢复本地保存、重新导入 JSON，验证 ZIP 所有成员和 CRC，分离灰度墨膜，再独立按纸色、两墨色合成全部 216 万像素。8 位覆盖率取整产生的每通道最大误差为 1。测试保存桌面、手机、调节中和分色预览截图。可通过环境变量 CHROMIUM 指定 Chromium 可执行文件。[实测记录](evidence/v3-run.txt) · [设计、研究与来源](docs/design.md) · [迭代记录](docs/iterations.md) · [独立 V1 评审](reviews/independent.md)

## 本批次最终验收

版本 V3 的代码、修复项和独立复验记录可按提交追溯。[验收记录](reviews/README.md) · [批次报告](../_lab/batches/20261201-b19e74a3/report.md)
