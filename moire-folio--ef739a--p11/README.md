# 摩尔纹对版 · Moiré Folio

一张薄片、一张底版、两组线。水平拖动印页，交叠处会出现一组比单线宽得多的暗纹。这里可以把其中某一瞬间停下来，给它命名，并取走两张有相同定位十字的矢量版。

![桌面操作并重新打开的双层印样](evidence/desktop.png)

## 运行与体验

在项目目录运行以下命令，浏览器打开 [本地印坊](http://127.0.0.1:8000)。无需安装前端依赖。保存的印样属于当前浏览器和网站地址，复访时使用相同端口。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

1. 在 **Study index** 选一副原版。Lunar relay 的偏心椭圆像两枚错开的月影，Tidal hinge 将环线折叠成偏斜的贝壳，Soft collision 让三瓣轮廓随半径扭转。
2. 拖动印页改变相位。也可让印页获得键盘焦点后按左右方向键，按住 Shift 每次移十度。**Ring count** 控制印线数量，**Plate angle** 转第二层，**Orbit radius** 改轨道长半轴。**Phase** 调轨道位置。
3. 单看 **Plate A**、**Plate B**，再切回 **Composite** 观察交叠。窄屏用 **2× detail** 放大中央重叠部分，再按一次回到整页。**Pause motion** 定格当前相位，**Play motion** 从这个位置继续。系统开启减少动态时，页面以静止状态打开。
4. **Save proof** 冻结当前印样，输入名称后在本机保存。刷新后从 **Saved proofs** 打开，同一组矢量线回到原先的位置。
5. **Export plates** 定格并下载 ZIP。其中两张透明底 SVG 为 180 × 110 mm，各带四个共同的定位十字。按相同比例印在同尺寸纸材或透明片上，B 叠在 A 上，按四角对位。屏幕背景色记录在 JSON 的 `paper` 字段。可直接查看[实测导出的样本 ZIP](examples/lunar-relay.zip)。
6. 在另一浏览器打开同一印坊，进入 **Saved proofs → Open an exported proof**，选择原始 ZIP 或解压后的 recipe.json。原版和所有参数会在保存时的精确相位打开，可继续编辑、重新导出，也可单独为该浏览器保存印样。

## 实现与边界

原版均由 `study.js` 的二维参数轮廓生成。各圈在轮廓上取 32 点，用闭合三次样条连接。A 固定，B 绕长半轴为 R、短半轴为 0.48R 的椭圆平移，同时叠加角度设置。自动运动按经过时间每秒走 16 度，手动相位与自动相位使用相同的变换。保存保留内部相位精度，面板只显示整度。预览与分版输出共享路径和变换函数。SVG 分版使用直接描边和单层几何，导出时无外部字体、图片和脚本依赖。

- 数字叠层使用 SVG 的先后覆盖和抗锯齿。实物墨水吸收、叠色、网点、透明片厚度及打印机套准尚未实测。
- 在约 360 像素宽、设备像素比为 1 的图上，三个默认配方的最小局部线距为 2.99、2.18 和 2.68 像素。高密度时最紧处可能低于每周期两像素，使用较大的预览或矢量版可观察更多细节。
- 浏览器的本地存储可随清理网站数据而删除。带走原始导出 ZIP 或里面的配方 JSON，就能在干净的浏览器档案中重开。文件导入支持本项目原版 ZIP；若自行重压缩，请改选其中的 recipe.json。
- 负责人为 `/root/p11`，具体登记见 [project.json](project.json)。本项目是 A 类交互艺术，价值是让观察者主动制版、寻找并保留干涉图形。近邻项目 overprint-studio 的重点是套色，而本项目的图形来自两组线的相位关系。

## 验证

V0 在 1° 采样间隔下计算邻圈之间的法向距离，并模拟一维栅格在单像素取样时的频率折返。56 圈方案三个系列均有低于两像素的区域，因此 V1 将范围设为 15–28，减弱贝壳的局部压缩，采用较疏的默认版。已保留[脚本](evidence/sampling.cjs)和[原始数表](evidence/sampling.json)。

V1 使用 Chromium 156 和 Python Playwright 真实操作鼠标、键盘和模拟触屏，修改所有参数，暂停及恢复，再保存、刷新并重开。用 ZIP 和 XML 解析器检查下载文件，两个 SVG 的页面几何和定位标记相同，每层路径和变换都与当前预览对应。另核验了系统减少动态初始状态、小屏无横向溢出及页面脚本异常。查看[功能运行记录](evidence/workflow.json)、[桌面截图](evidence/desktop.png)及[手机全页截图](evidence/mobile.png)。测试在临时本机 HTTP 地址运行。重新执行会生成截图和同名示例 ZIP。

```sh
node evidence/sampling.cjs
python3 evidence/check_workflow.py
```

浏览器验证需要 Python Playwright 与 Chromium。可用环境变量 `CHROMIUM` 指定后者的可执行文件。V1 自审发现索引箭头缺字、绿色印版沿用了橙色底边。将箭头改为矢量并令图框随纸色后已重拍两张截图。修正前图段见[箭头](evidence/before-glyph.png)与[纸边](evidence/before-border.png)。

### 独立评审后的修正与深化

V2 对照[评审原始记录](../_lab/batches/20261202-ef739a/reviews/P11/p14.md)，在仅输入空白时显示具体的改正方法，并同步原生表单有效性；再次输入可见字符即可保存。加大拖动提示，在手机上单独成行；两倍细节视图让绿版中心的密集线条更易区分。[手机细节截图](evidence/mobile-detail.png)

V3 增加版本化配方与原始 ZIP 的导入。Chromium 156 在第二个独立浏览器进程、全新档案、零条本机印样下，分别读取当次 ZIP 与 V1 留存的配方 JSON。小数相位分别为 64.77565632458234° 和 64.77565632458231°；重新导出后，两次的配方数值均精确相等，各自的两张 SVG 都与其原件逐字节一致。七种无效文件（含失真的环数、超界相位、缺尾 ZIP 和改动的 JSON 负载）均被拦截并显示可纠正的原因，之前的印样仍可使用。复现见[完整运行](evidence/workflow.json)和[V1 兼容样本](evidence/v1-compatibility.json)。目前实测的是两个独立 Chromium 进程，未运行 Firefox、Safari 或实体印刷机。

## 设计、来源与材料

[设计与参照](DESIGN.md)记录四种构图、三个实际研究的作品或项目，以及比较方法和剩余差距。项目在 2026-12-01 至 12-02 查阅工作区 Codex Designer 的 SKILL、wish-toolkit、design-methodology、craft-patterns 及 daylight-editorial-serif 示例，将核心图形交给浏览器原生 SVG。工作区 Python Playwright 和 Chromium 用于运行验证。没有图像或代码取自参照。标志、曲线、配色与线性图标在本项目内绘制，字体沿用用户设备。运行时没有第三方代码或外部素材授权要求。
