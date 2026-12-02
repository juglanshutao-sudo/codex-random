# Palace of Sums · 数字宫殿

穿过七座宫门，将字母刻成数字，让每座宫门的加法成立。进制从四升到十，七道关卡均有唯一解。页面使用英文。

![首次进入四进制宫门，0 个字母已赋值](evidence/fresh-final.png)

## 试玩

在本目录运行 `python -m http.server 8000`，打开 [Palace of Sums](http://localhost:8000/index.html)。页面仅加载此目录下的静态资源，可离线运行。

1. 点算式内或 **The cipher key** 中的字母，再点一个数码。键盘也可依次按字母和数字。相同字母共享数码，不同字母使用不同数码，多位数的首位不能为零。
2. 从右往左计算。例如四进制中，3 加 2 后本位写 1，向左进 1。算式上方显示每列的入位进数，问号表示前面的数码还未赋值。**Carries on/off** 可隐藏或显示进位。
3. 点 **Study a column**，选择从右数第几列。把这列的两个加数、入位进数与结果对齐；**Explore possibilities** 可枚举在该列成立、且与已有字母不冲突的组合。**Try these digits** 将该组合中的新字母一起填入，一次 **Undo** 即可收回。
4. **Clear** 或退格键清除当前字母；**Undo** 回退一步。**Check inscription** 指出已知冲突的列，或在完整正确后打开通关结算。
5. **Request a hint** 给出推理起点，**Next clue** 继续提示。随后可以明确请求 **Reveal** 指定字母，提示不会替玩家填写数码。
6. 顺序通过所有宫门后出现总通关结算。**Chambers** 可以跳选或返回。每关分别保存字母、撤销历史、线索和进位开关。**Replay chamber** 清空当关操作，保留已通关记录。重玩同一题的算式固定。

## 机制和验证

逐列搜索从个位开始，枚举尚未赋值的加数字母，由余数约束答案字母，并将商带入高一位。遇到重复字母立即复用已绑定的数码。末列后进位必须为零。界面显示的进位由玩家当前填写的值计算。

另一套程序使用整词位权和全排列独立穷举。两个程序比较了 480 个微型局，并逐个穷举全部七关。二者对每一关均得到一个解。[验证结果](evidence/v0-proof.json)

```sh
node tests/proof.cjs
node tests/rules.cjs
node tests/study.cjs
python tests/browser.py
python tests/review.py
```

运行游戏无需安装依赖。规则验证使用 Node.js，浏览器测试使用 Python、Playwright 及系统 Chromium。若 Chromium 不在默认路径，设置环境变量 `CHROMIUM`。设置 `CAPTURE=1` 可重录截图。测试通过临时本地端口启动项目，并以真实键鼠、触屏事件试玩七关和复验读档。

## 图像、范围和资料

宫殿图由固定种子、有限色像素绘制程序生成。可用 Pillow 运行 `python tools/illustrate.py` 重绘。其余美术与代码在项目中创作。字体来自系统；游戏不请求在线图片或字体。七题为人工选取和验证的算式，包括经典的 SEND + MORE = MONEY。本作提供单机固定战役，同一浏览器来源下自动保存。移动端证据来自 Chromium 触摸模拟。

[设计比较与参考资料](docs/design.md) · [验收记录](docs/verification.md) · [手机试玩画面](evidence/mobile-final.png) · [逐列演算](evidence/column-study.png) · [通关画面](evidence/campaign-end-final.png)

## 独立终验与交付

本批验收所用代码为 `8f6e009fb`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
