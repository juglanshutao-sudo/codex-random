# 池边换棒单

为一支四人混合泳接力准备首发与四张具名缺席卡。教练先确认最快首发，再选本场允许的候补名额。四张卡共用同一份登记名单，可在池边按姓名查卡或打印随身携带。

## 打开与演练

将本目录原样保存，在普通浏览器打开 `index.html`。也可在目录运行 `python3 -m http.server 8077 --bind 127.0.0.1`，浏览器访问 `http://127.0.0.1:8077/`。界面使用本地 HTML、CSS、JavaScript，运行时没有包安装、网络请求或服务账号。浏览器对本机文件存储的策略各异，可用本地服务保留已提交的设置。

1. 打开后是原创匿名演练场次“冬训组内接力”。同距同池制有六名队员，另有一行长池成绩会被排除。首发沈舟、程澈、叶青、许岸分游仰、蛙、蝶、自，参考合计 1:49.00。
2. 选择“确认首发”。同总成绩有多套时可选择其中任一套。候补上限为一人时，系统建议登记林溪 E05。点击沈舟 B02，可见程澈从蛙泳换到仰泳、林溪接蛙泳，参考合计增加 1.00 秒。
3. 在“报名设置”中变更候补上限、池制、棒长或参赛资格；点击“生成换棒单”才会保存。设零名候补时四种缺席均无法完赛。导入新文件后需重新勾选已核实资格的队员。可从 [样例 CSV](examples/winter-meet.csv) 开始。
4. “打印整套卡”一次打印首发与四种具名缺席。CSV 按一棒一行带出编号、来源、百分秒和调动。已生成的[演练纸卡](evidence/sample-cards.pdf)与[演练数据](evidence/sample-cards.csv)可直接查看。

## 输入与决策口径

每行填写 `id,name,course,length,back_cs,breast_cs,fly_cs,free_cs,source`。时间为正整数百分秒，2705 表示 27.05 秒。缺测留空。支持 CSV 引号、逗号与 UTF-8 BOM。多种泳姿可以共用行末的单项计时来源。各泳姿来源不同时可为同一编号分行录入。有冲突的同项重复成绩需要先取舍。

- 场制支持 SCM（25 米）、LCM（50 米）、SCY（25 码）。棒长可选 50 或 100，对应池制的米或码。异场制或异距离行单独计数，不做换算。同场一组最多 40 人，单人只游一棒。
- 首发最小化四棒参考成绩之和。四棒共 16 个状态，逐人更新最快和、并列数与字典序最小的编号序列。默认采用该序列。教练可另行确认同总成绩首发。
- 从其余已勾选者枚举零、一、两名候补集合。每组分别移除四名首发之一，在剩余三人及本组候补中重新排全部四棒。候补可以促使多名原队员改泳姿。比较顺序为覆盖情形数最多、已覆盖的最大增时最小、合计增时最小。零覆盖以“—”显示最大和合计增时。
- 在指定上限内按上述三项择优。分数相同优先取更少登记人数，再取编号字典序第一组，同时保留所有等分组数。比较表另列每个确切人数的结果。每个可行缺席卡显示该卡的最快同分排法数。
- 无法完赛时列出一种可排最多棒次的配置和空缺泳姿。多种部分配置可能有不同缺棒；此处再按部分成绩之和和编号稳定展示一例。部分时间不计入覆盖评分。

工具仅处理一支队、一名首发缺席、已确认资格人员的同口径单项成绩。成绩和只供参考。报名人数与临场换人的许可和时限请依本场规程。输入来自单项计时，不能混入有接棒优势的接力分段。示例数据和画面均为本项目原创。

## 为什么要提前出四张卡

Woodson Y Northern Swimmers 在给队员的说明中提到，最快单项选手可能承担另一个泳姿，临时离场或生病时教练还可能无法立即查软件和成绩。这个场景决定了纸卡要同时写出缺席者、谁来接棒、原队员是否改游。当前验证为桌面演练，尚未进行真实泳队现场试用。[泳队说明](https://www.gomotionapp.com/team/wswaygd/page/team/who-is-in-the-relay)

|参照|对应能力|适用差距|
|---|---|---|
|[SwimTopia 的 Relay Generation](https://help.swimtopia.com/hc/en-us/articles/201748126-Relay-Generation-and-Settings)|可用选手分 A、B 队，生成后可手工登记候补；本工具保留一支首发和预先共选的候补|未接入赛事平台，不处理多支同时上场的队|
|[HY-TEK Team Manager 8](https://hytek.active.com/user_guides_html/swtm8/html/declareentriesbyevent.htm)|手册可登记正选和候补、加总参考成绩及区分接力分段；本工具逐棒保留来源和单项计时|上限两名候补，无 HY-TEK 原生交换格式|
|[U.S. Masters Swimming 2025 规则 101.7](https://www.usms.org/-/media/usms/pdfs/volunteer%20central/rule%20book/compiledrulebook.pdf#page=23)|四棒顺序和人选唯一性直接进入模型与输出|引用该版条款的棒序与每人一棒；资格、时限、当地变更细则由教练判断|

参照与需求依据沿用本批立项阶段阅读的公开文档。未对商业软件做实机对比。结构方向见 [DESIGN.md](DESIGN.md)。

## 复验与证据

在本目录运行：

```sh
node tests/core.test.js
node tests/data.test.js
python tests/browser.py
sha256sum -c evidence/v1.sha256
```

算法与数据测试仅依赖 Node。浏览器测试使用 Python Playwright、系统 Chromium，默认选择 `/usr/bin/chromium`，可用 `CHROMIUM` 指向另一路径；测试在随机回环端口运行。可用 `python tests/browser.py /tmp/p07-recheck` 将新证据写到别处。原始[核心测试](evidence/v0-core.txt)、[数据测试](evidence/v1-data.txt)、[浏览器记录](evidence/v1-browser.json)、[桌面](evidence/desktop.png)、[手机](evidence/mobile.png)与[手机编辑](evidence/mobile-settings.png)均可核对。阶段状态见 [STAGES.md](STAGES.md) 与 [project.json](project.json)。
