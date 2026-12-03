# Choice Bank Press

把 Moodle GIFT 的单选、多选和判断题编译成 QTI 3 题库 ZIP。教学设计师可以随包交付一张逐选项校对表，也可以检查每种合法作答能得到多少分、会触发哪些反馈。

**先看成品。** [四题题库 ZIP](examples/field-notes.zip) · [GIFT 原稿](examples/field-notes.gift) · [迁移校对表](examples/review.csv) · [27 种作答的评分和反馈](evidence/responses.csv)

## 转换一套题

Python 3.10 或更新版本即可。下列命令在本项目目录执行。

```bash
python press.py convert examples/field-notes.gift -o bank.zip
python press.py review examples/field-notes.gift bank.zip -o review.csv
python press.py review examples/field-notes.gift bank.zip --responses -o scores.csv
```

第一步把每道题写成独立 XML，并在 ZIP 根目录的 `imsmanifest.xml` 登记资源。第二、三步重新打开交付的 ZIP，逐题比较题干、选项、标准答案、评分和反馈。通过后才会写入 CSV。重复题名保留，按源文件顺序分配独立 ID。题目插入或移动后须重新生成整套题库与校对表。

校对还会比较允许的作答集合。空答为零分，单选和判断题允许选 0 或 1 项，多选允许选 0 至全部选项。QTI 默认最小值为 0、默认最大值为 1；显式最大值 0 表示可选全部。对四项多选，将最大值改为 4 仍等价；若设最小值为 2，包将无法提交单项部分分答案，校对会指明题号与两边的范围，保留之前的 CSV。

校对表示例中的第一题有一个 50% 部分正确项和一个 −25% 罚分项。第二题是多选，选中两个保护动作再加选一个 −25% 的动作，得 0.75 分。CSV 使用 1 表示满分，保留源行号、条目标识和包内文件路径。阅卷用表包含答案，供教学设计人员使用。

## 输入约定

| GIFT 内容 | 本工具的处理 |
| --- | --- |
| UTF-8、可选 BOM、独占一行的 `//` 注释、空行分题、可选 `::题名::` | 保留顺序和行号。含换行的纯文本写成 QTI 换行元素 |
| `{=正确 ~错误 ~%50%部分正确}` | 单选，须有一个满分项。按选中项计分，允许负分 |
| `{~%50%甲 ~%50%乙 ~%-100%丙}` | 多选，正分恰好合计 100%。勾选项分数相加，限于 0 至 1；最多 12 项，可复核全部 4096 种作答 |
| `{TRUE}`、`{F#答错反馈#答对反馈}` | True / False 单选。判定对错后将两条反馈关联到相应选项 |
| 选项后的 `#反馈`、结尾的 `####通用反馈` | 提交非空答案后触发选中项反馈和通用反馈。空答得零分 |
| `\{`、`\}`、`\=`、`\~`、`\#`、`\:`、`\\`、`\n` | 按字面保留特殊字符，`\n` 表示换行 |
| 默认正文、`[plain]`、`[moodle]`、`[html]` | 支持文本内容。纯 HTML 字符数据会折叠普通空白、解码实体。带实际标签的 HTML、Markdown、嵌入文件需要另行处理；要显示字面标签可使用 `[plain]` |

百分比范围为 −100 到 100，最多七位小数。该配置覆盖得分清楚的选择题子集。分类指令、描述、简答、数值、匹配、论述及题后还有正文的填空式写法会报告源行、列及原因。每次转换遇到首处错误就退出，旧成品仍可使用；修正后重跑同一命令。可比较[含数值题的失败样例](examples/repair.gift)与[改写后的样例](examples/repaired.gift)。

## 验证

```bash
python -m unittest discover -s tests -v
```

测试含手算分数表、重复题名、转义、负分、反馈、损坏评分规则、错误修复与可复现导出。回读器面向本工具输出的 QTI 响应处理结构。另有两项独立核对可运行。

```bash
# 官方 Moodle 4.5 实际题库夹具；脚本先核对 SHA-256
curl -fsSL https://raw.githubusercontent.com/moodle/moodle/MOODLE_405_STABLE/question/format/gift/tests/fixtures/questions.gift.txt -o /tmp/moodle-questions.gift.txt
python tools/upstream_check.py /tmp/moodle-questions.gift.txt

# 官方 QTI 3.0.1 item schema，首次获取约 18 MiB；之后可离线复用缓存
python -m pip install 'lxml>=5,<7'
python tools/schema_check.py --cache /tmp/press-qti-schemas --fetch examples/field-notes.zip
python tools/schema_check.py --cache /tmp/press-qti-schemas examples/field-notes.zip
```

## 用真实播放器验收

将题包和逐作答 CSV 交给独立的 CitoLab QTI Components 9.6.2。小工具逐个打开包内题目，在 Chromium 中点击参考选择，调用播放器的提交处理，再读取实际 RESPONSE、SCORE 和打开的反馈框文字。它也记录播放器是否允许提交该选择。浏览器请求直接从内存中的题包和校验过的模块应答，可离线重跑。

```bash
python -m pip install 'playwright>=1.50,<2'
python -m playwright install chromium
python tools/player_check.py examples/field-notes.zip evidence/responses.csv --cache /tmp/press-player --fetch -o player.json
```

播放器的 SCORE 使用绝对误差 ≤ 10⁻¹³ 比较。输入百分比最多七位小数，因此最小评分步长是 10⁻⁹ 分，等于容差的 10000 倍。报告保留原始分数、期望分数和误差；作答有效性、选择和反馈仍须逐项匹配。例如浏览器计算 0.1 + 0.2 得到 0.30000000000000004，可以通过。若选项实际多计 0.000000001 分，检查会报错。[十进制真实题例](examples/decimal.gift) · [浏览器正负对照及复跑步骤](evidence/score-comparison.md)

已有 Chromium 时可追加 `--chromium /usr/bin/chromium`。首次运行核对 npm 发布包的 SHA-512，并缓存 903272 字节的 JS 模块。以后省略 `--fetch`。脚本读取 ZIP 清单，测试由输入 CSV 指定的作答，逐例保存结果；出现差异时返回 1。要复验自己的完整题库，先运行上面的 `review --responses` 生成全组合作答表。

在 Chromium 156.0.8078.79 中，原创题库的 27 种作答全部匹配；官方 Moodle 夹具的四题另有 26 种作答全部匹配。把第二题的最小选择数改成 2，播放器将空答及四种单项作答判为无效，产生五个差异。此次测试覆盖包内每个题目的呈现、交互、处理和反馈；商业 LMS 的整库导入仍待实测。[逐例实测](evidence/player.json) · [Moodle 实测](evidence/player-moodle.json) · [负对照](evidence/player-control.json)

复验官方题时，先将上游样例下载到前述位置，再运行以下命令。中间文件保存在本机临时目录。

```bash
python tools/upstream_check.py /tmp/moodle-questions.gift.txt --write-supported /tmp/supported.gift
python press.py convert /tmp/supported.gift -o /tmp/moodle.zip
python press.py review /tmp/supported.gift /tmp/moodle.zip --responses -o /tmp/moodle.csv
python tools/player_check.py /tmp/moodle.zip /tmp/moodle.csv --cache /tmp/press-player -o /tmp/moodle-player.json
```

[调研与样本说明](evidence/references.md) · [阶段记录](evidence/stages.md) · [V1 运行输出](evidence/v1.txt) · [V2 回归](evidence/v2.txt) · [V1 独立评审](reviews/product.md) · [V3 独立终验](reviews/final-product.md)

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
