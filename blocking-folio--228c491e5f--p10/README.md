# 走台册 · Blocking Folio

舞监可以把一句对白、到位秒数和演员的位置记在同一份提示本中。移动演员或错开到位时间后，平面图立即更新，并标出途中重叠的位置与时间。整本可离线归档为项目文件，也可生成带比例尺的场次图和逐演员提示页。

![走台册桌面实拍](evidence/desktop.png)

## 排一遍《雾港末班船》

1. 下载本目录并打开 `index.html`。受管浏览器若限制本地文件，可在本目录执行 `python3 -m http.server 8000 --bind 127.0.0.1`，访问 `http://127.0.0.1:8000/`。运行时使用原生浏览器 API，无需包管理器或联网。
2. 样剧《候船室》中，守灯人和旅客各在第 8 秒到位。点「走位复核」下的相遇记录，时间会跳至第 4 秒，两位都在 (6, 3.5) 米处。箭头记录走向，空心方块表示终点。
3. 点第 8 秒旅客的对白「船还没有走。」，把到位秒数改成 16。最近点检查立即重算，本场的重叠数由 1 变为 0。
4. 用「新增演员」填起点与半径。在所需秒数拖动字母圆标，当前位置会写成一个定点。也可以按「＋定点」直接输入角色、到位秒数、坐标和对白。点已有对白可重定时或改词。在手机上触碰两人相遇的位置，会列出可选演员，点姓名即可修改这一刻的走位。点演员或布景的名称可改名和改参数。
5. 「场地设置」可以更改剧名、场名及场地尺寸。「＋场次」增加空场，底部的「新建空白项目」可从自己的剧本开始。删除与刚刚完成的编辑均可用「撤销上次编辑」回退一步。
6. 「保存项目」下载 JSON，「打开项目」可在另一台电脑续排。浏览器同时写入 IndexedDB 草稿，成功后页首显示「已存本机」。首次打开新版会读取旧版草稿。单个项目文件的上限为 32 MiB，导入与导出共用字节限制。「导出图册」下载一份独立的 HTML，打开后即可打印或另存为 PDF。每场先给出全场图和复核记录，再按演员列明坐标、秒数与对白。跨页时图中保留上一页末点，折返同处用多个点号标明先后。

[原始样剧](examples/last-ferry.json) · [修正后的项目](evidence/rehearsed.json) · [可打印图册](evidence/rehearsed.html) · [实际打印 PDF](evidence/rehearsed.pdf) · [触屏实拍](evidence/mobile.png)

## 两个标签页同时排练

如果另一页已经保存了新版本，当前页再提交编辑时，页首会显示「草稿冲突」。已确认的版本保存在本机，当前页仍可继续编辑。**关闭冲突页之前，点「导出本页副本」并确认 JSON 已下载**，以后可以用「打开项目」继续排这份副本。

想在当前页接着改另一页的已确认稿，点「取回已存稿」。确认后会先请求下载当前页副本，再读取本机草稿；取消会留在当前页。刚切换后也可以用「撤销上次编辑」回到原来的冲突稿，再次导出。两份稿子的对白可由舞监核对后合并。[双页实测](evidence/dot-r1/README.md)

## 工作流依据与三个参照

