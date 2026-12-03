# 四孔练习簿 · Pendant Phrasebook

先打开 [《芦间散步》教师卡](demo/teacher.pdf)。用手在第一行数「一、和、二、和」，在第二拍中间换指，第四拍收声。播放[排练录音](demo/rehearsal.wav)，数完四声预备拍再吹。第三小节第一格的 TIE IN 接住上一小节最后一个音。最后拿[遮名学生卡](demo/recall.pdf)，根据指孔填回音名，跟教师卡对答案。纸张为 A4，按原尺寸打印即可。

## 编写自己的练习

Python 3.10+，以下在本目录运行。现成的两份 PDF 和 WAV 离线可用。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp examples/reed-walk.json lesson.json
python -B phrasebook.py check lesson.json
python -B phrasebook.py build lesson.json lesson-v1
```

用文本编辑器打开 `lesson-v1/source.json`，另存为 `slower.json`，把 `tempo` 从 96 改为 72，再运行 `python -B phrasebook.py build slower.json lesson-v2`。每版都有完整原谱、指法表和所选移调，随时可以重开或退回旧版。若编辑后希望重选调位，删除源中的 `shift` 字段或使用 `--shift -2` 指定可行值。任何输出目录都须用新名字。

| 文件 | 用法 |
| --- | --- |
| [原始四小节](examples/reed-walk.json) | 自编半孔、休止、切分和跨小节延音练习。 |
| [可重开源稿](demo/source.json) | 保留移调前的音高、完整指法表、速度、拍号和所选位移。 |
| [移调证明](demo/proof.json) | 查看全部可行位移和逐音对应。 |
| [传统轮唱完整旋律](examples/frere-jacques.json) | 用 `check` 试一次不可行的编排。退出码 2 和[区间证明](evidence/folk-range.json)指出其音域比四孔表宽。 |
| [项目记录](DESIGN.md) | 课堂情境、参照比较、设计取舍和实际验证。 |

## 读写谱面

`beats_per_bar` 取 2、3、4，单位拍为四分音符。每个 `bars` 元素是一整小节。长度以八分音符为 1，范围 1–8。例如四拍小节 `D4/2 Eb4/1 E4/1 G4/2 R/2` 对应一拍、半拍、半拍、一拍、一拍休止。前缀 `~` 把音符接到紧邻的同音上，允许跨小节，只起音一次。普通连续同音各自起音。每小节必须装满，支持 1–64 小节；限制来自为课堂纸卡选定的规模和八分音符精度。

指孔顺序跟图上两排一致：上排左中指、右中指，下排左食指、右食指。读图方向固定由左到右。`x` 全闭、`o` 全开、`h` 半闭（图中右半实心）。默认表按 C4–C5 的英式四孔挂坠陶笛编配和发声，包含 13 个半音。可以写大调、小调和临时变化音，软件只按源谱音程移动。若手中是 D 调或实际最低音为 C5，请按实响音名填写对应整张表，并核对制造商指法；个别型号的半孔与替代指法不同。只有表内登记的音可以使用，初学班可删去半孔音。每个音高只配置一种指法。

程序将所有音同时上下移若干半音。最低可移量为「指法表最低音 − 旋律最低音」，最高可移量为「指法表最高音 − 旋律最高音」。两端之间每个整数逐个试，缺少任何一个音，就在证明中列出对应原音。上下界倒置即音域冲突。有多个合法答案时优先保留原调、其次取绝对值最小的半音偏移，同距取下行。休止、节奏、延音都保留。试听左声道是合成旋律，右声道是重拍较高的节拍器，单独监听任一声道即可分练。立体声合并后仍能听到两轨。

## 验证与实现

```sh
python -B evidence/v0_probe.py
python -B verify.py
```

验证 PDF 还需 Poppler 的 `pdfinfo`、`pdftotext`；日常导出只需 ReportLab 和 Python 标准库。四个端到端测试覆盖编辑重开、失败恢复、整份位移证明、两页纸卡和 PCM 实际采样。原始结果在 [V0](evidence/v0-raw.txt) 和 [V1](evidence/v1-check.txt)。[教师打印预览](evidence/teacher.png)与[学生打印预览](evidence/recall.png)来自导出 PDF 的光栅化。

[谱面与求解](model.py) · [纸卡排印](engrave.py) · [声音生成](rehearsal.py) · [编译入口](phrasebook.py) · [端到端校验](verify.py)。源码与自编练习采用 [MIT](LICENSE)。ReportLab 使用 BSD 许可，PDF 拉丁字体取自该包的 Bitstream Vera，随附[字体许可](VERA-LICENSE.txt)。课堂教学资料仅作查阅。传统曲《Frère Jacques》由本项目按熟悉的旋律重录为单声部，未复制外部编排或曲集排版。
