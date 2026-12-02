# 复写纸回声 · Carbon Echo

用笔压决定一条线穿过几张纸。在示例《潮褶》里选择“第三联”，再打开“原稿对照”，左右拖动对照线，可以看到哪些笔迹抵达最深的一联。[运行实拍](evidence/desktop.png) · [手机实拍](evidence/mobile.png)

## 画一组自己的印版

在本目录执行下列命令，浏览器打开 `http://127.0.0.1:8210/`。应用随源码提供，无需登录。运行环境需支持 JavaScript 模块、Canvas 和文件下载。

```sh
python3 -m http.server 8210 --bind 127.0.0.1
```

1. 保存当前画稿或选择“新纸组”，选落笔纸层、颜料和笔尖。用普通鼠标时，先调手动笔压。支持压感的设备可随笔势改变压力。
2. 在同一位置附近各画一条轻线和重线。依次查看四张缩略印版。调整套准横移，深层的偏移会逐层累积。键盘用户可聚焦纸面，用方向键移动、空格落笔和收笔，Esc 取消当前笔画。
3. 用“重放”检查落笔顺序。在深层印版开启原稿对照并移动对照线，判断断线来自笔压还是套准。
4. “保存画稿”写出可再次编辑的 JSON。“导出此层 PNG”写出 960 × 560 的透明颜料层。当前纸组有笔迹时，打开已有画稿会先询问是否替换。关闭页面前先保存需要保留的笔迹。

[四级试压画稿](evidence/pressure-ladder.carbon.json) 可以直接用“打开画稿”载入。[最深一联 PNG](evidence/pressure-layer-4.png) 与该画稿对应。纸面颗粒来自笔画种子；同一浏览器版本可复现相同印迹，真实纸张的纤维、湿度和染料没有物理标定。

## 实现和实测

`engine.mjs` 处理压力、分层沉积、颗粒种子和文档格式，`studio.mjs` 负责编辑、回放、对照和导出。桌面与窄屏使用同一个渲染器。参照作品、来源和视觉选择记录在[设计笔记](design.md)。示范图形由程序生成。

```sh
node tests/engine.mjs
python tests/browser.py --out /tmp/carbon-echo-browser
python tests/reprint.py
```

浏览器检查使用 Python Playwright、Pillow 和 Chromium。后两项会启动本机环回服务。测试实际画出四档压力，测得逐层位移 0、6、12、18 像素，导出四张 PNG，再载入 JSON 逐层比对。复印的字节校验以记录的 Chromium 版本为准。[实测数据](evidence/browser-results.json) · [对照操作图](evidence/compare.png)

[独立评审、问题处理与复验](reviews/README.md)
