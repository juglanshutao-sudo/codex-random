# 音列采石场 · Row Quarry

[V3 独立复验与冻结版本](REVIEW.md)

把一两个不能改动的音留在原位，再为它们找一条十二音旋律。比如，《Faultline Etude》从 E♭ 出发，第六音固定为 G，第四音到第五音固定为上行九个半音（模十二）。同一配方默认列出八种候选，习作采用第六种。

**先听一遍。** 高频的短槌先叩出原形，低声部稍后从另一方向进入。第二段交换原形与倒影，第三段让高声部倒读开头的旋律。结尾两条线错开三个十六分音符，回到开头的材料。全长 17.32 秒。[试听 WAV](examples/faultline/duet.wav) · [导入 MIDI](examples/faultline/duet.mid) · [逐音坐标](examples/faultline/score.json)

## 选你想听的走向

配方固定了音级，演奏还要选八度。先听两版的前 2.7 秒，高声部前三音相同，末音都是 A。第 6 条收在 A5，第 7 条收在低一个八度的 A4。第 7 条约 2.08 秒发生全句最大的向下跳进，从 D6 落到 F♯5；第 6 条在同一点只下行四个半音。两版采用相同的四段编配、速度与音色。[第 6 条 WAV](examples/faultline/duet.wav) · [第 7 条 WAV](examples/faultline-07/duet.wav) · [第 7 条 MIDI](examples/faultline-07/duet.mid)

| 首段高声部 | MIDI 音域 | 跨度（半音） | 最大跳进（半音） | 转向次数 | 逐音方向 |
|---:|---:|---:|---:|---:|---|
| 1 | 73–88 | 15 | 6 | 5 | ↓↑↑↓↑↑↑↓↓↓↑ |
| 2 | 68–83 | 15 | 6 | 6 | ↓↑↑↓↑↑↓↓↓↑↓ |
| 3 | 65–81 | 16 | 6 | 3 | ↓↓↓↓↑↑↑↑↓↑↑ |
| 4 | 65–81 | 16 | 6 | 3 | ↓↓↓↓↑↑↓↑↑↑↑ |
| 5 | 74–85 | 11 | 6 | 7 | ↑↓↑↓↑↑↓↓↑↑↓ |
| 6 | 74–85 | 11 | 6 | 4 | ↑↑↓↓↑↑↑↓↓↓↑ |
| 7 | 69–86 | 17 | 8 | 5 | ↑↑↓↓↑↑↓↑↓↓↓ |
| 8 | 71–85 | 14 | 6 | 9 | ↑↓↑↓↑↓↑↑↓↑↓ |

第 3、4 条的三个统计数相同，第八个音却分处不同走向，两条方向线可以帮你选。用 compare 查看别的段落或低声部，--json 可取回演奏 MIDI 音号和每一步带方向的半音数。turns 计算十一个相邻走向中的方向变化次数。搜索、比较和导出使用同一组候选编号。

## 做一首自己的习作

需要 Python 3.10 或更新，仅用标准库。在项目目录执行。复制配方后改动其中几项，先搜索，再按候选编号选取一条。输出目录的父目录需已存在，工具会新建指定目录。

```sh
python3 -B quarry.py compare examples/faultline.json
python3 -B quarry.py compare examples/faultline.json --section 3 --part lower --json
python3 -B quarry.py search examples/faultline.json
python3 -B quarry.py compose examples/faultline.json my-take --pick 6
python3 -B quarry.py verify my-take
```

打开 my-take/duet.wav 试听，将 duet.mid 拖入工作站可分别更换上下声部的音色。recipe.json 保存原约束和节拍，search.json 保存同次搜索的候选与停止原因，score.json 逐音列出所在乐段、形态、原行位置、MIDI 音号、起始 tick、时值与力度。重复试写选用新目录。随附的 MIDI 与 WAV 都有 96 个音符。

| 配方字段 | 写法 |
|---|---|
| notes | 从左到右 12 个位置。C=0、C♯=1，直到 B=11。null 表示可变。|
| intervals | 11 条相邻边。第一个数约束第 1→2 音。1 至 11 表示模十二的上行距离。|
| group | none 保留每条行，T 合并移调，TI 加倒影，TR 加逆行，full 同时合并四种形态与移调。|
| limit、budget | 最多交付多少个候选、最多访问多少个合法前缀。默认 8 和 500000。|
| bpm、sections | 每分钟 40–240 拍、1–8 段。每段的 upper/lower 可写 P3、I8、R3、RI8 等 48 种命名形态。|
| rhythm、entry | 各段节奏用十六分音符数循环，如 [2,1,1,3]。低声部倒读节奏循环，并迟 entry 个十六分音符进入。|

编号取 P/I 的起始音、R/RI 的结束音。要试听找到的原行，给 upper 选 P 加上原行的实际首音。第六个候选为 **3 4 10 5 2 7 11 1 0 8 6 9**，相邻距离依次为 **1 6 7 9 5 4 2 11 8 10 3**。第 1 声部前两音是 E♭、E。R3 的首音来自原行最后一个音 A，结尾回到 E♭。演奏音高在两声部各自的两八度范围内就近选取，同一个模音程可能表现为实际上行或下行。

## 两个容易出错的地方

音级和有向音程必须各自全异。回溯各用一个位掩码，并为还没到的位置保留已锁音及已锁音程。十一条间隔的和是 66，故末音必距首音六个半音。exhausted 表示已穷尽，在候选为空时即可证明无解。node_budget 表示尚未搜完，quota 表示已交付指定数量。预算与数量两种提前终止情形都不推断总数。

等价类的字典序键可能违背原配方。求解器只用它判重，保留确实符合模板的行作演奏代表。每个候选的 orbit_size 是它在指定变换群中的完整轨道大小，轨道可包含不符合本模板的其它成员。以 C 为首音完整枚举 3,856 个实例，full 得 1,008 类。920 类有 48 个形态，88 类有 24 个，合计 46,272 条。双声部配方能重复精确还原，与听者喜好和候选排序的关系仍是创作判断。

## 验证与实现

```sh
python3 -B -m unittest -v
python3 -B evidence/v0_probe.py
python3 -B evidence/census.py
python3 -B quarry.py verify examples/faultline
python3 -B quarry.py verify examples/faultline-07
python3 -B evidence/verify_mutations.py
```

solver.py 搜索与归并音列。score.py 生成乐句、标准 MIDI 和 22.05 kHz 立体声 PCM。readback.py 从配方重新运行搜索，核对 search.json 中的所有候选、所选编号和行，并用配方重演整个乐谱的时序与音区。接着从 MIDI 二进制恢复两条轨道、音量、准确时值和速度，再从 WAV 中分离左右声部，在 MIDI 指明的音窗内按过零周期测频。该验证器面向本合成器自己的干声与固定声像，不是通用录音转谱工具。

本作是命令行声音作品，工作入口为离线配方、读谱数据和可播放的乐段。编配、音色与示例配方均为本项目原创，无录音采样。参考文档只用于核对理论与格式。V1 独立审查指出的回读漏洞已修正，V3 终审结果见页首链接。

[参照与差距](evidence/references.md) · [阶段与实测](evidence/stages.md) · [再现用配方](examples/faultline.json)
