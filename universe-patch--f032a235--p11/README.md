# Universe Patch · 灯位编址

为舞台灯光助理制作的离线 DMX 补丁工作台。按宇宙查看 512 个地址，录入灯具模式和占用宽度，保留现场已有设备的地址，预览分配差异，然后输出可带到剧场的地址表。所有读写均在浏览器本地进行。

![双宇宙示例的工作台](evidence/desktop.png)

## 运行

在本目录启动本地静态服务器。应用没有构建步骤或线上依赖。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

打开 [127.0.0.1:8080](http://127.0.0.1:8080/)。首次打开会装入原创示例 *Night Transit*。如果已有草稿，选择 **Open** 重新加载 [night-transit.patch.json](examples/night-transit.patch.json)。

1. 点击 **+ Fixture** 或 **+ Reservation**，填写灯号或保留区编号、模式或用途、位置、宇宙、通道数与起始地址。起址留空表示待分配。固定灯具与保留区必须有起址。点击现有记录可修改或移除，在 **View universe** 中可切换或增加宇宙。
2. 在地址图选择一个通道查看灯号和模式。键盘选中地图后使用方向键、Home、End 定位，Enter 编辑该通道唯一的占用记录。每行 32 格，左边数字为行首通道号，顶部刻度为行内偏移。
3. 点击 **Preview allocation**。示例中灯号 122 将占用 **U01 / 029–036**，灯号 202 将占用 **U02 / 004–006**。预览保留所有固定项和已有的无冲突地址；按 **Apply 2 changes** 写入，**Undo** 可撤回最近的编辑。
4. **Save project** 下载包含全部宇宙、位置、模式、保留区及固定状态的 JSON。**Open** 可在另一台电脑上重开。浏览器另存一份本地草稿；浏览器清理数据后使用工程文件恢复。撤销保留当次会话最近 30 次操作。
5. 交接区显示所有宇宙的待分配和重叠项。处理完后，**Export CSV** 导出 UTF-8 BOM 表格，**Print sheet** 生成按宇宙及起址排序的现场清单。CSV 会给公式样式文字加单引号；工程 JSON 保留原值。

示例共 8 灯、2 个保留区、2 个宇宙。灯具通道数来自真实的 CHAUVET DJ SlimPAR 56 和 Intimidator Spot 260 产品规格，演出与布置为合成示范。源码和文档的原创部分采用 [MIT 许可](LICENSE)。第三方参照仅以链接和技术事实使用。[立项、资料逐项比较与四种设计方向](docs/design.md)

## 算法与输入

每宇宙独立使用 1 至 512 的闭区间。先锁住保留区与固定灯号，再按工程记录顺序保留已有的无冲突位置；其余灯按记录顺序进入首个足够宽的连续空区。预览对完整工程复制运算。任何宇宙失败都不会写入部分结果。固定重叠时显示具体范围和占用者，空间不足时显示灯号、需用宽度和剩余最长空区。首适应可能错过可行布局。失败后可选择 Try other gap assignments 尝试其他空区组合，或调整灯具起址与所属宇宙。已验证的反例见 V0。

第 1 版工程结构见示例。支持 1–64 个逻辑宇宙、最多 2048 条记录；灯号与保留编号在全工程内唯一、区分大小写。每条灯具模式使用一个连续足迹。用户录入时需从对应型号与模式的说明书核实通道数。工程只规划地址，不发送设备指令。

## 验证与成品

```sh
node tests/spike.cjs
node tests/core.cjs
python3 tests/browser.py --out /tmp/universe-patch-check
```

前两条只需 Node（实测 24.22.3）。第三条需要 Python 3、Playwright（实测 1.62.0）及 Chromium（实测 156.0.8078.79），会自行启动仅限回环地址的测试服务，将真实浏览器截图、下载的文件与打印 PDF 写到指定路径。可用 `python3 -m pip install playwright` 与 `python3 -m playwright install chromium` 配置浏览器验证环境，若系统安装了 chromium 则优先使用系统版本。

运行结果节选：

```text
PASS  U1.512 exact fit, independent U2.1–512, input preserved
PASS  free gaps [3,2], requested [2,3]: first-fit misses feasible starts [5,1]; failure is atomic
PASS 400 seeded three-universe projects; 350 complete atomic plans, 50 blocked
PASS JSON download/import/reload, rejected input preserved state, CSV re-read, printed all 10 records
```

* **V0。** 目标是验证地址边界和分配失败语义，完成了闭区间核心、固定优先与全单原子预演。固定重叠一格、末位 512 和贪心反例均已复现。当时仍需交互与交接链路。[可运行原型验证](tests/spike.cjs) · [实测输出](evidence/v0.txt)
* **V1。** 新增编辑工作台、双宇宙范例、保留区、草稿、撤销、工程重开、CSV 和打印清单。浏览器在桌面与 390 px 窄屏完成增改、错误恢复与文件回读。已检查导出的单页 PDF 与两宇宙 10 条记录。首适应的碎片化反例仍成立，设备库、布线图和控台文件不在本版能力内。[测试脚本](tests/browser.py) · [预览](evidence/preview.png) · [阻塞诊断](evidence/blocked.png) · [窄屏](evidence/mobile.png)
* **交接制品。** [分配后的可重开工程](evidence/applied.patch.json) · [现场 CSV](evidence/handoff.csv) · [现场打印 PDF](evidence/field-sheet.pdf)

V0/V1 证据为作者实测。独立评审、后续修订和最终验收由批次流程另行记录。

### V2 · 现场定位复验

地址图下方的通道输入框可直接跳到 1–512。待办按钮列出宇宙编号和灯号，固定碰撞弹窗可直接编辑占用者。390 px 视口实跑导入、编辑 90 字符位置、60 字符灯号、120 字符工程名后，页面宽度仍为 390 px，地址列完整可见。复核输入及命令见 [评审记录](reviews/visual.md)，[手机长字段](evidence/mobile-long-fields.png)。本轮保留此前已修正的导航与样式，修正测试里同名 Rename 按钮的选择范围并再次回读交接文件。首适应仍按原记录顺序分配。

### V3 · 碎片空区与回退分配

点地址图下方 **free ranges** 可查看每个连续空区的起止地址和容量，点选某段即定位首地址。用 Open 载入 [Split pockets 示例](examples/split-pockets.patch.json)。两块空区为 001–003、005–006。待办 P2 和 P3 分别需两格与三格，按列表先放 P2 会留下两个不够大的空区。

1. 点 **Preview allocation** 查看首适应阻塞。点 **Try other gap assignments**，工作台按足迹降序试放、回退到其他空区，并跳过剩余容量相同的分支。搜索保留固定项与原本可保留的合法位置；只重新安排待分配项。
2. **Recovered allocation** 中 P2 改放 005–006，P3 改放 001–003。确认两个差异后才会写回。Apply → Undo 可完整恢复含待办的工程。桌面与 390 px 模拟触屏均已实测。[桌面预览](evidence/fragment-desktop.png) · [手机预览](evidence/fragment-phone.png)
3. 每宇宙最多探索 20,000 个搜索节点。容量不足或搜索穷尽才会报告无法排入当前保留布局；达到预算会明确报告可行性未知。固定重叠仍需先纠正，某一宇宙失败时不会写入其他宇宙的临时计划。

运行 `node tests/repack.cjs`。400 个小型碎片算例都与独立逐地址穷举一致；空区 [4,5]、需求 [3,2,2,2] 须回退首个降序选择后才恢复成功；上限样本触发未知并验证跨宇宙原子性。原 400 个三宇宙项目按默认首适应仍返回 350 个完整计划、50 个阻塞。默认分配与重开文件格式兼容 V1。
