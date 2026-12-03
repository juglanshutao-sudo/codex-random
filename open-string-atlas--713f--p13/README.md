# 变格定弦谱台 · Open String Atlas

把同一段小提琴实音交给两套调弦。打开成品，先看《风口的回声》第 4 个事件。两把琴都奏两个 A4。在交叉定弦里，III 弦要按 G4 的常规指法，II 弦仍读 A4。两套弦号、指号、整段换把和能带到排练室的分谱都可查到。[打开原创排练谱](examples/folio/index.html) · [实音试听](examples/folio/tuning-2.wav) · [交叉定弦指法谱](examples/folio/tuning-2-written.musicxml)

## 使用

用浏览器打开成品目录中的 index.html。点击横向音高带中的事件，也可用左右键、Home、End 切换。两张谱签同时给出实音、常规指法书写音、物理弦号和手指。轨迹标记全句的食指参考位置，下面的播放器演示整段实际发声。可分别下载指法谱、实音谱、WAV 和全句路线 JSON。在线代码托管站通常展示 HTML 源码，下载整个成品目录或运行本地服务器即可浏览。

在本项目目录执行以下命令。编谱与读回仅用 Python 3.10 以上标准库。浏览器检查使用 Chromium 和 Python Playwright，属于可选验证工具。

```sh
python3 -B atlas.py examples/crosswind.json --out output
python3 -m http.server 8000 --bind 127.0.0.1 --directory output
```

浏览器打开 http://127.0.0.1:8000/ 。以另一份原创短句测试无解：

```sh
python3 -B atlas.py examples/low-water.json --out low-water
```

重复生成同一输出目录时，程序以隐藏的 SHA-256 文件清单识别上次生成的文件。某个定弦变为不可达时，撤下该方案的旧音频与两份乐谱。遇到手改分谱、目标同名的个人文件或符号链接时会在改动前列出冲突。可另选目录保留两份成品。

## 编写自己的乐句

复制 examples/crosswind.json，填写 2 至 6 个方案。standard 是传统读谱依据的四根空弦，tunings 中的 strings 是实际定弦，两者均按物理弦 IV、III、II、I 排列。写谱按弦分别反推，能处理改变相对音高次序的调弦。音名使用科学音高记号，C4 为中央 C，支持单升、单降和 Unicode 升降号。输出固定采用升号重拼。tempo 为 35–240 拍/分，四分音符计一拍。

```json
{
  "title": "同音的两种读法",
  "tempo": 80,
  "standard": ["G3","D4","A4","E5"],
  "tunings": [
    {"name":"常规","strings":["G3","D4","A4","E5"]},
    {"name":"交叉","strings":["A3","E4","A4","E5"]}
  ],
  "max_stop": 14,
  "max_span": 5,
  "events": [
    {"notes":["A4","A4"],"strings":[2,3],"beats":2},
    {"notes":[],"beats":0.5},
    {"notes":["E4","A4"],"beats":1.5}
  ]
}
```

每个事件容纳 0 至 4 个音，空数组表示休止。支持的拍值是 ¼、½、¾、1、1½、2、3 和 4。事件的 strings 可省略，填入时和音符一一对应，null 留给求解器，整数 1–4 固定物理弦。每句最多 256 个事件。样例第一双音指定先 II 后 III，交叉方案依次写 A4、G4。指号 0 为空弦，1 至 4 为食指到小指。三音和四音滚奏，合成器按物理 IV 至 I 每音延后 25 毫秒。

## 怎么读比较结果

《风口的回声》的四个四拍分句依次呈示回音同音、邻弦双音、上行跳进和滚奏终止。标准调弦全句代价 54、换把总距离 2 半音，28 个音里有 7 个空弦。AEAE 的三项数字分别是 38、1 和 14。比较栏把它们的差值列成 −16、−1、+7。路线代价是明示模型下的整数，用来解释可能的取舍。试听音高相同，音色按所用弦、按音或空弦略有不同。

《桥下的低音》第 1 和第 3 个事件在 AEAE 中不可达。将 IV 降到 G3 可恢复单独的第 3 事件，若第 1 事件仍要求 G3+D4，这两个音争用 IV 弦。改用 GDAE 能恢复整句。诊断逐一重新枚举单项调整，仅列已经使该事件可达的改动；另外列出完整乐句经验证可行的比较方案。尝试范围包括取消局部指定弦、指距增加至 6、最高按音增加至 24，以及在前三类都无结果时让一根空弦上下调整最多 3 半音。

## 求解与输出

每个事件枚举注入式弦分配，要求所有用弦连续、每弦最多发一个音、按音在 0 到 max_stop 半音间。空弦不约束左手距离。非零止音之间的最大半音差不得超过 max_span。以食指参考偏移 a 定义手框，手指 1、2、3、4 各自允许相对 a 的偏移集 {−1,0}、{1,2}、{3,4}、{5,6}。同指仅可横按相邻弦的相同止音高度。食指参考位置是沿弦偏移的半音数，与传统罗马数字把位名称分开显示。

某一和弦的局部代价等于 2 倍按音数，加上非空弦止音跨度，以及有按音时的 |a−2|。事件间移动另计 3|a−前一位置|，起始位置取 2，休止与全空弦允许左手维持或移动。空弦不会自动把手弹回低位。动态规划只按参考位置合并此前候选，因为后续所有转移均只取决于该量。固定枚举次序解决成本相同的路径。换把以累计半音度量。模型没有臂长、毫秒级移动速度、弓法与不同演奏者舒适度数据。

routes.json 保存逐事件候选数、音高 MIDI 值、弦号、指号、偏移和代价。每个有解方案输出两份 MusicXML 4.0，保留逐音 technical/string 与 fingering。写谱 MIDI = 该弦传统空弦 + (实音 − 该弦当前空弦)。任一分谱重加调弦差即可还原。四拍分句边界兼容时组成 4/4 小节，其他节奏导出自由拍。指法谱在常规播放软件中会按写出的音响，排练时听配套 WAV 或打开实音谱。WAV 为单声道 16 kHz、16 位 PCM，使用合成弦音。未经过真人小提琴演奏验证。

## 复现与审查

```sh
python3 -B studies/v0.py
python3 -B studies/compare.py
python3 -B studies/readback.py examples/crosswind.json examples/folio
python3 -B studies/rebuild.py
python3 -B studies/constraints.py
python3 -B studies/browser.py .
```

[三项参照、需求与差距](studies/research.md) · [四种界面结构及 V0 预案](studies/design.md) · [阶段和独立反馈](ITERATIONS.md) · [桌面实机](evidence/desktop.png) · [手机实机](evidence/mobile.png)

项目路径 open-string-atlas--713f--p13，负责人 /root/p13。批次 20261202-713f199d，类别 D。

[独立终验](../_lab/batches/20261202-713f199d/reviews/P13/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
