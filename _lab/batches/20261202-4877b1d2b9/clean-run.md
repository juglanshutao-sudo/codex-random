# 从提交归档运行 16 个交付入口

2026-12-03 UTC，对提交 `ec055007fc2bc35b13a9735be8deb92fa71e9c71` 执行 `git ls-tree --name-only`，选出本批 16 个项目目录，用 `git archive --format=tar` 导出并在新的临时目录解包。下列命令分别在对应的解包目录运行。输出变量 `$OUT` 的实测值为 `/tmp/4877-clean-release-6iolpqep/out`。这次检查验证取出仓库文件后能否使用。环境为 Debian 13 x86_64、Python 3.12.14、Node 24.22.3、Chromium 156.0.8078.79、FFmpeg 7.1.5。

16 个入口最终均返回 0。两个游戏初次启动在创建回环套接字时收到 `PermissionError: [Errno 1] Operation not permitted`。取得本机网络权限后，在相同的解包目录重跑原命令，两次浏览器报告的 `pageErrors` 都是空数组。

| 项目 | 运行命令 | 本次观察 |
| --- | --- | --- |
| P01 截面计数台 | `python3 -B section_census.py run examples/registered.json --out "$OUT/census"`<br>`python3 -B section_census.py measure examples/registered.json examples/hand-section.csv` | 160 箱，17 项判据，程序报告 PASS。七球输入在厚度 1 下，中心框计数 3、触框计数 5。 |
| P02 河网通行组合 | `python3 -B plan.py evidence/witness.json --curve --verify` | 预算 5，B4+B5 的通行指数为 42.656900654，与穷举值一致。贪心组合为 34.101725164，报告同时列出预算转折点。 |
| P03 低比分账本 | `python3 -B ledger.py run --out "$OUT/football"` | 五项登记判据均为 pass。稳定、独立、反转三种情景的留出增益依次为 +0.007579、−0.000261、−0.024966 nats/场。 |
| P04 震级刻度 | `python3 -B magnitude_steps.py examples/ridgecrest-ml.csv --width 0.01 --first-center 2.0 --cut 0 20 40` | 三个截点保留 220、220、217 个事件，对应分档斜率 0.3732、0.4506、0.5597，输出同时列出近似似然比区间。 |
| P05 双子文集 | `python3 -B folio.py build example/folio.json "$OUT/fog-radio.epub"`<br>`unzip -t "$OUT/fog-radio.epub"`<br>`pandoc -f epub -t plain "$OUT/fog-radio.epub"` | 编译 3 章、9 个标题。压缩包完整，Pandoc 重开读出「两次回声」及「回值班室」。重建 EPUB 与归档示例 SHA-256 一致。 |
| P06 更正沿革 | `python3 -B notice_trails.py audit examples/bibliography.txt examples/snapshots/*.json` | Shell 将通配符展开为 6 个真实快照。报告列出 6 个书目项、3 对有向关系和每份快照的哈希。L1 保留 2026-05-01 与 2026-02-13 两个来源日期。 |
| P07 试题计分镜 | `python3 -B weigh.py examples/press-check.xml --all` | 16 种合法作答全部列出。只选 poster 得 0.5 分，选择 bleed、fonts、poster 得满分 2 分。 |
| P08 列表编号校样 | `node counter.mjs examples/press.json cs-plate -2,0..5`<br>`pdfinfo evidence/specimen.pdf` | 输出 7 行编号。5 对应「〔0005〕」加 U+0020，轨迹显示回退到 cs-folio。随附 PDF 可读，为 1 页 A4。 |
| P09 一耳两路 | `python3 -B render.py --score score.json --out "$OUT/recording"`<br>`python3 -B verify.py`<br>`python3 -B evidence/playback/check.py` | 生成 306 个起音、1,525,632 帧、63.568 秒的录音。9 个 FLAC 解码成功，分轨叠加最大残差为 0。ffplay 全曲送入 SDL 文件设备，去除首尾 1,024 与 128 帧静音后，PCM 全帧一致。未作耳机监听。 |
| P10 摆迹字帖 | `python3 -B edition.py --score score.json --phase 0 --out "$OUT/plates"`<br>`pdfinfo "$OUT/plates/pendulum-types.pdf"`<br>`pdftoppm -f 4 -l 4 -r 72 -png "$OUT/plates/pendulum-types.pdf" "$OUT/plate"` | 版次 C461FD51，4 页 A3，第四页渲染为 842 × 1191 像素。重建 PDF 与归档图册 SHA-256 一致。 |
| P11 折线球场 | `python3 -B tests/browser.py` | Chromium 从本机 HTTP 根路径打开，起始为 18/18 步。复演种子 1 门前残局 E、D、E 得到蓝队胜，操作了回放、重返实战、电脑应对和触控方向盘。桌面 1366 × 900、小屏 390 × 844。 |
| P12 缺印鉴定室 | `python3 -B tests/browser.py` | Chromium 从本机 HTTP 的 `/index.html` 打开，键盘操作解出三关，各核对 21、21、78 对牌。重载恢复、报告解码、6 次触控均完成，320、390、768、1280 像素宽度均未横向溢出。 |
| P13 望远镜求和簿 | `python3 -B ledger.py demo`<br>`python3 -BS verify.py evidence/factorial.json`<br>`python3 -B verify_no_solution.py evidence/harmonic.json` | 阶乘示例报 40,319。两个核验器分别输出 `VALID polynomial identity`、`VALID no rational multiplier`。 |
| P14 衍纸定长尺 | `python3 -B coil.py examples/bench.csv --paper A4 --out "$OUT/coils"`<br>`pdfinfo "$OUT/coils/worksheet.pdf"`<br>`pdftoppm -f 1 -l 1 -r 72 -png "$OUT/coils/worksheet.pdf" "$OUT/coil"` | 13 条、总长 2,144.8 mm，1 页 A4。花心清单列出 101.6 mm、10.178819 圈。页面渲染为 596 × 842 像素，PDF 与归档样张 SHA-256 一致。 |
| P15 方格素因子 | `python3 -B gaussian.py squares 325`<br>`python3 -B gaussian.py factor 6 17`<br>`python3 -B verify.py examples/30.json --expect 30 0` | 325 得到三组无序表示、24 个有序带符号格点。6+17i 分解为 −i × (1+2i)² × (3+2i)。核验器确认示例格点 (30,0)，范数 900。 |
| P16 折起站台 | `python3 -B build.py --out "$OUT/folds"`<br>`python3 -B verify.py --out "$OUT/folds"`<br>`pdfinfo art/platform-a4.pdf` | 重建的正篇 3 页、试折单 1 页、折态 3 页，全部可渲染。第三幕合缝句为「我们共用一把伞。」数字尺读数 50.0006 mm。Inkscape 输出两类 Pango/GTK 对象包装警告，生成与核验均返回 0。 |

两款游戏的触控使用 Chromium 设备模拟。印刷品检查覆盖数字页面、尺寸和渲染，未进行实物打印。
