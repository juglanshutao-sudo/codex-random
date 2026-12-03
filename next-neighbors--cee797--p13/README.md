# 下一轮的邻居

一支给初次领长列舞的人排练的原创对舞。每轮由 A1、A2、B1、B2 四个十六拍乐句组成。舞伴共同向前推进一排，舞者在同列迎面遇到新邻居。队首或队尾落单的一对等完整一轮，交换左右后从原端回场。

[四对排练包 · A4 PDF](demo/v3/four-pairs.pdf)　｜　[网页入口](index.html)　｜　[桌面实拍](demo/v3/desktop.png)　｜　[手机第二轮候场](demo/v3/mobile-wait.png)

## 直接领一次

1. 打印排练包。第一页是领舞口令卡，第二页是八枚可剪名牌，第三至六页是逐句走位，第七页列出八轮邻居与候场者。把队首放在纸顶，每排左右各放同号的一张牌。
2. 音乐前叫「邻居，绕背一周」。跟随卡上的拍位走九个动作。第 61 拍刚开始穿过旧邻时，领舞者就可以预叫下一轮的绕背。
3. 第一轮穿过后，从队首读到队尾应为 2、1、4、3。第二轮只有 1 对与 4 对相邻。2 对、3 对留在端点，至 B2 交换左右、转向队内。第三轮，2 对迎 4 对，1 对迎 3 对。
4. 走满八轮再数名牌。每个人应回到最初的一边、排位和方向。

## 用网页练习

在本目录运行以下命令，访问 http://127.0.0.1:8013/ 。

```sh
python -m http.server 8013 --bind 127.0.0.1
```

选择轮次后点「走拍」。乐句按钮直接跳句，前一式、后一式按动作跳转，拍位滑杆逐拍定位。甲位是实心牌，乙位是浅色牌，尖角表示鼻尖朝向。同号的两人永远是舞伴。候场者用棕色虚框标记。屏幕同时给出正在执行的动作，以及提前四拍要喊出的下一句。全程播放一次往返后，排练停在开场起位。

「配置舞队」接受 3 至 12 对与每对独立编号。人数变更会提供连续数字，可再换成最多四个字的本团编号。点击「打印排练包」会重新排出这支舞队的名牌、四句走位和完整往返清单。编号只在本页会话中使用，刷新会恢复四对默认设置。舞谱为本作品固定编舞；走位线表示中心位置，真人走步的半径、步幅需现场调整。

## 单练队端回场

只练最容易漏叫的这一段，可在「单练一对回场」选舞伴编号和队首或队尾，点击「定位到这一段」。舞图会用红圈跟随这两位。依次点「下一站」，从穿过旧邻、端点候场、换边、完成转身、看清来人，一直走到与新邻绕背。开场即候场的一对从第二步开始；末轮候场的练习会明确提示续跳第 1 轮。可以后退一个站点，或在最后一站从头再练。

例如选 2 对和队首，第 2 轮第 49 拍开始换边，第 57 拍甲在图左、乙在图右，两人朝队尾。第 61 拍看向来人，第 3 轮第 1 拍与 4 对回场。同一时刻，队尾的 3 对迎 1 对。屏幕会同时显示在舞者的普通口令与候场者的独立动作提示。

在单练中点「打印排练包」，末页会加印指定舞伴的停拍清单、三幅名牌位置图与同列迎面者答案。通排和单练打印均使用当前舞队编号。[四对含练习单 PDF](demo/v3/head-return.pdf)　｜　[手机单练实拍](demo/v3/mobile-station.png)　｜　[末页练习单预览](demo/v3/drill-sheet.png)

## 编舞与来源

九个动作依次是邻居绕背、邻居右手转、四人左圆、小列进退、右手星、左手星、四人左圆、向心进退、穿过换邻。末四拍完成一次推进。甲乙固定人名，面朝队尾或队首的身份随候场换向而改变。传统动作名称和队形参照下列资料，排列、中文口令、图稿、程序及排练包均为本项目创作。读者可打印、复制名牌及领舞页供舞团排练。外部论文和图稿的权利归各自作者，本包仅附来源链接。

