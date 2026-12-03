# Pillow Pricking · 梭线针样

为棒槌花边教师准备一条窄幅练习带。用真实身份追踪一根线，改动一针后查看它的新搭档，导出带编号和校准尺的 1∶1 打孔纸样。

## 开始

在本目录运行以下命令。用浏览器访问 http://127.0.0.1:8111 ，无需安装前端依赖。

```sh
python3 -m http.server 8111 --bind 127.0.0.1
```

**V3 教学演示**。选 **Trace → Copper → Hand movements**，在第一针向前两次。Twist 同时显示 Indigo 压 Copper 和 Sage 压 Flax。继续一次，Copper 将压过 Sage。箭头可双向跨针，**Restart stitch** 返回本针起手。**Download lesson** 下载当前改版和所选线的离线 HTML 讲义，可直接打印。示例共 9 针、24 个手势和 33 个可停留的回放位置。[三页 PDF 讲义](evidence/v3/copper-lesson.pdf) · [独立 HTML](examples/copper-lesson.html) · [手势视图](evidence/v3/desktop.png) · [窄屏](evidence/v3/narrow.png)

样例载入 4 对梭子、8 根命名线和 9 针。选 **Trace → Copper**，按右箭头到第 2 针。半针结束，它从 S2.L 与 Ochre 同行；把 Stitch 改为 Cloth，按 **Apply to site**，它会从 S2.R 与 Flax 同行。点图上的编号或下方 Work order 可跳针。

**Save pattern** 下载可编辑 JSON。新开页面，按 **Open** 选择原文件即可恢复。保存的是针样本身，选线和当前阅读位置在打开时重置。展开 Pattern editor 可增删挂线对、调整路线和重新排列工作顺序。错误标出第一处无效步骤，保留前一份可用图。

**Export pricking** 下载公制 SVG，黑点为孔心，H1–H4 为挂线起点，其余数字为落针顺序。打印设为实际大小或 100%，关闭适应页面。先测横尺两端应为 20 mm，再扎孔。[可直接打印的原始样例](examples/pricking.svg)

## 命令行及验证

Node.js 18+ 用于命令行，Python 3 可启动界面，无运行时第三方包。命令行给出每针输入、针位、手势及出口，两边各自包含的实际线名，还列出每根线沿途的搭档。[样例](examples/sampler.json) · [完整指令与路线](examples/instructions.json)

```sh
node compile.mjs examples/sampler.json /tmp/strip.svg > /tmp/strip-instructions.json
node v0/probe.js
node tests/verify.mjs
python3 tests/browser.py --out /tmp/pillow-pricking-shots
python3 tests/crossings.py
python3 tests/lesson.py --out /tmp/pillow-pricking-lesson
```

后三项需要 Python 的 Playwright 和系统 Chromium，测试自启本机临时端口。交点测试通过浏览器栅格化已绘出的 SVG，检查实线究竟位于上方还是下方。[桌面第 2 针](evidence/desktop.png) · [小屏重新打开的改版](evidence/narrow.png) · [阶段与实测](STAGES.md) · [设计取舍](DESIGN.md)

## 针样规则与限制

每个挂线点有唯一 ID、两个线名和毫米坐标。工作点按 sites 数组顺序，各消耗两个仍可用的出口（先左后右），产生本站 ID 加 .L 和 .R 两个新出口。一个出口只消耗一次。图上向下为 Y 正方向；输入点不能低于目标。CT 先交叉中间两根（左压右），再把左右两对各扭转一次（右压左）；CTC 最后再交叉一次。左右折返点上，外侧两根线绕针回到袖口方向。图中放大局部交叉，路径用于教学，不预测张力、线粗或材料变形。中针是这份练习的显式布针方案。

范围为 2–16 个挂线对、1–96 个工作点，覆盖 100 × 160 mm，孔距至少 1 mm。限于 C、T、CT、CTC 及三种针位；更复杂花地与周期纹样需另行编排。最终出口向下展开仅用于区分线束。SVG 标注尽量就近避让孔心和其他编号，如过密会报告排不下的针位。导出尺寸已用坐标和浏览器下载物核实，尚无实体打印机或真实花边枕上的成品证据。

## 工艺及工作流程参照

访问日期 2026-12-02。没有进行用户访谈。下列作者公开演示了教师或制图者能实际操作的过程。

- GroundForge 帮助的第一个练习通过起点或梭子为单线着色；修改针法后重新生成，打印 PDF 内带回返链接。这里同时保留教学顺序、命名搭档和独立可重开 JSON。GroundForge 的多针法、重复地纹与脚边功能更广。[GroundForge Getting started](https://d-bl.github.io/GroundForge-help/)
- TesseLace 的图族可因针位不同产生多个变体，索引明确说明相应 GroundForge 线图在该工作流中相同。因此独立测试保持拓扑与配对不变、只移动折返针时，工作线的折返点与纸样孔位必须同时变化。本项目仍需教师给出拓扑，没有自动生成纹样族。[TesseLace index](https://d-bl.github.io/tesselace-to-gf/)
- Jo Edkins 的半针说明依次进行 C 和 T，结束时混合成对。她亦区分 CT 与由两次半针夹一个针位构成的 Torchon ground；本工具的单点只执行一个选定手势串。[Half Stitch](https://www.theedkins.co.uk/jo/lace/sthalf.htm)
- Jo Edkins 的布针说明在 CT 之后加 C，保持原搭档并交换两对位置。这里将每根实际线对应到手工推演的出口数组，作为独立于画面的判据。[Cloth Stitch](https://www.theedkins.co.uk/jo/lace/stcloth.htm)

示例、界面、SVG 及程序在本项目中原创。未复制外部图样、照片、字体、源代码或教学插图。GroundForge 帮助页标示其代码 GPLv3、页面 CC BY；TesseLace 索引为 CC BY 4.0；Jo Edkins 页面标示作者版权。这里只用链接和自己的说明。

[独立评审和终验记录](REVIEW.md)
