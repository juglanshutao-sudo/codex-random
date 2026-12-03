# Turnleaf Folio · 退潮以后

同一张纸写着五首诗。先向内折左翼、再折右翼，第二行读作「轻轻 漫过 昨日」。把两翼展开、倒换折序，第二行成为「轻轻 收进 衣襟」。两个版本共用第一行和第三行。作品由活动书作者设定每个折态的句子，软件逆向求出实际要写在正背面的文字。

[打开离线工作台](index.html) · [双面 A4 印样 PDF](exports/duplex.pdf) · [五态读本 PDF](exports/readings.pdf) · [可编辑原稿](examples/tidebook.json)

## 先读，再改

1. 用现代浏览器打开工作台。默认是第四态《回声》。在「折法对照」选第五态《衣襟》，再点第二行中格。字面索引会显示左翼背面第 2 行第 2 列 `L-B-2.2`、覆盖关系和共用它的读态。键盘可用 Tab 与 Enter 操作。
2. 选第二态《收灯》。在「当前诗句」把首行中格「把」改成「替」，点「应用并求解」。页面标出 `C-F-1.2` 同时被《木纹》要求写「把」、被《收灯》要求写「替」。保存配方仍可用。将「替」改回「把」即可印刷。也可直接打开[矛盾原稿](examples/conflict.json)。
3. 在「折图与配方」可改作品名、作者、行列、两个纸翼的窗口和每个读态的折叠顺序。切换读态仅变更预览。文本编辑须应用才会入稿。浏览器尽可能在本机保存已应用配方和当前读态。跨浏览器迁移或备份请用「导出作品 → 可编辑配方」和「打开配方」。
4. 「导出作品」可下载正版、背版 SVG、两页 A4 印样 HTML、逐态读本 HTML 及 JSON。两个 HTML 均可离线打开并由浏览器打印或另存 PDF。系统禁止打开本地网页时，在此目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`，访问 `http://127.0.0.1:8000/`。

## 制作纸本

一张横向 A4，实际大小 100%，双面**沿短边翻页**，关闭页眉页脚。手动双面时，保持上边不变，纸张围绕竖轴左右翻面。第二页图形的位置已按此方式反排，文字正常向上。

1. 检查 50 mm 标尺。将纸对光，在两个方向核对四角十字与相同数量的定位点。
2. 正面向上，沿深色外框裁下长条，沿红色内框移去全部窗口，本作共八个；保留孔之间的纸桥。两条竖向深色虚线是谷折铰链。细灰色格线用于定位。
3. 从完全展开开始，把所示纸翼逐一朝中央折平。后折翼在上，只按中央九格逐行从左到右读。每次换序先将两翼展开。折后可与[逐态读本](exports/readings.html)逐字比对。
4. SVG 印样有物理单位。单独打开时确认使用 A4 原尺寸。预制的双页 PDF 已包含字体。不同打印机的不可打印边缘、套准和厚纸折损尚待实物试印。

## 配方与机制

折图由固定的中央长方形和两片等宽纸翼组成。每个面板 88 mm 宽，每行高 21 mm。支持 1–5 行、2–4 列；每格 1–4 个非空白字符；1–20 个命名读态。正面展开时，各翼均以自己的左上角为第 1 行第 1 列。开窗位置用 `[行,列]` 表示，贯通正背面。每翼只作一次绕竖铰链的 180° 内折。指定顺序只含 L、R，空数组为平摊。

纸折向中央后，翼的第 c 列落到中央的第「列数 + 1 − c」列，背面朝上。窗口允许看到下一层。求解器找出每个读态每个诗格实际露出的物理字面，把所有要求按纸面地址归组。组内同字即可只印一次；组内有两个不同字就返回一对矛盾要求及完整清单。未被读到的字面留作无字格。给定折图与折序后，各格的可见字面已确定，因此归组冲突也构成无解证明。[求解源码](src/folio.js)

这是一份固定双翼的平面终态模型。活动铰链数量、方向、部分折角和纸张碰撞没有作为输入。与折痕动画、装订拼版、旋转查表项目的区别在于，同一实际纸面必须同时满足不同遮挡状态下的读句。读本保留纸面 ID 便于核对，纸条为可剪可折的成品。

