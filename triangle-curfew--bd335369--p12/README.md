# 六灯熄红前 · Triangle Curfew

两名值班员轮流连接六座灯。朱方拉实线，青方拉虚线。自己的颜色连出三角，当手就输。交叉处可以穿线，三角的顶点只能是六座标记 A–F 的灯。

![隔岸换灯残局中预览 E—F](evidence/desktop.png)

## 上手

在本目录运行 `python3 -m http.server 8012 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:8012/`。游戏不依赖外部资源，无需安装前端包。源码入口为 [index.html](index.html)。

- **接线**　先点两座灯，再点「确认接线」。也可依次按 A–F、Enter，或用 Tab、空格操作。若一条线已被占用，保留首座灯，改选终点即可。
- **换玩法**　在「开局方式」选择同屏双人、挑战电脑或一道残局，再点「开局」。开局会替换当前对局，有需要可先导出棋谱。电脑模式中玩家执朱，残局按已有前史轮到的一方执灯。
- **结算**　第一次闭合时立即封盘。海图着色标出每一个闭合区域，证书列出三个灯位及三条组成边。同一手可触发多组三角。
- **回放**　下方棋谱可拖动、逐手前进后退，或点手号跳转。回看期间棋盘锁定。「回到实况」回到最新局面。「导入 / 导出」提供纯文本代码，载入前会检查每一手。

在「导入 / 导出」粘贴 `TC1/AC-EF-BC-CE-AD-DF-BD-AE-AB`，点「载入回放」。从第八手走到第九手，朱方的 AB 同时闭合 ABC 与 ABD。点海图旁的「回看败着前」可退到第八手。证书里点「AD · 5」，会直接回到朱方当初接通 AD 的位置，海图用金边标出它。海图下能再进一手或返回实况。

## 三场残局

| 局名 | 执方 | 已走 | 任务 |
| --- | --- | ---: | --- |
| 封住最后一班 | 朱 | 10 | 让对手下一手必败 |
| 隔岸换灯 | 青 | 9 | 找到唯一能保胜的第一手 |
| 延长夜航 | 朱 | 10 | 双方最佳应对下尽量延迟败局 |

「查看提示」在剩余八条或更少航线时，给出双方最优的一整条变化。能赢时取最快胜，必输时取最迟败，同分取字母序。开局有更多空边时，电脑与提示只比较安全余量，同分会随机选择；保存的棋谱包含实际应答，回放时不再求解或随机。残局的全部初始落子可在同一棋谱中查阅。

### 比较首手

剩余八条或更少航线时，在「查看提示」中点「比较所有首手」。下拉菜单列出每条线的最佳应对结果及终局手数。试演海图每走一步都会标明下一方还有几条当手安全的线，走到末手可看到全部闭合的三角。关闭试演即可继续原局。

例如「延长夜航」中，AC 和 CD 等候选可以在同一局面反复比较。AC 能把败局延至第 5 手。试一下另一个当手安全的开法，核对它能撑几手。[实操图](evidence/v3/study-390.png)

## 复现

页面源码使用浏览器原生 HTML、CSS、JavaScript 和 SVG。Node.js 仅用于规则测试。运行浏览器测试需 Python、Playwright 和 Chromium。实测 Node.js 24.22.3、Python 3.12.14、Playwright 1.62.0、Chromium 156.0.8078.79，Linux x86_64。

```sh
node tests/rules.cjs
node tests/puzzles.cjs
python3 tests/browser.py /tmp/triangle-curfew-check
python3 tests/review-flow.py . /tmp/triangle-curfew-replay
python3 tests/study.py /tmp/triangle-curfew-strategy
```

浏览器脚本自行启动回环地址服务，默认 `/usr/bin/chromium`，可通过 `CHROMIUM` 设置可执行路径。PNG 写入参数目录，文本观察值写到标准输出。

[规则穷举原始结果](evidence/v0-rules.json) · [三套残局全部首手与变化](evidence/v1-puzzles.json) · [浏览器操作记录](evidence/v1-browser.json) · [手机截图](evidence/mobile.png) · [双三角证书](evidence/certificate.png) · [阶段与设计取舍](STAGES.md) · [资料与来源](REFERENCES.md)

[独立 V1 评审与终验入口](reviews/README.md) · [复盘跳转前后测量](evidence/v2/after.json) · [双视口全部候选走法实测](evidence/v3/branches.json)