- CDSS《Calling Contras: The Basics》第 1 页给出 32 小节、64 拍与 A/B 重复的时标。[原文](https://cdss.org/wp-content/uploads/resources/CDSS-The-Basics-of-Calling-Contras.pdf)
- Cary Ravitz《Notes on Choreography》给出 improper 队形及单次推进的组中心变化。本作在 B2 末固定推进一次。[原文](https://www.dance.ravitz.us/choreography.pdf)
- Jeff Kaufman《Dialectical Variation in Contra Dance》第 11 页图 1 解释不正位队形、端点候一轮、交换左右再入场。立项所列学校地址在本次直接下载返回 404，作者主页保存同名论文。[作者副本](https://www.jefftk.com/final-papers/thesis/contra-thesis-1-0-0.pdf#page=11)

## 排练包中的字体

三份归档 PDF（V1 四对、V3 四对、V3 回场单练）都嵌入了以下字体子集。名称由 `pdffonts` 读回，版本和版权取自导出机所用字体的 OpenType 名称表。

| 字体与字重 | 字体版本 | 本机 Debian 软件包 | 版权及适用许可 |
| --- | --- | --- | --- |
| Noto Sans CJK SC Regular、Bold | 2.004 | fonts-noto-cjk 1:20240730+repack1-1 | © 2014–2021 Adobe，SIL Open Font License 1.1 |
| Noto Serif CJK SC Bold | 2.003 | fonts-noto-cjk 1:20240730+repack1-1 | © 2017–2024 Adobe，SIL Open Font License 1.1 |
| DejaVu Sans Mono Bold | 2.37 | fonts-dejavu-core 2.37-8 | © 2003 Bitstream, Inc.，Bitstream Vera 字体许可。DejaVu 的修改属于公有领域 |

Noto 随附通知保留了 Debian 软件包对上游文件列出的 Google Corporation 版权声明。DejaVu 随附通知保留了 Bitstream Vera 商标声明。两份许可文本均取自本机对应软件包的 `/usr/share/doc/<包名>/copyright`。[Noto 上游](https://github.com/notofonts/noto-cjk) · [Noto 版权与 OFL 全文](licenses/Noto-CJK-OFL.txt) · [DejaVu 上游](https://dejavu-fonts.github.io/) · [DejaVu 版权与许可全文](licenses/DejaVu-Bitstream-Vera.txt)

## 复验与边界

```sh
node tests/check.cjs
node tests/drill.cjs
python tests/endguide.py after
python tests/browser.py
```

前两项使用 Node.js 内置模块。浏览器实操使用 Python Playwright、PyMuPDF 和 /usr/bin/chromium，启动临时本地服务，操作真实浏览器并重新导出 PDF、截图和逐拍口令。成品运行只需静态服务器和浏览器。

- [三至五对完整往返](evidence/v0-rounds.csv) 与手算换牌顺序对照。测试另外以折返位置公式独立核对 3 至 12 对的全部排位和方向，每对在一个周期内与每一个其他舞伴对相遇两次。
- [半拍采样结果](evidence/v0-check.json) 共 332820 个舞者位置、150 对次端点回场。每轮比较第 64 拍落点与下一轮起点，并用人工写出的关键动作落点核对第一组。采样最小中心间隔为 0.24 个归一化排距，仅衡量摆位模型。
- [64 拍预叫记录](evidence/v3/caller-64.tsv) 来自浏览器逐拍读回。[界面复测](evidence/v3/browser.json) 含换邻、暂停、人数和编号校验、中文编号、12 对布局、打印页数。七页与十页分别对应四对与十二对。
- 完成桌面摆牌模型、口令通读的逐拍核对及打印预检。尚无真人舞团、乐队或实体打印排练记录。[迭代记录](evidence/iterations.md)

V2 将独审者指出的候场拍位、身位和新邻补到舞图下方。[V1 失败输入及输出](evidence/v2/before.json)　｜　[V2 同输入复测](evidence/v2/after.json)

V3 逐个检查 3–12 对在两个端点的 150 段独立练习，15 段跨越往返周期边界。实测默认四对打印七页，含单练八页，十二对打印十页，含单练十一页。尚无舞团真人走舞或实体纸张测量。[150 段清单](evidence/v3/drills.csv)　｜　[浏览器六站操作记录](evidence/v3/browser-drill.json)
