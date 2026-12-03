# 倒读字铺 · Turntype

用同一组 7 × 9 墨格制作两种读法的旋转名签。默认原创样版正看是 MOM，转半圈是 WOW；第二枚 NO / ON 可以观察字序交换。手工绘制的字版、纸签边框和角点共享旋转中心。

## 打开与使用

运行下列命令，访问输出的本机地址。运行时只用 Python 标准库和现代浏览器，可断开互联网使用。允许本地文件脚本的浏览器也可以直接打开 index.html。

```sh
python run.py
```

1. 点击「新建词对」，输入两组等长的 A–Z 字母，支持 1–12 格；也可直接使用默认 MOM / WOW 或第二组原创样版。新词从正向字模出发，右侧提供两个独立原模。
2. 点选字格，加墨或擦除后在格内点按或拖动。「叠看字模」叠加当前方向的原模；对向模板以其正常读法展示。
3. 点击「旋转 180°」，继续从对向编辑同一字格。整词反序和格内横纵翻转同时生效。撤销与重做以一次落笔或连续拖动为单位，最多保留 100 次撤销。
4. 「导出 SVG 名签」下载当前大预演中的读向。默认物理尺寸 111 × 57 mm，长词加宽纸张。可用矢量软件打开，以 100% 比例打印。墨迹是独立矩形，不依赖字库。
5. 「保存工程」下载 JSON；「打开工程」可在另一台设备恢复两词与全部墨格。本地草稿记住角度及选中格；下载工程从正向打开。无效工程保留原字版，并在页底说明错误。新建或打开后可在同一会话撤销。跨浏览器、跨地址或清理存储前可下载保存。

键盘可用 Tab 进入画格，方向键移位，空格或回车落笔，B 加墨，E 擦除。Ctrl/Cmd+Z 撤销，Ctrl/Cmd+Shift+Z 重做。

## 样版与边界

[MOM / WOW 工程](examples/mom-wow.turntype.json) 和 [NO / ON 工程](examples/no-on.turntype.json) 可通过「打开工程」载入。同目录有对应的 [MOM / WOW 名签](examples/mom-wow.svg) 和 [NO / ON 名签](examples/no-on.svg)。自建字对提供起始笔画，部分组合受单格宽度及字序限制，能否一眼读出两词需由创作者和读者判断。每格对应一个字母，未实现多字合字或自由曲线。

与字形文法生成工具的区别在于作者直接编辑一块实体字版。每个像素在存档中只出现一次；旋转、预演和 SVG 共享该墨迹，原模独立于作者改动。[设计选择](DESIGN.md) · [参照与许可](REFERENCES.md) · [阶段实测](STAGES.md)

## 复验

```sh
node checks/probe.cjs
node checks/model.cjs
python checks/browser.py
```

第三项需要 Python Playwright 和 Chromium，可用环境变量 CHROMIUM 指定可执行文件。脚本在随机回环端口启动本项目，重新生成桌面与手机截图及实际导出物。前两项只需 Node.js。

[桌面操作截图](evidence/desktop.png) · [手机操作截图](evidence/mobile.png) · [浏览器实测](evidence/v1-browser.json) · [改刻后的工程](evidence/edited.turntype.json) · [改刻后正向名签](evidence/edited-front.svg) · [改刻后倒向名签](evidence/edited-reverse.svg)
