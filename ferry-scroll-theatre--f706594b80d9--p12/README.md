# 河岸最后一盏灯 · The Ferry Scroll

家家都已收灯，只有芦花湾还亮着。小禾和父亲撑船去见守灯人。观众掌管一幅连续的画带，能决定船何时进桥洞、在雨里待多久、什么时候将灯接到手里。

## 上台

在本目录运行下面的命令，浏览器打开 <http://127.0.0.1:8012/>。只用 Python 的静态文件服务。日常演出无需安装第三方库，也可用普通浏览器直接打开 `index.html`。

```sh
python3 -m http.server 8012 --bind 127.0.0.1
```

- **转柄**　围绕圆心顺时针画圈正摇，逆时针回摇。转一圈恰好从一个停点到下一个停点。
- **拖画带**　把画向左推就向前走，向右拉就回头。按住正摇或回摇可以匀速移动，松手即停。
- **停下念白**　点「过桥」对准桥墩，向后稍摇，看顶石与石身错开。再到「避雨」，同一块影子扣住两根船篷柱。到了「取灯」，影子成为守灯人递来的一盏灯的罩沿。
- **用键盘**　Tab 进入景窗或摇柄。← → 细摇，Shift 加方向键走大步，Home / End 到达首尾。五个幕名也可用 Tab 和 Enter 直接选择。
- **纸上演出**　[下载六页 A4 横向套件](kit/ferry-scroll.pdf)。按实际大小打印，量好第 1 页的 50 mm 校准线。第 1 页做固定窗和影片，第 2–5 页拼画带，第 6 页是五幕表演谱。纸箱、两根铅笔和透明胶带需自备。

## 把一次演出留成手摇谱

在台本下方的「我的手摇谱」点「开始记录」，景窗会回到眼前。按自己的节奏摇卷，念白时松手。点景窗右上角的「结束」后，时间图上的水平段对应停顿，下降段对应倒摇。点「回放」即可重演，也可暂停后拖时间轴，从指定时刻继续。回放中手动摇卷即可接手。

「导出谱」保存一个 `.ferry.json` 文件；换一台设备后，用「打开谱」读取。浏览器也会在同一网站保存最近完成的谱。打开[这份演出示例](examples/crossing.ferry.json)可以试演五幕之间的两次短暂倒摇。文件内存放毫秒时间、卷位和总时长，念白由表演者现场完成。

[录制中的舞台](evidence/recording.png) · [回放与时间图](evidence/replay.png) · [手机上的手摇谱](evidence/score-narrow.png)

## 作品与证据

[浏览原幅长卷](assets/river.svg) · [观看浏览器实录](evidence/performance.webp) · [看数字与纸样对照](evidence/print-match.jpg)

画卷宽 3840 单位，高 300 单位。固定景窗每次露出 800 × 300 单位。景深、松树、舟、人、屋、桥、灯、纸纹和水纹均由本作的向量绘图源码生成，五幕共十句对白。印刷比例每单位 0.24 mm，四条画带含三处 9.6 mm 的重叠边，成卷约一米。网页与 PDF 共用画带和固定影片。

[桌面](evidence/desktop.png) · [窄屏](evidence/narrow.png) · [第四幕取灯](evidence/lampshade.png) · [打印六页缩览](evidence/kit-pages.jpg) · [验证原始结果](evidence/results.json)

## 重建与复核

下列命令从项目根目录执行。重建和自动化复核环境为 Python 3.12、Chromium、系统中可用的 Noto Serif/Sans CJK SC 中文字体。所用 Python 依赖版本见 [requirements-dev.txt](requirements-dev.txt)。普通交付物已生成。

```sh
python3 -m pip install -r requirements-dev.txt
python3 tests/v0.py
python3 src/art.py
python3 src/kit.py
python3 tests/performance.py --output /tmp/ferry-scroll-check
python3 tests/score.py --output /tmp/ferry-scroll-score
```

表演与乐谱测试均临时启动回环文件服务，真实拖动、转柄、长按、下载 PDF，并在 320 px 宽的触控环境派发触摸事件。纸样测试用 MuPDF 读取成品中的黑色箭尖及读数口墨线，由实测中心裁出五幕，再与浏览器画面对照。乐谱测试实录一场演出，在新的浏览器会话打开下载文件，拿实际画带位移和五张停点截图核验节奏与落点。运行时间与点击时序会让长按的具体位移略有变动。

[参照与设计](evidence/research.md) · [V0](evidence/v0.md) · [V1](evidence/v1.md) · [V2 纸样修正](evidence/v2.md) · [V3 排练与回放](evidence/v3.md) · [独立评审](reviews/product.md)。当前验证覆盖数字表演与 PDF 重拼，尚无纸箱装配、真实人群辨识或印刷色样的实测。

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
