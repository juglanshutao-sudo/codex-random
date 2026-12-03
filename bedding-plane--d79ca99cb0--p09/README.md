# 化石层面 · Bedding Plane

一局约两分钟的离线推理游戏。一块 6 × 6 的页岩包含三枚化石，三处线刻图案是它们露出地面的位置。每枚化石实际占据三个正交连通格。你有七个工时，要在标本断裂前把它们分开取出。

## 开始游戏

在项目目录运行以下命令，再用浏览器打开 [本地工作台](http://localhost:8080)。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

游戏运行只需要现代浏览器。本地静态文件不请求外部资源。首次打开是手工盘 `MARL-01`。在 **Change slab** 中可输入如 `TIDELINE-8` 的编号，也可随机抽取。相同编号对应相同标本、岩纹和开局。

## 怎样玩

1. 在工作台点击一格定位。选择 **Probe** 后，虚线框显示 3 × 3 的取样窗。确认消耗 1 工时。T、A、F 分别表示三叶虫、菊石和蕨叶；圆点代表已查明的空岩。
2. 选择 **Vertical** 或 **Horizontal**，选择目标岩块中的一格。切线位于该格的右侧或下侧，贯穿当前整块岩片。预览中的断裂提示来自已探明格子，未知区间仍需自行判断。确认消耗 2 工时。
3. 切割前可展开 **Study possible outcomes**。它把现场证据允许的所有三格形状拼进岩块，列出最好与最坏结果。小图实心字母是已观察的格子，虚线字母是用于说明结果的假设位置。查看免费。
4. 切过同一化石的两格会将它永久折断。只剩一枚完整化石的独立岩块自动入藏。三枚全收即胜。剩余工时低于 2 或所有岩块都已处理时结算。可以同盘重试。

按 Tab 聚焦岩板，再用方向键移动。数字 1 / 2 / 3 切换探查、竖切和横切，Enter 执行。触屏操作是轻点岩格、再点动作按钮。每次付费行动后写入浏览器本地存储，刷新会重演经过验证的动作。保存限于当前浏览器和来源，换盘会替换本局。

<details><summary>首盘实例（含解法）</summary>

探查 D3，花费 1 工时，显出八个新格，包括五处化石迹。在第 2、3 行之间预览，已知会同时截断三叶虫和菊石。改为在第 3、4 行之间横切，先入藏完整蕨叶，再在上块的 C、D 列之间竖切，全收且剩 2 工时。若第一刀直接从第二行下沿横切，只能留下一枚完整标本。
</details>

## 规则实现与验证

`engine.js` 用整数格和半开矩形记录足迹、切线、工时与收获。生成器选择互不重叠的连通三格形态，再递归寻找能完整分隔三组标本的两刀方案。最多 2000 次尝试后回退到手工盘。这个检验利用完整布局，保证存在解，不给玩家显示答案。只有露头和玩家取样结果参与前台风险提示。岩层和标本由 `art.js` 原创程序绘制，未使用第三方图像、字体文件或网络服务。

```sh
node tests/spike.cjs
node tests/rules.cjs
node tests/deduction.cjs
python tests/browser.py
```

前三项只需 Node。浏览器测试需要 Python Playwright 和 Chromium，默认使用 `/usr/bin/chromium`，可用 `CHROMIUM` 指定位置。脚本自建临时本地 HTTP 服务。默认截图写入 `evidence/`，可用 `BEDDING_EVIDENCE` 指定新目录。使用本环境 Chromium 156，1024 个测试编号全部可用两刀收全，桌面键盘通关，390 × 844 的 Chromium 触摸模拟覆盖断裂、用尽工时与重开。尚未在实体手机或 Safari 上测试。

[设计及参照](docs/design.md) · [迭代记录](docs/rounds.md) · [桌面](evidence/v1-desktop.png) · [探查后的风险](evidence/v1-risk.png) · [入藏结果](evidence/v1-complete.png) · [手机](evidence/v1-mobile.png) · [断裂结果](evidence/v1-fracture-mobile.png)

V3 的切线研究可比较[初始推演](evidence/v3-open-cut.png)、[探查后证据](evidence/v3-proven-safe.png)和[手机触摸实例](evidence/v3-touch-study.png)。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
