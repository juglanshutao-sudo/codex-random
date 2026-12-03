# Reel Cuecard · 放映场记卡

放映员拿到 SMPTE CPL 后，输入正片首帧开映时刻，生成逐卷的开灯、片尾和自定义提示。每个提示保留原始卷、标记单位、作用域、画面源位置、全片经过时间及跨日时钟，可打印或导出 JSON。全程读取本地 XML，无需 MXF、KDM 或服务器账户。

## 换版核对 · V3

收到新版 CPL 时，在 **Current composition playlist** 选择新文件，展开 **Compare a previous CPL** 选择旧文件，按 **Compare versions**。两份片单使用相同首帧时刻。对照表列出片中时间、现场时钟、源画面单位与匹配依据，打印和 JSON 也支持对照模式。两边同作用域标签唯一时按标签配对；遇到重复，仅把相同画面 UUID 和精确源时间均唯一的候选自动对应，其余并列给放映员核对。无法在含被排除标记的对侧确认增删时标为 Unverified。

```sh
python3 booth.py
python3 cuecard.py examples/midnight-revised.xml --previous examples/midnight.xml --start 23:59:53
python3 cuecard.py examples/midnight-revised.xml --previous examples/midnight.xml --start 23:59:53 --format json
python3 verify.py
```

改版样例把 FFEC 从次日 00:00:05 移到 00:00:07。两个新版移动字幕候选与旧版单条无法唯一对应。可打开[换版对照演示](examples/comparison.html)、[打印样张](evidence/v3/revision-print.pdf)、[原始结果](evidence/v3/comparison.json)、[桌面](evidence/v3/revision-desktop.png)和[手机](evidence/v3/revision-mobile.png)。

## 单片试用

在本项目目录运行。应用仅用 Python 3.10+ 标准库，网页仅监听本机。

```sh
python3 booth.py
```

打开 <http://127.0.0.1:8765>。先看内置排演场次，也可以选择自己的 CPL。填入首帧时刻（可留空，或使用 2028-02-29T23:59:53），按 **Build cue sheet**。展开 **Inspect** 查看标记坐标，**Reel source and trim** 显示卷和画面 UUID。最后选 **Print** 或 **JSON**。已有输出可直接打开 [样例场记卡](examples/cue-sheet.html)。

```sh
python3 cuecard.py examples/midnight.xml --start 23:59:53
python3 cuecard.py examples/midnight.xml --start 2028-02-29T23:59:53 --format json
python3 cuecard.py examples/midnight.xml --start 23:59:53 --format html > /tmp/reel-cue-sheet.html
python3 verify.py
python3 stages/v0/probe.py
```

两卷原创样例共 20 秒。第一卷画面从源单位 36 起播放 240 单位，第二卷从源单位 120 起播放。后者的 FFEC 标记单位 48 对应卷内 2 秒、全片第 12 秒、源画面单位 168。23:59:53 开映时，片尾在次日 00:00:05。卷 2 的画面 Duration 故意省略，核对区会列出退算依据。[实际 JSON](evidence/v1.json)

## 时间和异常处理

- 全片时间为之前各卷画面有效时长之和，加上标记的卷内时间。采用精确分数；JSON 的秒数、编辑率和源位置字段为整数或分数字符串。可见钟点向下截到毫秒，末帧与影片结束边界分别处理。源位置以 0 起算。
- 标准模式下卷内时间为 Offset / 标记 EditRate。画面源位置为画面 EntryPoint + 卷内秒数 × 画面 EditRate。标记自身的 IntrinsicDuration 可短于画面并可对应最后标记的 Offset。画面可放范围为左闭右开。
- 打开 **Legacy marker trim** 或传入 `--legacy-marker-trim` 时，遇到含 EntryPoint 或 Duration 的非标准标记轨，会在报告中注明并在该轨自己的坐标系裁切。默认隔离该轨。跨率兼容保留分数并提示，处于画面两帧之间的点保持分数。
- 遇到同一作用域和标签的多个标记时全部保留，命名空间不同的同名标记各有独立身份。缺失 FFEC 或 FFMC 的标准 feature 提示人工核验。CPL 标记是制作者提供的元数据；实际画面仍需放映员检查。
- 画面缺失、重复、显式空时长或起点、编辑率无效、裁切超界会停止生成整张卡（CLI 返回 2）。明确不支持的立体画面、Interop 或 IMF 根命名空间会报错。标记轨或单条标记有问题时，在诊断区报告并跳过受影响部分。提示不会改变 CLI 成功退出码。
- 范围为 UTF-8、最多 4 MiB 的 ST 429-7:2006 单 CPL、2D MainPicture、单 MainMarkers、同一场无暂停无插片。时钟是本地固定速率钟，不执行时区或夏令时换算。未做完整 XSD、内容、签名或 DCP 交付合规校验。ST 429-2 的交付要求比基本 CPL 模型更严格，缺失画面 Duration 的样例专为展示解析退算。

## 参照与工作流程证据

以下页面于 2026-12-02 查阅。标准条款用自己的语言归纳。代码、合成 CPL、场记卡、样式与截图均为本项目新作，没有收录片段、标准原文或第三方素材。

- ST 429-7:2006 §8.1.3–6、8.3.1 区分资源编辑率、原生长度、可放区及标记资源自己的零点。§8.3.1.1 规定 scope 缺省值，因此自定义同名标签不能充当标准片尾。核心计算按这两套坐标做相对与绝对转换。[规范](https://pub.smpte.org/latest/st429-7/st0429-7-2006.pdf#page=17)
- ST 429-2:2023 §9.4 指定画面控制卷时长，§9.9 限制标记与卷时长并说明内嵌标记资产不能带 EntryPoint、Duration。兼容模式源于早期作者工具输出，单独 opt-in。完整声音、字幕和封装验证超出场记卡范围。[运行约束](https://doc.smpte-doc.org/st429-2-private/main/)
- DCP-o-matic 的 cover sheet 模板提供 FFEC、FFMC 等时间代码；缺失量可写成 Unknown 或整行省略。本项目面向收到成品 CPL 的放映方，给出整部片每个可放标记的来源、卷内与现场时刻，并定位被跳过的条目。[手册](https://www.dcpomatic.com/manual/html/ch11s17.html)
- 论坛里的放映人员描述编排时逐片寻找字幕起点；同一讨论中有超出实际片长的 marker 实例以及含零 EntryPoint 的历史 XML。本项目据此提供出界诊断和显式兼容选择。这是实际工作描述，未对节约工时作量化声明。[论坛实录](https://dcpomatic.com/forum/viewtopic.php?t=1617)

## 可复验材料

[V0 原型](stages/v0/probe.py) · [阶段记录](stages/PROGRESS.md) · [四种视觉方向](stages/DESIGN.md) · [桌面](evidence/desktop.png) · [窄屏](evidence/mobile.png)

如要重拍截图，另装 Python Playwright 与 Chromium，使 `chromium` 可从 PATH 调用。以下检查会启动独立的本机临时端口、上传样例、核对 JSON、打印模式和错误后的输出，再拍摄可交互页面。实际截图写入指定目录。

```sh
python3 capture.py /tmp/reel-cuecard-capture
```

[独立评审和终验记录](REVIEW.md)