| 可核实的依据 | 对本作的具体影响 |
|---|---|
| University of Portland 舞监手册建议用面对剧本文字的空白页记走位，可将每次动作编号并用彩笔或箭头画于地面图。记录需能交给另一位舞监。 [手册 · Notating Blocking](https://www.uptheaterhandbook.com/appendicies/sm-handbook) | 对页同时显示对白和地面图。输出的每张角色页重复场名、方向和比例尺。|
| Boltz 的戏剧实践教材讨论文字、缩写和简图等走位记录方式，以及记录对复排和替补的用途。[Blocking Notation](https://human.libretexts.org/Bookshelves/Theater_Film_and_Storytelling/Technical_Theatre_Practicum_%28Boltz%29/01%3A_Chapters/1.10%3A_Blocking_Notation) | 角色单页将一句提示对应到秒数及以米表示的坐标。|
| Stage Write 的 spacing charts 通过拖动演员或布景图标、箭头和笔记记录交通路线，也能将图与剧本关联。[Stage Write](https://www.stagewritesoftware.com/) | 演员身位可以直接在图上移动；加入连续几何复核，让导演能比较两种错开时序的方案。|

需求依据来自教学与专业工具的公开工作流。对白与连续时间关联、自动发现重叠、离线复排的实际节时和受众规模尚无现场数据。样剧、对白、路线、标志和纸面样式均为本项目原创。

## 连续走位的约定

坐标原点为图上左后角。X 向右，Y 向观众。演员为圆形，布景为轴对齐矩形。每位演员在自己相邻的定点间按直线等速移动，第一点以前和末点以后停留。全场从零秒开始，到全体最后一个定点结束。单点演员可以全程站定。场地限制输入中心坐标与布景范围，舞台边缘留出的净距由舞监决定。

- **演员之间。** 将两套定点时刻合并。各小区间内的相对位移为线性函数，用二次距离函数的最小值判定，并解出进入和离开半径和的时间。只写入有实际重叠的区间。相切视为正常擦过。
- **演员与布景。** 再按轨迹跨过矩形四条边所在直线的时刻切分。对矩形作最近点投影，在每片上线性计算距离并解出重叠区间。这样矩形角附近保留圆角几何。
- **读数。** 每次复核列出重叠区间、最近时刻、距离、身位阈值与该演员坐标。界面显示保留至多两位小数，判断使用原始精度。靠得很近的角色有独立字母标注，脚下轮廓仍在真实坐标。此模型用于讨论排练调度，走弧线、加减速、转身、出入场及移动布景需要另行记录。

## 视觉取舍

按照 Codex Designer 的原生分支，比较了四种方向，随后在实际浏览器上操作和读图。[原生工作流](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/SKILL.md) · [设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md) · [纸面目录示例](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/examples/05-tactile-paper-directory-and-cards.md)

| 方向 | 排版、色彩与操作 | 取舍 |
|---|---|---|
| 正投影蓝图 | 蓝底细网格占满页面，在图上直接改坐标 | 几何精确，但难快速读对白 |
| 剧本对页 | 暖纸、深绿细线、中文衬线场名；对白对照有比例尺的舞台 | 选用。时间、词与图在同一视野，小屏优先显示图 |
| 乐谱式打点 | 横向时间作谱线，每位演员占一行 | 跨角色时序清楚，穿景判断需要第二张图 |
| 侧台透视 | 深色翼幕、透视线、近大远小的角色 | 适合气氛预演，纸面坐标易产生歧义 |

每位角色同时用字母及颜色标记；焦点有描边，所有编辑均有数字表单替代拖拽。无自动播放，按播放键后可随时暂停。离线使用系统中文字体回退。

## 验证与文件

```sh
node tests/v0.cjs
node tests/engine.cjs
python tests/browser.py /tmp/folio-evidence
python tests/archive.py
python tests/picker.py /tmp/folio-evidence/picker.json
```

大型归档回归还需 Playwright 配套 Firefox，可用 `python -m playwright install firefox` 安装。该回归会生成并在 Chromium 与 Firefox 间传递 20 场、10,240 个定点的剧本，逐场核对角色与点数、比较全部数据，并测试重新载入草稿和非法输入。临时生成的大文件不纳入仓库。[跨浏览器结果](evidence/archive-after.json)

核心测试使用 Node 标准库。浏览器复验另需 Python Playwright 和 Chromium，通过临时回环服务器运行。浏览器脚本涉及常规点击、输入、鼠标拖动、移动设备触控、JSON 重新打开、独立打印 HTML 与实际 A4 PDF。提交的 PDF 是已修正四演员工作稿，含总图和四张演员页。

- `engine.js` 包含数据验证、时刻并集、插值和连续检测。每场容纳 18 位演员、24 件矩形布景、512 个定点，每册最多 20 场。命名冲突、非递增的导入时间轴、越界数据和非法数值会被拒绝；导入失败保留当前项目。
- `archive.js` 管理 UTF-8 文件字节限制、序列化和 IndexedDB 草稿。
- `drawing.js` 生成可缩放的舞台图和独立打印文档。`app.js` 处理场次、表单、播放、指针操作、撤销、保存和恢复。
- `sample.js` 内嵌演示项目以支持本地文件打开。`examples/last-ferry.json` 可直接导入。
- [阶段记录与验收](evidence/stages.md) · [几何算例输出](evidence/v1-tests.txt) · [浏览器实跑摘要](evidence/browser.json)。

负责人为批次 20261201-228c491e5f 的 P10 独立作者。目录为 `blocking-folio--228c491e5f--p10`。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
