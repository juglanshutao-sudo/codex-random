# 沉默电台双人案

雾汀渡口就要拆了。你与搭档各守一间值班室，手里只有半份原始记录。赶在电量耗尽前，用八封电报证明五只蜡筒的播出次序。

## 坐下就能玩

两人、两支笔。单面打印下列文件，各一份，普通 A4 或按纸张缩放。可用两台设备各自查看角色纸，再用纸笔划行。没有主持人，桌上无需运行程序。

| 分给谁 | 印件 |
| --- | --- |
| 两人共读 | [00 开局规则](print/last-ferry/00-rules.pdf) |
| 西岸收音员私持 | [01 西岸档案](print/last-ferry/01-west.pdf) |
| 东岸抄谱员私持 | [02 东岸档案](print/last-ferry/02-east.pdf) |
| 桌面中央 | [03 电报簿](print/last-ferry/03-log.pdf) |
| 封单后翻开 | [04 结算纸 · 有解答](print/last-ferry/04-sealed.pdf) |
| 局后复盘 | [05 完整演练局 · 有解答](print/last-ferry/05-walkthrough.pdf) |

先试规则页上的三字母例子。首封由西岸提问。每封问一对字母的先后，答者检查**自己剩下的每一行**。全是回「+」，全否回「−」，两种都有回「?」。答不明也用一格电。确答只让提问者划行。双方都仅余一行，或八格电量耗尽，就各自交单。两人都能独立证明并写对播出次序才获胜。

## 复核记录

Python 3.10+ 标准库即可复核。以下两条命令会显示解答。

```sh
python3 -B duet.py audit
python3 -B duet.py replay demo/last-ferry.json
```

记录是一份 UTF-8 JSON。下例是未结束的一局。按西岸先、东岸后依次追加电报。电码为 AB、AC、AD、AE、BC、BD、BE、CD、CE、DE 之一；纸上的「−」也可键入 ASCII 减号。封单时加上 `ballots`，这是西岸、东岸各一串五个字母的数组。结算结果可以是「复播成功」或「封存」。非法回电、提前封单、重复字母、超限和错案记录以状态码 2 说明原因；合法记录返回 0。局中不要运行带余行统计的复核。

```json
{"case":"last-ferry","telegrams":[["AC","?"]]}
```

## 重印与检验

现成 PDF 可离线阅读。重制需要 Python Playwright、Chromium、Noto Sans/Serif CJK SC 和 DejaVu Sans Mono。印件检验另需 PyMuPDF 和 Pillow。浏览器只加载内存里的本地排版。直接运行以下命令。

```sh
python3 -B -m unittest discover -v
python3 -B evidence/v0_probe.py
python3 -B make_print.py --out /tmp/duet-reprint
python3 -B verify_print.py --dir /tmp/duet-reprint
```

[局后工程与验证记录](ITERATIONS.md)含剧透。故事、人物、规则文字和版式均为本项目原创；三款参照仅用于分析玩法。PDF 中的子集字体沿用其原许可。[字体许可](FONT-NOTICES.txt)
