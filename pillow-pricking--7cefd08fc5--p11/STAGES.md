# 阶段记录

## V0 · 四梭手工验证

主要困难是半针重配后原实线必须延续，以及工作点使用顺序与实体针位必须能各自改变。V0 失败条件为 C、T、CT、CTC 中任一手算终态不匹配，或把 CT 的右出口接到下一针后丢失搭档身份。运行 `node v0/probe.js`；ABCD 依次得到 AC|BD、BA|DC、CA|DB、CD|AB；DB 接 EF 做布针后得到 EF|DB。[原型](v0/probe.js) · [输出](evidence/v0.txt)。尚未验证一条带有折返与分支消费的整带。

## V1 · 工作图、单线、落针纸样与重开

2026-12-02。每根线保存连续路径，移动工位重新编译，左/右折返仅改变对应出口的两根线。工作图的交叉压线绘制和纸样的孔心来自同一份输入中的不同描述。打印不含线束。实体孔位由公制文档尺寸、视图坐标、编号和 20 mm 刻度传递。

- `node tests/verify.mjs` 通过。4 个手工排列、9 个逐针人工出口、8 条连续实线路径及唯一终点、13 个孔位，另测工位重复使用、前向引用、重合孔和不可用坐标。移动第 3 个工作针时，配对顺序保持，Pine 折返点及打印孔心随动。[结果](evidence/verification-v1.txt)
- `python3 tests/browser.py --out /tmp/pillow-pricking-shots` 通过。桌面选 Copper 并前进，CT 改 CTC，横坐标由 23 改为 24.5。分别下载 JSON、SVG，在新建的手机浏览器上下文读入下载文件，复核搭档、针法、坐标和无效导入时的前态。检查了按键选择、横向溢出和运行时错误。[桌面截图](evidence/desktop.png) · [窄屏截图](evidence/narrow.png)
- 作者已打开这两张图检查。两屏都能在图上确认编号 2、Copper 的路径以及出口信息。小屏的详细配对需向下滚动；原比例纸样应以实物校准尺复核。
- 待独立审查。建议 V3 增加对改针前后的同线分歧比较，使教师可以只改一个针法或针位，列出搭档第一次改变、不同终点以及只移动几何的情况。

## V2 · 跟线时保留交叉的上下关系

2026-12-03。复现 E 评审记录。用冻结 V1 运行 `python3 tests/crossings.py --root /tmp/7ce-freeze/v1/P11 --observe`。工作坐标 (8.98, 13.2) 为第一针 Twist 的左侧交点。显示全部线时中心像素为 Indigo RGB(68,94,141)。选中 Copper 后变为铜色 RGB(171,72,45)，揭示被选线覆盖了应在上方的 Indigo。改为在每个真实上跨中心绘制短桥及留白，被跟踪线和其余线都保留各自的遮挡。无需改变梭线编译。

`python3 tests/crossings.py` 对照五项实际像素，包括 Copper 下穿、Copper 上压、Indigo 上压、完整图及不参与第一针的 Plum。修复后五项吻合，第一处在跟踪 Copper 时呈淡化上跨色 RGB(169,173,156)。[修前](evidence/crossings-v1.json) · [修后](evidence/crossings-v2.json) · [相对冻结 V1 的完整修补](evidence/v2-crossing.patch) · [V2 源码哈希](evidence/v2-source.sha256)

## V3 · 四梭手势阅读与个性化讲义

V1/V2 可以翻看整针的输入和输出；练习者需要自行推演中间的动作。V3 从每针编译序列读取每一步的前态、后态和上下梭子，图例和下载讲义直接使用同一动作序列。原样的 9 针有 24 个手势，加各针起始位共 33 个停留位置。前后切换可跨针，支持逐针重练。教程中第 2 针从 CT 改 CTC 后，讲义变为 25 个动作，并记录 Copper 的搭档由 Ochre 改为 Flax。

- 运行 `python3 tests/lesson.py --out /tmp/pillow-pricking-lesson`。以手算第一针的三种中间位序和共四个上跨核对实屏，逐一前进后倒退 33 个位置，复查跨针边界及 Restart。核对原样讲义、编辑后下载到磁盘的讲义、离线浏览器解析和 HTML 印成的 PDF。[结果](evidence/v3/lesson.txt)
- 浏览器将同一示例的离线内容打印为 3 页 A4。用 `pdfinfo /tmp/pillow-pricking-lesson/copper-lesson.pdf` 测得 595.92 × 842.88 pt；用 `pdftotext -layout /tmp/pillow-pricking-lesson/copper-lesson.pdf -` 核对 S2.L 与 Ochre、Copper 的最终 S8.L 和最后一针 S9。文件在桌面 Chromium 中禁止 file URL 导航，此处把实际下载的字节交给新的离线上下文解析。HTML 不含脚本或外部资源。[示例 PDF](evidence/v3/copper-lesson.pdf)
- 在最终实现上重跑旧的浏览器导出/复开流程、核心排列检查和五点像素校验，均通过。[工作图验证](evidence/v3/workroom.txt) · [最终取样](evidence/v3/crossings.json)
- 作者实际打开了工作图及手势图的桌面与 390 px 截图。两屏可读出第一针第二手的四根线、选线及灰色压线；手机的线名选择框调整至可完整呈现 Copper，自动换到第二行。[桌面手势](evidence/v3/desktop.png) · [窄屏手势](evidence/v3/narrow.png) · [桌面工作图](evidence/v3/workroom/desktop.png) · [窄屏工作图](evidence/v3/workroom/narrow.png)

保留原有一期截图供复核。打印讲义核验至 PDF，实体针枕的材料、张力及打印机的真实缩放仍需手工验证。V3 等独立复验。
