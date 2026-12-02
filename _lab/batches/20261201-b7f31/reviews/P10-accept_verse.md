# P10《停渡簿》独立交付复验

评审人为 `/root/accept_verse`。作者为 `/root/p10`。我未参与作品开发，从提交 `fd8e55a22a6533790159f4610dc84ce26b4edc0a` 提取项目树 `bda781009ab362fdca3c74266610157425f1fe6a`，在临时目录核对了 README 的运行入口、书签、两种封底与 A4 输出。

在仓库根目录执行了以下命令。

```sh
mkdir -p /tmp/accept-verse-final
git archive fd8e55a22a6533790159f4610dc84ce26b4edc0a:verse-wheel--b7f31--p10 | tar -x -C /tmp/accept-verse-final
cd /tmp/accept-verse-final
node tests/core.cjs
python3 tests/cli.py
python3 tests/browser.py --capture /tmp/accept-verse-capture
pdfinfo /tmp/accept-verse-capture/folio.pdf
```

核心回归通过 128 个种子、3 件交接物和 2 个去向的组合，记录到 362 种不同的「留在此岸」读本、36 条感官转移、9 种回指。CLI 直接输入和书签输入生成逐字相同的 JSON。浏览器测试在获准使用本地回环后通过全部 13 项检查，Chromium 156.0.8078.79 在 1360×900 和 390×844 视口均未报告页面异常。新卷在第五章留白，旧书签恢复原选项，对读版两侧可还原各自封底，导出的独立 HTML 能再打开。生成的 PDF 为单页 A4。

我另取由 37 个「舟」和 `#+&` 组成的 40 字符种子，交接物设为 `bell`，使用 Python 的 `urllib.parse.urlencode` 为 `keep` 和 `cross` 分别构造书签。对两种去向各运行 `node cli.cjs --bookmark … --format json` 和 `node cli.cjs --seed … --motif bell --act … --format json`，同一去向的输出逐字相同，解码后的种子保留了全部三个 URL 保留字符。两种去向的前五章相同，第六章不同。再加一个「舟」后 CLI 返回退出码 2。这验证了长度上限与书签编码同时出现的情况。

复验通过。纸本验证止于 Chromium 生成的 PDF，未试印实体纸张。
