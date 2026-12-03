# P16 V4 独立终验补记 · 改口的渡船

任务 20261202-cfd2505b6a / P16，评审者 review_language。最终冻结提交 `8b9a5472f849d6a20ce8708629878b57bfa9cde3`。从冻结目录对象单独展开，以 Python 3.12.14、Playwright 和 Chromium 156.0.8078.79 在 Linux 6.18.64 x86_64 的本机 HTTP 入口操作。

先独立查看了交付的 320 和 375 像素两张石埠截图。“沙纹”一行在两种尺寸均可连续读成 nasira、nashira、nashira、nasira。最窄截图各列间隙较小，五列表头、岸名和完整词尾仍清楚。随后从第一站正常解锁石埠，询完泥盆、翻浪、潮眼，独立测量六行祖录及三岸读音，共 24 格。

| 视口宽（px） | 表的左、右边界（px） | 24 个读音各占一行且完整落在单元格内 | 页面 scrollWidth（px） |
|---:|---|---|---:|
| 320 | 22、298 | 24/24 | 320 |
| 350 | 22、328 | 24/24 | 350 |
| 375 | 26、349 | 24/24 | 375 |

复验办法是在浏览器开发者工具依次调至上列宽度，对 `.sheet>table tbody td` 各建一个 DOM Range，调用 selectNodeContents。每格的 getClientRects() 均只返回一个矩形，将其左右边界与单元格比较，容差 0.1 px，三组均通过。V3 指出的词内折行已关闭。

随后完成第三站、交换规则重做结局、返回第二册重查并刷新。灯罩反序仍给出 soki / sochi 反例；潮眼反序仍给出 nashu / nasu；末册两序均可归档，终点并列显示 tom → tsom → tson 及 tom → ton → tson。第二册旧档显示“末音圆唇 → 细音卷舌；封存词 mosu、shiru”；三站勾同时保留，第三册显示“三渡归档”。重新启航后恢复锁定。独立回放末行 PASS，全程没有页面异常。规则引擎和游戏状态代码的字节散列与 V3 一致。

可用下列命令重放此前的独立游玩路径及两份有限语料枚举。此次独立操作在石埠另行加入上述六行、三宽度的单元格测量。两个 Node 输出与发布记录逐字相同。

```sh
python3 reviews/language-ferry-replay.py .
node tools/audit.js > /tmp/ferry-v4-corpus.json
diff -u evidence/corpus-audit.json /tmp/ferry-v4-corpus.json
node tools/probe-audit.js > /tmp/ferry-v4-probes.json
diff -u evidence/v3-probe-audit.json /tmp/ferry-v4-probes.json
```

最终冻结版通过。排印实测覆盖本批指定的窄屏范围和当前 Chromium，未在实体手机或其他浏览器引擎上外推。