## 运行与复验

读者只需浏览器或 PDF 阅读器。重新建包用 Node 18+，无需 npm 安装。以下命令在本目录运行，第二条可替换为自己的 JSON 与输出目录。输出目录中的同名工作台与静态文件会更新。

```sh
node tools/v0.cjs
node tools/build.cjs examples/tidebook.json /tmp/my-turnleaf
node tools/boundaries.cjs
```

编译器遇到矛盾，以状态码 2 输出含物理地址、读态、行列、冲突词的 JSON。由相同配方重建的工作台、SVG 和读本 HTML 可逐字节比对。

可选自动制 PDF、实际印样审计与界面回放需要 Python 3.11+、Chromium、Playwright、PyMuPDF，重绘设计草图另需 Pillow 和 Noto CJK。此处实际使用 Python 3.12.14、Node 24.22.3、Chromium 156.0.8078.79、Playwright 1.62.0、PyMuPDF 1.26.6 和 Pillow 13.0.0。

```sh
python -m pip install playwright pymupdf pillow
python tools/make_pdf.py /tmp/my-turnleaf/exports
python tools/press_oracle.py --pdf /tmp/my-turnleaf/exports/duplex.pdf --recipe /tmp/my-turnleaf/exports/recipe.json --reader /tmp/my-turnleaf/exports/readings.pdf
python tools/browser_check.py
python tools/press_oracle.py --controls --images
```

最后两条重演原创示例，更新工作包中的 PDF 与截图。回放脚本在随机本机端口临时启动服务器。审计脚本独立解析实际双面 PDF 的裁框、开窗框、文字包围盒与位置，在点单位中投影纸片；它不导入 JavaScript 求解器。它另检读本 PDF 的逐态文字。`--controls` 专用于有区分度的样例，要求三种故意破坏的解释都能被检出。

## 实测证据与设计取舍

| 项目 | 已观察结果 |
|---|---|
| 原创《退潮以后》 | 45 个诗格要求归并为 19 个独立字面。五个终态均从 PDF 完整还原。 |
| 数字印样 | 双面印样 2 页，读本 5 页。设计 A4 297 × 210 mm；PDF MediaBox 实测 297.011 × 209.889 mm，标尺 49.999 mm。八窗正背最大数字偏差 0.012 mm，通过窗口时最小字框余量 3.888 mm。 |
| 反例与基线 | 45 格中，正确投影错误 0，颠倒折序错误 4，背版不翻错误 26，永远只读中央底页错误 26。 |
| 边界 | 固定种子 10648，15 种行列尺寸 × 5 概率开窗，共 75 图、3375 格，多层全部通过；12 种坏输入被拒绝。 |
| 交互 | 桌面 1366×920、移动 390×844 实操选态、字面追溯等；导出各类型文件、重开 JSON、重载存档、输入错误及修复留有运行记录。320 到 1024 像素的附加视口检查未发现横向页面溢出。 |

[印样正向审计](evidence/press-oracle.json) · [边界记录](evidence/boundaries.json) · [浏览器操作记录](evidence/browser.json) · [冲突见证](evidence/conflict-witness.json) · [版本记录](VERSIONS.md)

四个布局方向采用同一首九格诗、相近页面面积绘制并打开比较。A 标本台将单张大读页与全部折序并置；B 裁切桌便于装配，但首次看不到换序后的文字；C 并置书墙便于比较多态，不过窄屏会使单格太小；D 分镜带适合教单次动作，比较两种相反的次序需要回跳。选择 A，窄屏将折法移到读页下方，另保留全态导出的读本。实际打开过桌面、窄屏、冲突画面、两面打印渲染和读本渲染。初版 A5 读本每态多出一空页，减小读页面宽后重新导出并核实为五页。[四种方向](evidence/directions.png) · [桌面](evidence/desktop.png) · [窄屏](evidence/mobile.png) · [冲突](evidence/conflict.png) · [正版实样](evidence/printed-1.png) · [背版实样](evidence/printed-2.png) · [读本实样](evidence/printed-reading.png)

## 依据与授权

