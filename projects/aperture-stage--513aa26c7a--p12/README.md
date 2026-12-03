# 纸窗深处 · Aperture Stage

为书艺课准备一册能撑开的港湾隧道书。原作包含港口前拱、码头、灯塔、山脊和天空五片纸。用 Python 命令编辑毫米格网、向侧面移动眼睛，再用同一份场景导出正视图、侧视图和两条配对折边。适合在裁纸之前判断某一处要留纸、开窗，还是补一条桥。

![港湾正视、灯塔裁片、左折边与装配页的实际 SVG 渲染](evidence/v1/paper-proof.png)

## 运行与复现

Python 3.9+，标准库。进入本目录后运行，输出目录使用一个新名称。

```sh
python stage.py render examples/harbour.json harbour-first
python stage.py edit harbour-first/scene.json narrow.json --rect 1 40 12 16 12 keep
python stage.py edit narrow.json moved.json --eye 24 60 160
python stage.py edit moved.json final.json --gap 3 26
python stage.py render final.json harbour-edited
python stage.py render harbour-edited/scene.json harbour-reopened
python verify.py
```

打开 `front.svg` 对比正视合成，`side.svg` 看眼睛与平行板的比例。上述第一处编辑把前窗减少 192 mm²。输出 `summary.md` 可逐层读数，`report.json` 可查每个首见格的层内坐标和面积，以及所有悬空组件。原始导出的成品在 [harbour-export](examples/harbour-export/)。

## 改图、查纸桥与装配

- 每层同一格距，左上为原点，右、下为正。JSON 的 `#` 留纸、`.` 挖空。每层长宽一致，四周至少一格连续纸框。命令 `--rect 层 x y 宽 高 keep|hole` 按毫米，只接受对齐格边的矩形。也可直接编辑 JSON 的行图或从前至后重排 layers，再调整各层 gap_before_mm。支持 2 至 8 层、每层 3–64 列和 3–48 行。
- 只共享角点的纸不视为连接。报告中 loose_components 的每项是一块会掉下的留纸，(x,y) 为从 0 开始的格号。用 keep 画一条边相连的路径接回外框后重导。纸桥宽度等于所连格子的实际宽度；单格桥的实际韧性取决于纸材。
- 从 `plate-01.svg` 至最后一页，按原尺寸打印。用尺核对 20 mm 校线。红实线切开，白区取下，浅灰区保留。两条 bellows 单独打印并镜像折叠；每个内层根部双折出贴片，贴到对应层左右边框。蓝短划为根折、点线为跨距中央内折、点划为贴片回折。打开跨距到直线即得目标层距。示例胶耳 4 mm，展开全长 104 mm，深度 72 mm，图示见 `assembly.svg`。大尺寸输入可能需要大幅打印或手动拼页。
- 眼睛在前板之前，距离为正。观察窗口限制在整块前板矩形，射线可以穿过孔或从后续薄板边缘掠过。侧边折纸、胶、纸厚、遮光、手工误差均未进入光学模型。折线为理想铰，尚未打印、测量实物或验证胶接与收折公差。

## 面积、校验与边界

深度 z 上一条坐标 u 的边，投影到前板为 e + (u − e)d/(d + z)，e 为眼睛的横或纵坐标，d 为眼距。取所有纸层格边的投影划分前平面，每个小矩形内首个命中面相同。按前板面积累计，再乘 ((d+z)/d)² 反投影至实际纸层。材料可见百分比的分母为该层留纸面积，前板上的各层命中面积加逃逸面积则等于整张前板面积。只保证有限、平行、无遮挡侧壁的格网薄板。

示例 128 × 92 mm，前孔 7584 mm²，后板实际留纸可见 46.69%，在前平面占 3253.244 mm²。已用同心和偏心的手算窗口、全遮挡与孤岛反例、383 × 283 独立等距射线（首见面积占比最大绝对差约 0.249 个百分点）检验，原始输出见 [verification.txt](evidence/v1/verification.txt)。命令测试还会修改前窗、视点及层距，并重新打开导出场景逐字节复验整包。

## 需求、三个参照与使用条件

犹他大学书艺课程要求学生用重叠的切层构景，并改变视孔和观察角度。实体书艺教学提供了制作方法，本工具进一步把纸桥、前景遮挡、后板可见率和同尺寸裁片联系起来。与翻面书面置换或多平面镜头编排相比，本项目的核心问题是支撑纸带与层间视孔能否同时成立。[University of Utah Book Arts](https://lib.utah.edu/collections/book-arts/community/Tunnel%20Book%20Lesson%20Plan.pdf)

佛罗里达大学的馆藏与制作说明提供了平行分层书的实物参照。这里把每片抽象成有限格网，未复刻其馆藏图案。[University of Florida Rare Books](https://rarebooks.uflib.ufl.edu/research-teaching/tunnel-books/)

Dallas Arboretum 的四片模板和双折边说明指出重排裁片与胶接位置会改变景深。本工具随层数与间隔生成配对折边。三份参照仅作链接与设计依据，原图和模板未打包。项目代码、示例图案和导出均为本项目原创，无第三方运行依赖；实作需打印材料、纸张及胶。[Dallas Arboretum](https://dallasarboretum.imgix.net/wp-content/uploads/2020/05/06092629/Tunnel-Book-Template.pdf)

## 折边相撞检查

运行 `python stage.py render examples/fold-limit.json small-check` 可重现独立审查中的 15 mm 宽、60 mm 层距小书。导出仍可供查图；终端、装配说明和报告给出 L01–L02 在板间距 58.095 mm 处首次碰撞。编辑 `--gap 2 9` 后闭合余量为 6 mm；层距改到 15 mm 时恰在完全压平时接触，真实纸张需另留余量。每段均按两条等长半跨、平行板、对称内收的零厚度构造独立计算。“闭合余量”是平面极限中两中折线间的有符号距离，负数表示数学延拓的穿越量。

## 看半合、闭合和首个接触点

每次导出都会生成 [fold-study.svg](examples/harbour-export/fold-study.svg)。俯视图每行一跨，左列为要求的开度，右列为全书可达的闭合极限。灰线是层边，绿色是左右胶耳，蓝点是由外侧看向内凹的谷折，红圈定位两中折线接触。L01 胶耳贴背面，其余贴前面。胶耳区域需与实际纸板接触；左右折边镜像干配后再上胶。对照 [港湾渲染](evidence/v3/harbour.png) 与 [碰撞小书渲染](evidence/v3/limited.png)。

```sh
python stage.py edit examples/harbour.json quarter.json --opening 0.25
python stage.py render quarter.json quarter-study
python stage.py render examples/fold-limit.json limited-study
```

`--opening` 取 0 至 1，保存在重开场景；未设置时左列取半合。设每段都按同一比例缩短，工具在最早接触处停止整本书。临界小书只能收至原间距的 96.825%，无法达到半开。港湾在半合时全书深 36 mm，L02–L03 的两侧中折线间隔最窄，为 107.215 mm；理想闭合后该跨仍有 104 mm 横向余量。详细参数在 report.json 的 fold_study，包含每个中折线的横坐标和深度。该图供诊断，用裁切页制作；逐层非同步收拢、纸厚和胶耳变形需另行试装。
