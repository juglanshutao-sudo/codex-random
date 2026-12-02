# 沉默电台双人案

雾汀渡口就要拆了。你与搭档各守一间值班室，手里只有半份原始记录。赶在电量耗尽前，用八封电报证明五只蜡筒的播出次序。

## 坐下就能玩

从第一案《末班渡船》或第二案《纸上的暴雨》中选一案。两人、两支笔。单面打印下列文件，各一份，普通 A4 或按纸张缩放。可用两台设备各自查看角色纸，再用纸笔划行。没有主持人，桌上无需运行程序。

| 分给谁 | 01 · 末班渡船 | 02 · 纸上的暴雨 |
| --- | --- | --- |
| 两人共读 | [渡口开局规则](print/last-ferry/00-rules.pdf) | [剧场开局规则](print/paper-storm/00-rules.pdf) |
| 第一位玩家私持 | [西岸收音员](print/last-ferry/01-west.pdf) | [西翼拟音员](print/paper-storm/01-west.pdf) |
| 第二位玩家私持 | [东岸抄谱员](print/last-ferry/02-east.pdf) | [东翼舞台监督](print/paper-storm/02-east.pdf) |
| 桌面中央 | [渡口电报簿](print/last-ferry/03-log.pdf) | [剧场电报簿](print/paper-storm/03-log.pdf) |
| 封单后翻开 | [渡口结算纸 · 有解答](print/last-ferry/04-sealed.pdf) | [剧场结算纸 · 有解答](print/paper-storm/04-sealed.pdf) |
| 局后复盘 | [渡口演练局 · 有解答](print/last-ferry/05-walkthrough.pdf) | [剧场演练局 · 有解答](print/paper-storm/05-walkthrough.pdf) |

先试规则页上的三字母例子。首封由第一位玩家提问。每封问一对字母的先后，答者检查**自己剩下的每一行**。全是回「+」，全否回「−」，两种都有回「?」。答不明也用一格电。确答只让提问者划行。双方都仅余一行，或八格电量耗尽，就各自交单。两人都能独立证明并写对播出次序才获胜。

## 想要一点提示

角色纸的「参考频点」供两人自选使用。第一次玩可以遵循它，只在给出的几个电码中找自己仍不能肯定的一题。这些字母对没有附上答案，答者照常查自己剩余的行，任何回电都照常消耗一格电量。想自由选题时，直接使用共用电报簿的十个电码。

可选的电脑中继台只报下一道建议电码。它用整份案卷和公开电报簿检查电量是否足够，双方仍亲自作答和划行。复制下面示例记录，按真实局面补入电报后再运行。局中使用 `cue`；`replay` 和 `audit` 留到结束后。

```sh
python3 -B duet.py cue demo/first-pulse.json
python3 -B duet.py --case cases/paper-storm.json replay demo/paper-storm.json
```

## 复核记录

Python 3.10+ 标准库即可复核。以下两条命令会显示解答。

```sh
python3 -B duet.py audit
python3 -B duet.py replay demo/last-ferry.json
```

记录是一份 UTF-8 JSON。下例是未结束的一局。按西岸先、东岸后依次追加电报。电码为 AB、AC、AD、AE、BC、BD、BE、CD、CE、DE 之一；纸上的「−」也可键入 ASCII 减号。封单时加上 `ballots`，按第一、第二位玩家的顺序，各填一串五个字母的数组。结算结果可以是「复播成功」或「封存」。非法回电、提前封单、重复字母、超限和错案记录以状态码 2 说明原因；合法记录返回 0。局中不要运行带余行统计的复核。

```json
{"case":"last-ferry","telegrams":[["AC","?"]]}
```

## 重印与检验

现成 PDF 可离线阅读。重制需要 Python Playwright、PyMuPDF、Chromium、Noto Sans/Serif CJK SC 和 DejaVu Sans Mono。印件检验另需 Pillow。浏览器只加载内存里的本地排版。直接运行以下命令。

```sh
python3 -B -m unittest discover -v
python3 -B evidence/v0_probe.py
python3 -B study/question_policies.py
python3 -B make_print.py --out /tmp/duet-reprint
python3 -B verify_print.py --dir /tmp/duet-reprint
python3 -B make_print.py --case cases/paper-storm.json --out /tmp/duet-theatre
python3 -B verify_print.py --case cases/paper-storm.json --dir /tmp/duet-theatre
```

自定义 `--record` 排印演练页时，请提供对应案卷已复播成功的完整记录。未封单或封存的记录可用 `duet.py replay` 复核。

[局后工程与验证记录](ITERATIONS.md)含剧透。故事、人物、规则文字和版式均为本项目原创；三款参照仅用于分析玩法。PDF 中的子集字体沿用其原许可。[字体许可](FONT-NOTICES.txt)
