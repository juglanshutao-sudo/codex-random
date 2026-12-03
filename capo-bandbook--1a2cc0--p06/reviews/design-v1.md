# 双谱夹独立排练评审

对象为 d4aa6f48 的 V1。评审者未参与实现，先只看两张图并写 design-visual.md，再阅读 README、evidence/references.md、bandbook.py、chordbook.py、page.py 和 page.css。参照中 ChordPro 的书写调/夹位规则及 OnSong 的固定合奏实音是本次核对依据。外部商业工具未在本次运行。

## 独立制谱、打印与重开

原稿为中文标题和歌词，书写 C、源夹二品，和弦行是 `[C/E]同[G7]行。`，另起一行 `[C] | [F] | [G7] | [C] |`。使用 `python -B bandbook.py independent.cho fresh --key Eb --capo 3`，实音谱得到 Eb/G、Bb7 与空弦标记，吉他谱得到 C/E、G7 与第三品。重读生成的 guitar.cho 并指定夹三品，两份 .cho 和 HTML 全部逐字节重现。夹十二品及重用已有目录均返回 2，前者没有产生结果目录。

Chromium 在 360 × 740 视口从本机 HTTP 打开生成页，实际选择 Concert only、Guitar only、Both parts，可见谱数为 1、1、2；从两份谱各点 Download .cho，保存内容与 CLI 产物逐字节一致。用 Chromium 打印引擎实际生成三份 A4 PDF，pdfinfo 的页数分别为 1、1、2。pdftotext 核对出对应角色、正确调名和夹位；双页输出为实音在前、吉他在后。此处使用 PDF 验收，未使用物理打印机；环境限制 file://，通过本机 HTTP 完成功能验证。

## 中优先级：器乐小节线与和弦分开

打开内附样例，选 Guitar only 看 Instrumental turnaround。D/F♯、G6/9、D/A、A7 与 D 在同一行，但小节线全部在下一行。独立输入的单和弦小节也能复现。360px 视口测得和弦框顶部约 394.7px，小节线框顶部 411.5px；实际打印导出的 PDF 也先出现 C F G7 C，再一整行竖线。完整原 .cho 保留了正确的同排小节。分隔两和弦或一小节含多个和弦时，谱手要对照两排判断器乐节拍。

建议仅将纯器乐行的小节线、和弦和重复记号排在同一基线；保留歌词行的音节锚定。复验应包含仓内第三小节 D/A 与 A7 共用一个小节、无歌词原稿、只打印吉他谱与手机窄栏换行。
