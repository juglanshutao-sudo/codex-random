# Counterseal · 轮印作坊

在一台四模轮印机上，替夜间花园、装订坊和巡回印坊印八份订单。每张订单给出数对相邻图案。转动机架、交换上方两枚印模，再挑选要盖的那一行。末关若照单从上往下盖，最少需要 16 步；改变压印顺序可以在 10 步内交单。

![轮印作坊，第一份订单](evidence/v3-desktop.png)

## 开始游戏

下载并解压 [Counterseal 体验包](counterseal.zip)，或使用项目源码。在解压目录或源码目录运行以下命令。游戏直接加载 HTML、CSS 与原生 JavaScript，运行时不联网取图或取字体。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

访问 `http://127.0.0.1:8000/`。首关先按 **Ink row** 盖「橡实 → 飞蛾」，按 **Turn left** 把「飞蛾 → 眼睛」转到读头，再盖第二行。三步即可取得首份完美印单。用上下文中的红色括号辨认读头，图案旁的文字给出相同的信息。

| 操作 | 用途 |
| --- | --- |
| Turn left / right，或 ← / → | 整个机架逆时针或顺时针转四分之一圈。 |
| Swap top，或 S | 仅交换读头下的两枚印模。 |
| Ink row | 给该行盖当前的一对印。后半战役的 Any 可替代一种图案。 |
| Hint / Undo（Z） / Restart | 查看下一步、撤回上一步或重置当前关。若剩余步数已经不足，提示会算出至少要撤回几步。 |
| Plate ledger | 重玩已开关卡；每关的草稿与本人最佳路线保存在当前浏览器和站点内。 |
| Optimal replay / Best replay | 一步步看最短路线或本人最佳路线，每帧标明已压印的订单行。 |
| Pull proof | 查看刚完成的印单，按真实压印顺序打印实际图案、订单行号与步数，可下载 PNG。 |

## 战役、印单与复核

八关逐步引入相邻转动、局部换位、通配印模、两行同时可压印和零余量终局。每一步固定消耗一工步。每关的「Perfect run」是广度优先搜索计算的最短步数。完成第八关可领取证书，并从账本回到任意一关改进最佳成绩。

- [八关的机架、订单、最短路线和步数预算](examples/optimal-routes.json)
- [末关的一份实际印单，包含两次通配替代](examples/masters-proof.png)
- [小屏实拍](evidence/v3-small.png) · [盖下首印并刷新](evidence/after-inking.png) · [战役结局](evidence/edition-complete.png)
- [立项、参照与设计取舍](docs/design.md) · [迭代与独立评审](docs/review.md)

在同一项目目录复验。算法核对使用 Python 标准库与 Node；浏览器验收使用 Python Playwright 和系统 Chromium。实测环境是 Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，测试的浏览器路径为 `/usr/bin/chromium`。

```sh
python3 tests/verify.py
python3 tests/play.py
sha256sum -c evidence/v3.sha256
```

独立动态规划对八关算得最少 3、5、8、8、9、9、11、10 步。浏览器测试通过界面完成所有关卡，覆盖超步、撤销、破损存储、关闭后恢复、两种回放、320 像素宽度及下载印单。完整运行记录在 [算法输出](evidence/solver-verification.txt) 和 [浏览器输出](evidence/browser-verification.txt)。

界面文字为英语。游戏无账号，进度只保存在浏览器当前站点；清除站点数据或更换端口会使用不同的账本。图案、机架、关卡、文本及印单渲染全部由本项目制作。浏览器以系统字体排字，未随项目分发第三方字体和图片。
