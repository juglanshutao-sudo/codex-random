# seed-court · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `1026a0d98116865503475d7db1ff1ca4fdb5f18daeb62fb7d5c93d163c9cee91`。

## 核心实现、实玩与交付

运行 `python -B -m unittest -v`，6/6 通过。检查播种方向、对方仓跳过、落空坑且对侧有子的夺子、额外行动及清盘；搜索用实际行棋方选择 min/max。独立通关时有 2 次北方夺入 4 粒，终局清盘为北 +13，南 2 比北 22，合计仍为 24 粒。

```sh
python -c "print('1\n2\n3\n4\n5\n6\n'*20)" | python -B court.py play --human south --depth 3 --seeds 2 --out /tmp/b-court-two.json
python -B court.py replay /tmp/b-court-two.json
printf '?
0
6
q
' | python -B court.py play --seeds 1 --depth 2 --human both --out /tmp/b-court.json
python -B court.py play --resume /tmp/b-court.json --human none --depth 3
python -B court.py replay /tmp/b-court.json
python -B court.py replay evidence/match.json --at 4 --why
```

另一局从逐走法预计收益页返回，非法坑 0 未落子，南 6 进仓连走后离席并恢复，17 手终局为 6∶6。存档重放复现同一局面和赢家，随附样例可在第 4 手获得合法分支及预测变化。注册规则格式、负载与深度设置都有说明；有公开规则资料链接。

## 可复现文件交付缺陷

在上述一粒游戏已结束后，以尚不存在的目标路径运行：

```sh
python -B court.py play --resume /tmp/b-court.json --out /tmp/b-court-copy.json
test -s /tmp/b-court-copy.json
```

第一条打印 6∶6，再以成功状态退出，第二条返回 1。终局跳过游戏循环，带新路径的保存请求没有落实。建议让终局恢复时也写出新路径，或给出可操作错误，并加入成功路径和不允许路径的 CLI 测试。修正后需实际打开新文件并重放。
