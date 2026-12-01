# Nib Foundry · 宽尖字样铸坊

把一条中心线写成能放大、套色和印刷的宽尖字样。浏览器工作台能绘制和修订笔画，命令行也能从同一份源稿排出透明 SVG 和带路径分解的校样。示例 **Folio** 是本项目绘制的连笔字，两个 o 的封闭字腔、f 的下降环和 i 上的独立笔印均保留在墨迹中。

![Folio 的实际印刷校样](evidence/press-proof.png)

## 开始书写

在项目目录运行以下命令。依赖是 Python 3.10+ 和带 GEOS 的 GDAL Python 绑定。本项目在 Debian 自带的 `/usr/bin/python3`、GDAL 3.10.3 和 GEOS 3.13 上验证。Debian/Ubuntu 的绑定包名为 `python3-gdal`。使用其他 Python 环境时，选择能执行 `from osgeo import ogr` 的解释器。

```sh
/usr/bin/python3 -B nib.py studio --port 4313
```

打开 <http://127.0.0.1:4313>。程序只监听本机，版面、计算和保存均在本机完成。

1. 从 **Folio** 开始，或点 **New sheet** 建空白稿。进入 **Draw stroke** 后拖出轨迹，轻点留下单个笔印。
2. 在 **Active stroke** 选一笔。将 **Nib angle** 从 −34° 改为正角，观察同一中心线的粗细方向如何交换。调整 **Nib width** 和 **Stroke terminals**，分别控制接触面宽度以及入笔、出笔的收尖。
3. 在 **Edit nodes** 拖动圆点，或在 **Selected node** 输入节点序号与 X/Y。**Insert after** 在下一段中点插入节点；在末尾会增添一个横向相邻点。**Remove node** 去掉多余转折。**Undo** 可回退最近 35 步。
4. 在 **Document & stroke** 改名、换墨色或移除整笔。**Save source** 保存可继续编辑的 JSON，**Open source** 恢复原笔画。当前浏览器也会在轮廓计算成功后保留最后一稿。
5. **Export SVG** 下载一个透明 SVG，墨迹是单条可填充的复合路径。**Proof sheet** 下载带纸色、中心线和可见墨迹面积的独立 SVG 校样。

[桌面工作台](evidence/studio-desktop.png) · [窄屏工作台](evidence/studio-mobile.png) · [精调节点](evidence/node-inspector.png)

## 用命令行排字

```sh
/usr/bin/python3 -B nib.py export examples/folio.json my-folio.svg --proof my-proof.svg
```

输入、字样和校样使用不同文件名。可直接打开随附的[可编辑原稿](examples/folio.json)、[透明矢量字样](examples/folio.svg)和[校样](examples/press-proof.svg)。需要纸张物理尺寸时，在排版软件中按 SVG 的比例设置成品宽度。

最小源稿可以手工编辑。画板坐标从左上角起，X 向右，Y 向下。角度零为横放的笔尖，正角顺时针旋转。

```json
{
  "version": 1,
  "title": "Turn",
  "size": [160, 100],
  "ink": "#22281f",
  "strokes": [
    {"name": "Fold", "width": 18, "angle": -32, "ending": "exit",
     "points": [[28, 75], [64, 22], [92, 75], [127, 42]]}
  ]
}
```

每条笔画独立设定宽度 2–64、角度 −90° 至 90°。端点支持 `cut`、`entry`、`exit`、`both`。画板两边分别为 10–4000 个单位，轨迹点位于板内，每份源稿最多 128 笔和 4000 个节点。中心线以百万分之一画板单位的精度进入几何计算。笔画越过纸边的部分会裁切，所有面积只计纸上油墨。

## 墨迹怎样生成

扁笔尖采用厚度为宽度 12% 的矩形接触面。笔尖在相邻采样位置之间平移和线性缩放，两端接触面的凸包给出这段的完整扫掠区域。收尖位置按累计弧长计算，必要时在折线中补上断点。收尖长度为 1.5 倍笔宽，短笔最多用一半弧长。重复采样会合并，单点保留完整笔印。所有笔段做面并集，然后与画板相交。SVG 用 even-odd 填充分离的岛和字腔，交叠笔画共用墨面。

输入是固定角度的折线。光滑书写由密集中心线采样实现。文件保存几何、命名和笔尖参数，不含字体、压感或书写速度。工具输出单色字样和屏幕校样；物理打样与实际承印材料未测试。

## 验证

```sh
/usr/bin/python3 -B evidence/spike.py
/usr/bin/python3 -B -m unittest discover -s tests -v
python tests/check_print.py
```

印刷复核需要 Inkscape 和 Pillow。它会重排两份 SVG，逐字节对照发行样张，再用 Inkscape 以四倍尺寸重开透明字样，以实测 Alpha 面积对照几何面积。若 GDAL 解释器路径不同，为该命令设置 `NIB_PYTHON`。

浏览器回归需要 Python Playwright 和 `/usr/bin/chromium`。保持工作台运行，在另一个终端运行以下命令。脚本会实际操作鼠标、键盘和文件下载，并把截图写到指定目录。使用其他端口时设置环境变量 `NIB_URL`。

```sh
python tests/studio_smoke.py /tmp/nib-foundry-smoke
```

[阶段、参照与设计记录](evidence/development.md)
