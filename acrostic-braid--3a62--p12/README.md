# 双岸书简

阿苇离开南岸后，母亲还是把桌上一只杯留空。信一行行横着读，是家常话。从每行第一个字往下读，是母亲所在之处；顺着末字读，是她没有直接开口的请求。女儿用这两句话的倒换写了回信。

| 往来 | 信笺 | 作者校样 | 可改稿 |
|---|---|---|---|
| 母亲，停航第一晚 | [留一只空杯](demo/south-bank/letter.pdf) | [逐行校字](demo/south-bank/proof.pdf) | [south-bank.json](examples/south-bank.json) |
| 女儿，复航前一早 | [椅背的小鱼](demo/crossing/letter.pdf) | [逐行校字](demo/crossing/proof.pdf) | [crossing.json](examples/crossing.json) |
| 母女，水退之后 | [纸底的黎明](demo/after-water/letter.pdf) | [逐行校字](demo/after-water/proof.pdf) | [after-water.json](examples/after-water.json) |

![从实际 PDF 渲染的读者信与作者校样](demo/spread.png)

## 在纸上读，在终端改

在项目目录运行。Python 3.10+，Linux 或 macOS。写作、求解、JSON 和纯文本导出只用标准库。印制 PDF 需要 PyMuPDF（实测 1.26.6）；重放含缩略图，需要 Pillow。所有操作在本机完成。

```sh
python letters.py show examples/south-bank.json
python letters.py new my-letter.json
python letters.py options my-letter.json 1
python letters.py pin my-letter.json 1 r1b
python letters.py options my-letter.json 4
```

把起句换成「我剪短了灯芯，省一点夜，留着等。」并锁住它。此时第四行的 r4b 也以灯芯为主物象。尝试 `python letters.py pin my-letter.json 4 r4b`，会看到第 1、4 行的最小冲突组，退出码 3，上次成功的稿子仍可重开。改写一个四行候选，再正式印出。

```sh
python letters.py write my-letter.json r4d '岸边那排旧钉拔下来，一枚也能带回家。' 钉孔 门牌
python letters.py choose my-letter.json 4 r4d
python letters.py budget my-letter.json 器皿 1
python letters.py show my-letter.json
python letters.py export my-letter.json my-edition
python letters.py show my-edition/draft.json
```

`my-edition/letter.pdf` 与 `letter.txt` 可单独交给读者。另存的 `proof.pdf` 和 `proof.json` 记有两道暗句、逐行首尾、物象、意群及其用量。完整创作文件 `draft.json` 含词行库、选行、锁、预算与信件题署，可继续编辑。仅需文本时，在 export 后加 `--text-only`。新建与导出均使用新文件名或目录名。

## 自写第四封

```sh
python letters.py new snow.json --from blank --head 夜夜 --tail 明明
python letters.py meta snow.json --title 两夜 --address '给守夜人。' --signature '初雪后'
python letters.py write snow.json a '夜深孤盏明。' 灯 光
python letters.py write snow.json b '夜雪透帘明。' 雪 光
python letters.py budget snow.json 光 2
python letters.py solve snow.json
```

`write` 也能改同一 ID 的旧句。`messages 草稿 首句 尾句` 改暗句，`unpin 草稿 行号` 解锁，`budget 草稿 意群 off` 取消该项预算。结构正确的在写稿可以暂时无解；`solve` 只保存成功的选行，`show` 计算并显示。手工编辑 UTF-8 JSON 也可增删行、改锁或调整预算。删掉 ID 时要一起清除指向它的锁，把对应 chosen 设为 null。

## 一句怎样算合格

- 两句暗语等长，1 至 16 个 Unicode 字母或数字。汉字按一个码点一字。正文中用 Python `isalnum()` 提取字母、数字、汉字；忽略标点、空格与其余符号。英文区分大小写。组合附标文字需注意按码点计数。
- 每行有一个作者标注的主物象和零至四个意群。全诗中主物象不可重用，去除符号后的同一行文也不可再用。每个设置上限的意群按命中行数计费。这些是作者的编辑标记，程序不会理解未标注的意象或识别近义词。
- 每行先筛首尾与锁，再做带记忆的回溯。按相对上次选行的最小替换数选稿；平局按候选数少的位置优先、再按行号、稳定 ID 决定。无解时反复移除仍无解的行，获得删去其中任一行后便可排通的行组。它可能不是所有行组中行数最少的一个。
- 最多 160 个候选。求解超过 180000 个搜索状态会报告结论未定，退出码 2；格式或文件错误同为 2。已证实无解为 3，成功为 0。未覆盖的印刷字形可走纯文本导出。

## 复核

```sh
python v0/check.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
python replay.py /tmp/my-new-letter-editions
```

重放脚本从普通 CLI 完成三封原信及一封修订稿的导出，并记录被拒的锁行。完整输出可查 [改稿过程](demo/session.json)、[冲突见证](demo/conflict.json) 和 [修订后信笺](demo/revision/letter.pdf)。脚本输出目录须尚未存在。[创作依据与参照](REFERENCES.md) · [迭代记录](ITERATIONS.md)

## 改一盏灯，结尾怎么办

先把母亲那封信的结尾改为「剩下半寸灯芯守家」，作为这一轮底稿。再试着将起句换成「我剪短了灯芯，省一点夜，留着等。」两处都要用灯芯。作者可以看看还容得下几种结尾，再定稿。

```sh
python letters.py new wick.json
python letters.py choose wick.json 4 r4b
python letters.py rehearse wick.json 1 r1b
python letters.py rehearse wick.json 1 r1b --pick 2 --edition chosen-wick
python letters.py show chosen-wick/draft.json
```

实得两种最少改两行的方案。第一种以旧钉认门；第二种靠家中那条狗听出脚步。两种都保住茶梗与晾衣绳。试排单留原件，可以把改稿导出到另一个目录。打开 [改稿对读 PDF](demo/rehearsal/edition/comparison.pdf)，逐行读旧句、新句、换句缘由和另一个结尾。[底稿](demo/rehearsal/edition/before.json) · [选定的新信](demo/rehearsal/edition/letter.pdf) · [完整反事实校样](demo/rehearsal/edition/rehearsal.json)

`rehearse` 以最近保存且当前仍合规的选行为基准。它试锁指定行，按更动 ID 的行数寻找全局最少改动，保留原锁。按稳定顺序显示至多八个同成本方案，另探第九种以判断截断与唯一性。可见备选均附新句全文。另存稿锁定指定行，记录本次选择的其他行。对每一条连带改行，再试一次强行保住旧句：不可能时输出最小冲突行组；可能时给出完整反例及成本，可辨同成本改法与需要多换几句的改法。若曾通过 write 或预算修改使底稿失去可行性，先 solve 保存一版可行稿。重放 `python replay_rehearsal.py /tmp/my-new-rehearsal` 可重印示例，按记录检查改前后原件哈希。

所有单行字段均拒绝 Unicode 行、段分隔符。主物象、意群及预算键统一用 NFKC 规范形式并且首尾无空白；普通内部空格和诗行自身的首尾空格保留。手改文件里的重复 JSON 键会给出键名，需合并后再读。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
