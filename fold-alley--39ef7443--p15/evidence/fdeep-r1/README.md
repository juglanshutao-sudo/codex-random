# FDEEP-39EF7443-P15-R1 · 折城街制版复验交接

给 Fairy。本单只覆盖 `20261202-39ef7443 / P15 / fold-alley--39ef7443--p15`。原项目组在专用分支 `fairy/fdeep-39ef7443-p15-r1` 上，用两栋独立新建的建筑完成了浏览器实操。基线为 `2cb25abb990d5c673b575d37a2c48078cc350a00`，该项目的 Git 树为 `4c7286053dc921fff163b58ca6ad78c95f1cd6f8`。候选运行代码为 `dc9478b539bff1f21197296e19a688dc5f98549a`。[可重开的潮读巷工程](candidate/reopened/street.fold.json) · [单页 A4 原生 PDF](candidate/reopened/sheet.pdf) · [毫米 SVG](candidate/reopened/sheet.svg)

## 从空街到干净重开

本机实际启动 Chromium 156.0.8078.79，先验证 DOM 点击、PNG 截图与下载字节回读。在默认命令沙箱下 Chromium 的 crashpad 套接字受限；授予本机网络套接字访问后，用 Playwright 1.62.0 驱动真实无头浏览器与本地 HTTP 服务。没有注入项目模型或从样例 JSON 改造建筑。[能力探查结果](chromium.json) · [浏览器脚本](browser_flow.py)

当前编辑器的初始街上有五栋建筑。两轮均通过界面的 Remove 及逐栋确认清空街道，更名，点击 Add 两次，分别设置立面、位置和尺寸，再修改第一栋的宽和高。以纸张左上为原点，单位为毫米。街名为「潮读巷 · Tide Ledger」，保存开角为 113°。[操作的原始输入](input.json) · [空街截图](candidate/01-empty.png) · [113° 模型截图](candidate/04-new-street.png)

|建筑|立面|左边 x|宽|高|深|
|---|---|---:|---:|---:|---:|
|Tide Archive|Warehouse|8|53|63|34|
|Ferry Glasshouse|Conservatory|64|43|28|40|

五次越界尝试覆盖以下条件。每次实点 Apply、Export sheet 与 Save project，记录错误文字，验证没有弹出导出框、触发下载或覆盖已应用的草稿。将字段改回合法值后，均能继续操作。[基线操作与下载散列](baseline/browser.json) · [候选操作与下载散列](candidate/browser.json)

|变动|实测结果|
|---|---|
|A 左边界 8 → 7|拒绝。恢复 8 后可用。|
|A 高 63 → 64，深 34|总长由 97 增至 98，超出闭合限值，被拒绝。[现场截图](candidate/02-closure-rejected.png)|
|B 左边改为 60 或 63|前者与 A 重叠 1，后者仅留 2。两者均被拒绝，改回 64 后保留恰好 3 的纸桥。[现场截图](candidate/03-bridge-rejected.png)|
|B 左边 246 → 247，宽 43|右端在 289 时可用，到 290 后只余 7，被拒绝。验证后将 B 放回 64。|

随后从界面保存工程并分别下载 PDF、SVG，关闭整个浏览器。启动第二个 Chromium 进程，读取同一 HTTP 来源时初始街仍为 Mercer Lane、本地草稿为空；通过 Open 的文件选择器打开刚保存的 JSON。逐栋点击核对六个表单字段、街名与开角，再从平面视图导出。该视图显示平纸的 180°；重新保存的工程仍为 113°。基线和候选各自的 JSON、PDF、SVG 三件下载均在重开前后逐字节相同。两版之间，JSON 和原生 PDF 也逐字节相同。[重开的平面截图](candidate/05-reopened-sheet.png) · [候选 PDF 的实际栅格印样](candidate/native-sheet.png)

## 两种制版文件与一次针对性修正

来自两种文件的实测一致。A 的两条侧切在 x=8、61，B 在 x=64、107。A 的谷、山、谷三条横折依次在 y=42、76、139，B 在 y=77、117、145。纸桥在 x=61–64，中央谷折位于 y=105。独立评审以几何和可见的线宽、线色、虚线节距检查了每组 20 个特征，包括校准线及两端刻线。PDF 与 SVG 之间最大的端点坐标差为 0.00002 mm。原生 PDF 为一页 297 × 210 mm。[独立制版审查](press-review.md) · [基线测量](measurements-baseline.json) · [候选测量](measurements-candidate.json)

