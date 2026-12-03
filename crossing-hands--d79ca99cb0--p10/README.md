# 交错时针 · Crossing Hands

在十二站的邮政转盘上，蓝色长针顺时针，红色短针逆时针。每张指令卡同时给两位邮差一段行程。只要指针在同一时刻扫过同一角度，邮差就把手里的物件交换，包括空手。把信件和包裹依次带到派送单上的站点。

![试排一条邮路](evidence/v3-desktop-branch.png)

## 启动

在本目录运行以下命令，然后打开 <http://localhost:8010>。浏览器端无需安装依赖，所有脚本、图标、关卡均随项目提供。

```sh
python3 -m http.server 8010 --bind 127.0.0.1
```

## 玩一局

1. 看派送单上的目标站号。转盘外圈的信封、纸箱图案表示两件物品各自的下一站。派送单有多个数字时按从左到右的顺序盖戳。
2. 点指令卡排入队列。蓝色 ↻ 数字是蓝针经过的站数，红色 ↺ 是红针经过的站数。每张牌只能用一次。Undo 撤回队尾。
3. 点 **Run dispatch**。交会时立即交换物品，不过站点只在一张牌结束时办理投递。若刚好在终点交会，先交换，再盖戳或投递。到站的空手邮差仍会继续转动。
4. 完成后可进入下一关、编辑或完整回放。展开 Dispatch record 的卡名，可读每次交会的卡内时分、位置与交换前后货主。终点交会和同一时刻的盖戳分列两行。点 **Routes** 切换关卡或重放当前关的个人最佳；最短卡数决定记录。系统减少动态效果开启时逐张切换。
5. 每关草稿与最短成功方案存储在本地浏览器。重载后回到计划阶段。禁用存储时可玩当次游戏。换浏览器、清理站点数据或换服务端口都会影响找回进度。

### 检查或改试一段路线

点队列旁的 **Trace & branch** 打开试排桌。用 **Previous / Next** 或键盘左右键在出发、每次交会和每次到站之间移动。指针、当前货主和下一目标同时复原到选中事件。以第四关 B → E 为例，E 卡内的 3/16 和 15/16 可来回比较，其中第二次交会落在 11 到 00 的半途。

在出发或一张卡的到站处点击备选卡，会保留此前已走的卡并重写后段。在首关试排 B，于到站后再追加 A，可在试排桌查看两件投递。**Restore opening queue** 恢复打开时的路线，关闭窗口丢弃试排。点 **Use this queue** 才把试排写回草稿，回到主界面实际运行后计入成绩。

首关示例可在卡住后查看。

<details><summary>首班邮路怎么走？</summary>

选 B 再选 A。B 让两针各走三站，在 02 和 03 之间相遇。红针带信停在 02，信投递成功。蓝针带包裹停在 03。接着 A 让蓝针走一站到 04，完成投递。倒序会错过信件的投递时机。

</details>

## 验证和边界

```sh
node tests/oracle.js
node tests/routes.js
node tests/score.js
node tests/workbench.js
python tests/browser.py
PYTHONDONTWRITEBYTECODE=1 python tests/event_browser.py
PYTHONDONTWRITEBYTECODE=1 python tests/workbench_browser.py
```

三项浏览器测试需要 Python Playwright 和 Chromium，默认使用 `/usr/bin/chromium`，可设置 `CHROMIUM`。传入一个目录参数即可生成浏览器截图。实测环境使用 Playwright 1.62.0、Chromium 156。浏览器测试自行建立临时本地 HTTP 服务。

* [设计、范围与参照](DESIGN.md)
* [各轮记录与实际产物](ROUNDS.md)
* [核心运算](engine.js) · [关卡](levels.js) · [独立数值对照](tests/oracle.js) · [全路线穷举](tests/routes.js)
* 五关全部开放，最短解长分别为 2、3、4、5、6。暂限单人本地与内置关卡。代码、绘图、图标、题面和关卡为本项目原创，无外链素材或在线字体。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
