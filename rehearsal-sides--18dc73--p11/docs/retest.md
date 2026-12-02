# V3 独立复验 · 台词抽页室

**通过。** 初评 R1 已关闭。单独拿起任意一张长场续页，都能辨认演员、场号、稿次和物理页次；六页内连续承接全部 40 组提示和接词。长双声部续页也能分别跟读本人和对手。

2026-12-02 UTC，复验人 `/root/verify_games_final`。版本为 `31a9da71984dced7443d402ad905918f2b3d2c5b`，项目 Git 树为 `6cfea831f1782f7f4de5be2fa6d8b3daa6a1b9f8`。两个程序文件的 SHA-256 如下。[初评](review.md)

```text
83af03cd0b5e5ffaa0748731360e7fb195b7c168c50214d1c0adf6e6880f6850  sides.py
b133ad96865f04977d85dec86537c60d53a95efd5a80015fec99417ada00603c  sheet.py
```

## 先读印件

只看第二张长场印页就能指认「Lin | Scene 23A」「Page 2 / 6」和页脚稿号 48238f8d。首组为 RUTH 的 L34、Lin 的 L37，提示 06 接本人 06，本页一路读到 12。双声部第二页可见 31B 场、另一稿号 a4fcbe0a 和续说标识；Lin 左栏接第 05 至 10 段，PORTER 右栏始终注明原稿 L50。右栏三次给出字符区间，可追到同一长行的断点。打开两份归档 PDF 抽取全部页文，确认这两张图的前后页确实属于同一份排练单。[长场第二页](../evidence/v3/long-page-2.png) · [双声部第二页](../evidence/v3/dual-page-2.png) · [长场 PDF](../evidence/v3/long.pdf) · [双声部 PDF](../evidence/v3/dual.pdf)

## 重新导出并对稿

- **R1。** 从 Fountain 原稿运行 CLI 导出，再用 Chromium 156.0.8078.79 按 A4 生成 PDF。从新印件逐页取出物理页码、稿号、演员、场号以及成对的提示和接词。六页分布依次为 01–05、06–12、13–19、20–26、27–33、34–40。末页含完整第 40 组，每张纸都有正文。
- **长双声部。** 新印件共六页，左栏各页有 4、6、8、10、10、2 段。右栏 L50 的字符区间顺接，后面的中文长行仍能拼回原文；对手说完后页上标有 “Voice finished”。验证了纸面文字边界、两栏顺序和手机 390 像素宽时的横向范围。两份新 PDF 与归档件逐页文本相同，在同一引擎以 72 dpi 栅格化后的十二张页面也逐像素一致。
- **演员跟读。** 从 `last-ferry.fountain` 只选 12、12A 场导出 Lin；用原稿逐行核对新索引。12 场依次以 L11 提示进入 L14 的括注和 L15 的回答，再由 L18 接 L21。12A 先读 L29–30 独白，再听 PORTER 的 L34 “This one?”，Lin L37 与 PORTER L40 并排同说 “On three.”。标准库用例 10/10 通过。[示范单](../demo/sides.pdf) · [源稿](../examples/last-ferry.fountain) · [逐页记录](../evidence/v3/audit.json)

复验覆盖本机实际生成的 PDF。真实纸张、剧组阅读速度及其他浏览器排版引擎尚未实测。

## 重现

以下命令从项目目录执行，`out` 使用新建的临时目录。重印需要 Chromium、Python Playwright 和 PyMuPDF。

```sh
export PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
sha256sum sides.py sheet.py
python3 -m unittest discover -s tests -v
python3 sides.py inspect examples/last-ferry.fountain
python3 sides.py export examples/last-ferry.fountain --role Lin --scenes 12,12A --out "$out/sides"
python3 evidence/verify_print.py "$out/print"
pdftotext -layout "$out/print/long.pdf" -
pdftotext -layout "$out/print/dual.pdf" -
```