- Smithsonian 纸艺课程展示了翻翼揭露文字或图像，给出了制作此类机关书的教学任务。此处将其推到作者按多种读态反求字片的场景；使用规模与读者自学装配速度未调查。[History on Stage 纸艺课程](https://www.sil.si.edu/pdf/paper_engineering_lesson_plan_final_rev.pdf#page=13)
- Origami Simulator 用网格和折痕展示动态折叠。本作选取离散终态来精确核对覆盖顺序，保留平折层序，连续动力学未建模。[Origami Simulator](https://origamisimulator.org/)
- FOLD 格式将折痕图、几何和折叠状态编码为可交换记录。这里用可印到实体上的面与格地址追溯字词，当前配方仅支持自己的固定双翼格式。[FOLD](https://github.com/edemaine/fold)
- 设计过程采用已登记的方法分支，按同输入比较四种布局、实操大小屏，并复核最终印刷渲染。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md)

诗作、纸图、界面和源码均为本项目原创。源码按 MIT，诗词、原创图形与示范印样按 CC BY 4.0 提供，署名 Turnleaf Folio。外部参考只用于查阅。网页使用系统字体，预制 PDF 含打印引擎所用字体子集；字体各自遵循其原许可。[许可说明](LICENSE.md)

## 工作台隔离与旧存档

每份工作台以发布路径和编译时原稿摘要共同标识。两本书可在同一网站同时编排；回到各自网址可找回已应用的配方、所选读态、编辑标签及待应用的文字。切换目录和同目录的 index.html 可找到同一份存档。重新发布到新路径或改换内嵌原稿会建立独立存档，迁移请导出后打开 JSON。

V1 旧存档仅有一份全域记录，没有所属网址。原稿完全相同时自动迁入并保留读态；遇到已经改过的旧稿，页面先展示内嵌作品与旧稿名称，点击「在此恢复旧稿」才会载入。旧记录仍保留。同源双册的旧版失败、修复验证与 V2 快照见[复现日志](evidence/v2/before.txt)、[双册与迁移实测](evidence/v2/after.json)及[阶段哈希](evidence/v2/hashes.txt)。

## 实物试印记录与数字套准模拟

打开[本作试印记录](exports/trial.html)，或在工作台导出自己的记录页。纸上验证先填纸张、两面 50 mm 标尺实长及左上单点十字的水平、垂直偏移。从正面向光看，以向右、向下为正，另三角偏差与打印设置可填备注。

从展开开始依次折出《回声》和《衣襟》，每次换折序前将两翼打开。将每格实读文字录入对应的读态；遮挡填「□」，没读的留空。按「核对已录字格」查看错读、遮挡、相符与未读，并导出 JSON。记录含作品原稿、纸张、测量、读序、实读和逐格结果，可重开核对。格式相同但作品不同的记录会被拒绝。[手机操作实图](evidence/v3/trial-mobile.png) · [桌面核对实图](evidence/v3/trial-desktop.png)

数字标校工具直接读取实际两页 PDF 的字框、裁线、窗口和左上定位十字。以正面为基准，背版按两面实测标尺之比围绕该十字等比缩放，再施加记录的水平和垂直位移。折叠后的目标格和所有上层开孔形成允许读字的范围。每格报告字框到该范围的最小净距，负数表示越界风险。同一组数值可以直接传入，也可以用记录 JSON 驱动。

```sh
python tools/registration.py --dx 0 --dy 5 --ruler 50 --front-ruler 50
python tools/registration.py --record evidence/v3/sample-digital.json
python tools/storage_check.py
python tools/trial_check.py
```

六组数字条件各检查 45 格，无偏移为 0 格触界，上下各 5 mm 均为 6 格触界，仅将背面 50 mm 标尺缩为 48 mm 时为 5 格触界。均匀缩放和平移模型没有加入纸张弯曲、剪切、旋转或人为误读。格数统计使用字框，表示接触裁边或目标格边界的风险。实测需要读者自己的纸样。此版的纸上测量与真人盲读均为 0 次，随包观察记录系数字演练，涵盖 16 格相符、1 格模拟错读、1 格模拟遮挡与 27 格未读。[六组模拟结果](evidence/v3/registration.json) · [合成记录](evidence/v3/sample-digital.json) · [最终 PDF 复核](evidence/v3/final-oracle.json)
