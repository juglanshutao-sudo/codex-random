# Returning Words · 六节回词

写一首 sestina 时，六个词要在六节中轮换位置，最后还要在三行结尾各用一次。这张离线写作桌为每个回词编排位置，把错词定位到草稿源行，并把定稿排成阅读版。运行需要 Python 3.8+，只用标准库。

**先读成品**　[《The Last Fare》排印版](editions/last-fare.html) · [纯文本](editions/last-fare.txt) · [可编辑稿](examples/last-fare.rw)。一座桥通车的早晨，渡口的父女要把一整条航线结算进一张存款单。39 行为本项目原创。

## 五分钟写作流程

在项目目录运行：

~~~sh
python3 returning.py score examples/last-fare.rw
python3 returning.py trace examples/last-fare.rw A
python3 returning.py proof examples/last-fare.rw
python3 returning.py new mine.rw --title "Night Office" --words slip hand change light crossing bell
~~~

用文本编辑器打开 mine.rw，将每行 ⟦write⟧ 换成自己的诗，保留节标题。在三行结尾，首字母指定行内词，次字母指定行尾词。默认配对 BE、DC、FA。选择其他秩序可在建稿时加 `--envoi FA EB DC`。每个字母应恰好用一次。

~~~sh
python3 returning.py proof mine.rw
python3 returning.py export mine.rw my-poem.html --format html
~~~

打印时用浏览器打开 HTML；每节尽量在同一页。TXT 或 HTML 导出都需要校阅通过，输出路径必须尚未存在。返回状态 0 表示成功，1 表示格律问题，2 表示输入、选项或文件问题。

## 编辑约定

第二行 JSON 包含标题、依次对应 A–F 的六个词、结尾三对字母和允许的词形。多词短语可用引号作为一个命令参数。把 `"variants":{}` 改成 `"variants":{"A":["slips"]}` 即可在 A 位接受 slips；校阅会逐处列出。大小写、弯引号和末尾标点会规范化。词干、译词和同音词按作者登记。命令针对用空格分词的文本；不会替连续汉字推断词界。

[作者工作流和格律参照](evidence/research.md) · [最初的匹配试验](evidence/v0.txt)

## 从排印稿回到编辑桌

在朗读时改词，可在 TXT 中直接改标题、诗行和缩进，保留标题和七节之间的空行。用原稿的六词、变体和结尾配对把改动收回，形成一份新稿。尚未合律的用词也会收进新稿，方便继续校阅。

~~~sh
python3 returning.py export examples/last-fare.rw reading.txt --format txt
# 在编辑器中修改 reading.txt，保存为 UTF-8
python3 returning.py restore examples/last-fare.rw reading.txt revised.rw
python3 returning.py proof revised.rw
python3 returning.py collate examples/last-fare.rw revised.rw
python3 returning.py collate examples/last-fare.rw revised.rw --letter F
~~~

collate 按格律槽位对读。两稿的六词、结尾配对、每节行数应相符。[实际改稿比照](evidence/v3-revision.txt)保留了《The Last Fare》结尾的三行改动。初稿以叙述者站不稳作结；定稿把折船交回父亲手里，让他的最后一声“零钱不用找了”落到渡口的旧铃下面。排印语言可以在建稿时用 `--lang fr-CA` 等标签指定，默认为英文。

## 复现与范围

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/revise_demo.py
~~~

第二条命令重建原结尾、导出、改稿、收回、校阅，再比较最终纯文本的每个字节。[阶段记录](evidence/iterations.md) · [立项目标与责任](BRIEF.md)。程序校对作者指定的六个回词和配对；行内词可在末词之前任意位置出现。它不判定隐喻、语义变化或韵律是否成立。
