# 余字回信

一张原稿寄给两个人。你在纸上圈字，圈起的按原序成为朱笺，所有余字连同标点一起成为青笺。三份原创底稿各藏两种读法，也可以各自断行、写出第三种。适合一个人拆谜，或两人各读一色，交换同一个字之后再读一遍。

[进入游戏](index.html) · [桌面实玩](docs/evidence/revision/desktop-play.png) · [小屏实玩](docs/evidence/revision/mobile-play.png) · [完成后复演](docs/evidence/revision/mobile-proof.png)

## 运行

在本目录执行下面的命令，然后打开浏览器访问 `http://127.0.0.1:8000/`。静态文件、插画、题库、存档和导出均在本机。浏览器禁用存储时，仍可完成当前游戏。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

## 拆第一张纸

先读「退潮以前」。点原稿上的「船」，它就从青笺进了朱笺；再点便还给青笺。每一边的题签给出行长和若干露出的字，□ 可放一个字位。要同时满足两边。开头已圈两字，无固定字位，错了可以撤回。

- **核对双笺** 会指出第一处与题签不符的字或数量差。「指一字」从离当前稿最近的合法分法中给一条提示，一次只建议一个位置。
- **换信与读法** 可切换渡口、门房、种子站三封信。每个命题与自由稿分别保存在当前浏览器的本地存储。
- **自由落笔** 能将任何非空的两条互补子序列合印。点诗中某字，在它后面断行，再点接回。原稿仍负责换边。
- **合印存笺** 提供可前后拉动的逐字复演。下载的 SVG 使用同一坐标系放置朱、青两层，每字带从 1 开始的原稿地址，打开即能看到合印与两首诗。[实际浏览器导出的《守灯》印样](docs/evidence/revision/night-proof.svg)

合印后若出现「同文异址」，可输入配字号跳到那一稿。复演与下载随之改用相应地址，上方原稿仍可继续编辑你自己的选法。「回到我的配字」可恢复你的复演与下载。按原稿从左到右，同一位置先给朱笺的分法排在前面。自由断行跟随两封诗中的字序。

## 一处有意留下的歧义

「给晚归的人」末段是「夜夜，雪落。我醒着。」在「守灯」中，朱笺要读「夜，我醒着。」，青笺要读「夜雪落。」。相邻两个「夜」给谁先拿都成立。印样中地址不同，两人的文字相同。「借门」则抽走「过路的风」中的「风」送到雪前，留下的「过路的」像是门外真实站着的人。

[原选《守灯》印样](docs/evidence/revision/night-proof.svg) · [另一份异址印样](docs/evidence/revision/night-alternate.svg) · [手机切换两稿](docs/evidence/revision/mobile-editions.png) · [修订与多解验证](docs/evidence/revision/README.md)

[含剧透的六种作者读法与地址解数](docs/evidence/collection.txt) · [设计选择和四个参照](DESIGN.md) · [实验条件与边界](docs/evidence/README.md)

## 复验

```sh
node tests/probe.js
node tests/collection.js
node tests/addresses.js
python tests/browser.py
```

前三条仅需 Node。浏览器操作脚本使用 Python Playwright、系统 Chromium（脚本中的 `/usr/bin/chromium`）和本地回环连接，可用 `--screens /tmp/remainder-shots` 留存截图与一份合印。题库见 `letters.js`，按地址拆字、通配符和最近解提示见 `engine.js`，网页与印样导出见 `app.js`。所有文字和三枚邮票插画均为本项目原创。

[独立评审与修复复验](reviews/README.md)

[本批数据、作品材料和依赖的来源与使用条件](../_lab/batches/20261202-05fda3b412/sources.md)
