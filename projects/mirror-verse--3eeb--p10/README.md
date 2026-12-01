# 镜句小谱

打开 [index.html](index.html)，从《退信》或《针脚》开始。在《退信》里点第二行，再按「反读」，跟着“我已经不相信”走到第六行。读它下面的那一句，看看投递员这次还愿不愿意退信。

[顺读与反读的纯文字版](evidence/readings.txt) · [查阅与创作取舍](docs/references.md) · [设计比较](docs/design.md)

## 如何读

- 两篇原创作品各有两个完整读本。行镜反转行序；词镜同时反转行序和行内三个词组。每一面的句读单独拟定，同一个词块只有一个原稿地址，重复的“一针”也有各自的位置。
- 点任一句可查另一面对应的行号和正文，「翻到此句」把焦点带到同一份原稿的镜面位置。换读法仍选中这句，换篇从第一页开始。可用 Tab、回车、空格及上下方向键操作。
- 「摊开两面」并排列出正反读本。选《针脚》第四行开头的“一针”，两面的高亮分别落在第一格和第三格。「读后笺」可以在读完后展开。
- 网页由同目录静态文件构成，请保留整个目录。允许本地网页的浏览器可双击打开。有文件策略限制时，在本目录运行 `python -m http.server 8000 --bind 127.0.0.1`，再打开 `http://127.0.0.1:8000/`，可全程离线阅读。界面使用本机可用的中文宋体与黑体，字形随系统而异。当前受管 Chromium 禁止导航至 file://，已实际核验本机 HTTP 入口。

## 修改谱稿

使用 Python 3.9 及以上版本，编译和校验仅用标准库。在本目录执行以下命令。

```sh
python tools/compile.py
python tools/compile.py --format text
python tools/compile.py data/book.json --format js -o book.js
python -m unittest discover -s tests -v
```

复制 [data/book.json](data/book.json) 再编辑。每篇至少三行且总行数为奇数。行镜每行一个词块，词镜每行三个且中央行的首尾词相同。`ends` 两组标点按各自的阅读顺序填写，`hinge` 是从零开始的原稿批注行。读者端使用编译产物 `book.js`。编译器验证相称、字段、词块与标点。正文词块不接受 Unicode 标点，中文句读填在 `ends`。诗意连贯性需要人工朗读。自制篇目可复用信封或绣针的版画。

## 复现与来源

浏览器测试另需 Playwright Python 和 Chromium。运行 `python tests/browser.py --stage local` 会从临时本机 HTTP 服务读取离线资源、操作读法和句子、检查 1280、390 与 320 像素视口，并在 evidence 下生成实际画面。可通过 `CHROMIUM` 指定浏览器路径。选配 Pillow 后可运行 `python tools/illustrate.py` 重新刻绘两幅确定性插图。

[末版桌面](evidence/final-desktop.png) · [末版手机](evidence/final-mobile.png) · [双面词格](evidence/final-fold-mobile.png) · [独立评审记录](docs/review.md) · [各轮证据](docs/iterations.md)

项目负责人为 P10。诗文、程序、版画均为本项目原创；代码、文字、图像按 [MIT 许可](LICENSE) 分发。参照作品仅作设计研究，详情见来源页。项目在当地设备阅读，无跨设备存档。
