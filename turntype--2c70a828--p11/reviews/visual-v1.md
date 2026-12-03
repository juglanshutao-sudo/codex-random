# 倒读字铺 · V1 独立图像与实玩审查

批次 20261202-2c70a828，评审 visual，报 /root，Dot 未参与。冻结版本 ffc1742576606642c50dc140889284ba7b6d2789。按各 blob 重建受审副本。

## 看图先于说明和实现

先仅用 view_image 打开 evidence/desktop.png、mobile.png 和 mobile-editor.png，并先报送观察。左边纸签 MOM 和下方对向 WOW 能读出旋转关系。酒红像素字、纸签注册线和网格有一致的制版风格。手机 180° 仍能读出 WOW。两个相同的 M 字格靠次序和当前格序号区分。手机操作字格时要滚动才能看到完整纸签。初次旧图的十字与「WOW / 3 GLYPHS」越过粉框下边线。

**冻结版本已修正该越框。** 再次实看冻结后的两张手机图，注册线和规格文字已置于粉框内。自编程序量得框底距下栏底部 9 px。旧图的越框观察已关闭。

## 已复现的输入反馈缺口

选择 NO / ON 样版，点击旋转，选左端 O。在「叠看字模」后按 Tab 进入网格。此刻键盘焦点已进入，蓝色选格数是 0；立即按 Enter 会修改正向最右格的中心墨点，之后才出现蓝色选格。对依赖键盘的使用者，第一次落笔前看不到目标。app.js 的 drawBoard 受 keyboard 变量控制，只有进入箭头、Enter 或 Space 的处理之后才画框。建议通过键盘进入时立即显示目标格。验收时先 Tab 再 Enter，核对可见格、所改像素、以及反转后对应位置。

## 文件与流程的实际复验

Chromium 156.0.8078.79，桌面 1366 × 900，手机 390 × 844，Python Playwright 1.62、Node 24。临时目录 /tmp/umber-visual-turntype--2c70a828--p11 保存独立脚本 own.py、own.log、下载的 own-on.svg，以及复验日志 probe.log、model.log、browser.log。命令为 `node checks/probe.cjs`、`node checks/model.cjs`、`python checks/browser.py`、`python own.py`。

```text
initial keyboard cell outline 0
after first Enter, cursor outlines 1
reverse slot, front changed 0 1101011
SVG 84mm ON / NO ink count 90
mobile frame bottom clearance 9.0
```

独立实验确认翻转侧第一个 O 的实际笔画改在正向末字，下载 SVG 标题为 ON / NO，纸宽 84 mm，90 枚墨格。刷新仍在 180°。主流程实际生成前后两份 SVG，逐个墨格比较半周旋转，差异为零。也通过工程下载重开、非法字词及损坏工程保留原图、手机触摸与叠模。坐标穷举 4914 项和模型检查 69 项均通过。对 MOM/WOW 的首看读感来自单次盲审，未据此推断任意自建字对的辨识率。此为 V1 返工评审。