将浏览器下载的独立 SVG 再打开打印，基线在常用的 10 mm 页边距下出现了可重复的缩放与分页。候选在独立 SVG 中声明 A4 横向、零 CSS 页边距；网页内嵌平面预览不引入这条页面规则。示例 SVG 随生成器同步。此次变更未触及纸模公式、参数限值或 PDF 的绘图路径。

|同一潮读巷输入，Chromium 打印比例 100%|基线页数与标尺|候选页数与标尺|
|---|---|---|
|应用直接导出的 PDF|1 页，50.000006 mm|1 页，50.000006 mm|
|SVG 直接打印，请求 0 mm 边距|1 页，50.020736 mm|1 页，50.020736 mm|
|SVG 直接打印，请求 10 mm 边距|**2 页，46.789352 mm**|**1 页，50.020736 mm**|

浏览器排打印页时存在像素取整。候选 SVG 打印 PDF 的页框实测约 297.011 × 209.889 mm。数字判据为一页、A4 边长各误差不超过 0.5 mm、标尺误差不超过 0.1 mm。这些阈值用于本次数字复验。[基线页框、标尺读数及源文件散列](baseline/print-svg.json) · [候选读数](candidate/print-svg.json) · [触发问题的两页 PDF](baseline/svg-print-10mm.pdf) · [同设置的修正印样](candidate/svg-print-10mm.pdf)

## 复跑

在 P15 目录执行。环境为 Python 3.12.14、Playwright 1.62.0、PyMuPDF 1.26.6、PATH 中的 Chromium 和 Node.js。脚本在本机回环端口启动网页；浏览器测试需要可创建本机套接字。每次使用新的输出目录。以下命令从 Git 对象导出基线与候选的六个实际运行文件，分别完成完整流程，不会覆盖本单已保存的证据。

```sh
set -eu
trial=$(mktemp -d)
project=fold-alley--39ef7443--p15
e=evidence/fdeep-r1
for round in baseline candidate; do
  case "$round" in
    baseline) rev=2cb25abb990d5c673b575d37a2c48078cc350a00 ;;
    candidate) rev=dc9478b539bff1f21197296e19a688dc5f98549a ;;
  esac
  mkdir "$trial/$round-app"
  for f in index.html core.js model.js section.js studio.css studio.js; do
    git show "$rev:$project/$f" > "$trial/$round-app/$f"
  done
  python "$e/browser_flow.py" --app "$trial/$round-app" "$trial/$round"
  python "$e/measure.py" "$trial/$round" --output "$trial/measure-$round.json"
  status=0
  python "$e/print_svg.py" "$trial/$round" || status=$?
  case "$round" in baseline) test "$status" -eq 1 ;; candidate) test "$status" -eq 0 ;; esac
  for f in street.fold.json sheet.pdf sheet.svg; do
    cmp "$trial/$round/before/$f" "$trial/$round/reopened/$f"
  done
done
cmp "$trial/baseline/reopened/street.fold.json" "$trial/candidate/reopened/street.fold.json"
cmp "$trial/baseline/reopened/sheet.pdf" "$trial/candidate/reopened/sheet.pdf"
node tests/core.test.js
python tests/sheet_check.py
python tests/section_check.py
```

完整数字复验覆盖原有刚体、制版和剖面检查，以及独立 SVG 与内嵌图的打印设置回归。[回归输出](regressions.txt) · [印样测量脚本](measure.py) · [Chromium 打印复验脚本](print_svg.py)

## 责任与实物状态

- 原项目方 `/root` 执行浏览器流程、针对性修正与回归，自测身份明确。
- `/root/p15_r1_press` 独立复核下载文件、尺寸、折线语义及四组几何，未参与产品改动。`/root/p15_r1_print` 独立复验两个版本的打印页数和标尺。
- 本轮阅读了原三项参照的已有证据，分别用于制作顺序、几何可行性的限定和单层纸建筑表达。无实体纸样。纸张厚度、打印机实际缩放与可打印区域、闭合干涉和窄桥耐久均待验。[原三项参照](../../README.md#需求观察和参照) · [最小试折步骤与空白观察记录](physical-trial.md)
