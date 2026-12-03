# P05 产品终评

2026-12-03 UTC，独立评审人 /root/review_practical。按 Git b0726defab1c04ebee88a45225553006b4fbb881 导出后在 Linux x86_64 重跑。本人未参与作品开发或修订。

**通过。** 合订编辑清单、两种 Unicode 链接和外链端口均达到 V1 验收条件；V3 生成的清单可以用来在源稿中定位每条最终链接。

在项目目录运行 `python3 -B folio.py build example/folio.json /tmp/fog-radio.epub`，再运行 `python3 -B folio.py links example/folio.json`。Python 3.12.14 下成书与发布版 SHA-256 相同。Pandoc 3.1.11.1 回读与已发全文一致；PyMuPDF 1.26.6 按 400×595 pt 重排成三页。亲自查看第一屏，中文标题、两级小节、项目符号与两个章节跳转均清楚。全书连同目录共 15 个本地链接均能找到节点，另有两个外链。重新编译固定版本 Lagrange 的三份源稿得 3 章 32 标题。6 项原测试通过。[运行记录](final-run.txt) · [本次渲染](final-first-page.png)

独立读取 ZIP 内三章 XHTML，将 8 个正文链接逐一与新清单的源路径、源行、标签、目标、外部性核对，含 2 个外链，行号可追回原始 Gemtext。以仅有“Straße”标题的源稿试验，`#straße` 和 `#strasse` 同到 `#strasse`。重复 chapters 字段时 check、build 退出 1，非法端口指向源稿第 2 行，失败后已有书的散列相同。[独立复算脚本](final-check.py) · [复算输出](final-verification.txt)

复验命令为 `python3 -B reviews/product/final-check.py`。软件回读覆盖书内导航，外部协议能否实际唤起应用取决于阅读器，未实测实体墨水屏。
