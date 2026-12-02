# P06 · MeterWalk · 独立交付审查

任务 20261201-55f5acddbf-P06。审查者 deskqa 与作者独立。用 git archive 从 `4694fb6992e10ad1784048eec902bfcf78a8cd7a` 提取项目树 `81e5e724287707e3da8e0232c3f39b859696203e`，环境为 Linux、CPython 3.12.14。未改动原项目。结论为公开乐谱及手算时值可复现，按乐器筛选的故障隔离需要修订。

## 编辑员操作及独立核算

`python -B -m unittest -v` 通过 8/8。执行 `python meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline`。P2 的第 2 小节显示 6/8、3q、末游标 3q。第一个普通音推进至 1q，随后两个和弦音均从 0 开始，末游标仍为 1q。把整谱用 `--json --timeline --fail-on never` 导出并重新从磁盘解析，结果含 18 个 part-measure，4 项 boundary-short 需复核。

我直接用 zipfile 解包公开乐谱，读取清单定位 score.xml。两部各 9 小节，divisions=2。P1 首小节的 duration=1，即 1/2q，末小节的时值为 3+2，即 5/2q。P2 末小节的两次 backup 各回退 5，声部 1、5、6 都到达 5/2q。这解释了为何末小节不能把三声部时值累加。嵌入编者标记为 MuseScore 4.5.2、作曲者为 Louise Reichardt，包 SHA-256 为 `f092304c0deee87556cd4d1c56635e931b41606fc6e38edb00a7815b75e1744c`。公开谱集与自制错谱的身份在说明书分别列明。[OpenScore 固定版本](https://raw.githubusercontent.com/OpenScore/Lieder/38c5db510224d9facdc4b08d741fc788cfb58ea8/scores/Reichardt%2C_Louise/12_Ges%C3%A4nge/07_Volkslied/lc5001925.mxl)

自制 desk.musicxml 的完整 JSON 重开后有 2 项 error、2 项 info。直接选择 P1 小节 3 得退出 1，终端可见 `measure-over @5/2q v1 child 1`。7.5/2.5 得 3q，标称 3+2/8 得 5/2q，超出 1/2q。截断 XML 为 `<score-partwise>`，返回 2、行 1 列 16，无堆栈。

## 无关乐器会阻断已选乐器

**高，P06 读取与筛选负责人。** 在 desk.musicxml 的 part-list 追加 score-part P2，并在结尾增加下列 part。原来 P1 的数据完全保留。

```xml
<part id="P2"><measure number="1">
  <attributes><divisions>1</divisions>
    <time number="1"><beats>4</beats><beat-type>4</beat-type></time>
  </attributes><note><rest/><duration>4</duration></note>
</measure></part>
```

对这个复本执行 `python meterwalk.py two-parts.musicxml --part P1 --measure 3 --json --timeline`，退出 2、stdout 为空，stderr 指向 P2 的 staff-specific time signature。W3C 将 number 定义为作用范围仅限指定谱表。产品对该语法的能力限制已披露，但此处用户选的是另一部；可操作的 P1 小节 3 报告一并遗失。meterwalk.py 的 main 先审计所有 part 才过滤。建议解析容器和根结构后优先限定目标乐器，保留该乐器内部继承的拍号与 divisions，再按小节输出。验收须得到原 P1 的 1/2q 越界和 exit 1，直接审计 P2 可继续按产品能力报错。[W3C MusicXML 4.0 时间元素](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/time/)

本审查限书写顺序、所列文件和命令行交付。未测渲染后的连线布局、听感或反复展开。

## V3 独立复验及判定

从 `fc6b68aae029084acef3125a3d9943d780fe92a2` 解出树 `fea238ba8bfeddc32af2631514b8c4d096b6acea`，CPython 3.12.14 下 15/15 项测试通过。使用 V1 原始双乐器复现文件和相同参数，选择 P1 小节 3 现在获得 1 份 JSON 小节记录、退出 1、声部 1 第 1 个子元素在 5/2q 处超出。直接选择 P2 仍退出 2，准确指到该部的小节 1 及独立谱表拍号。**原筛选阻断已关闭。**

通过正常入口 `python meterwalk.py fixtures/divisions.musicxml --json --timeline` 导出并重开两小节报告。首小节在 q=0、1、3/2 使用 divisions=2、6、4，依次用 4、6、2 的单位退回 3→3/2→1→0q。和弦在 0q 使用 2，前移在 1q 使用 6。第一小节末游标为 0，第二小节的 12 个时值单位仍按 4 换得 3q。将 divisions-late.musicxml 的两个单位独立改为 5、7，两个声部的音符相应换为 5、7，重新执行同一命令，首声部在 1q 起的音使用稍后 XML 子元素声明的 7，第二声部正确回到 1q，实际小节长 2q。再次读取真实 OpenScore MXL 得 18 个小节和 4 项边界复核，退出 0。所测乐谱顺序、变换及声部隔离通过。复杂回溯声明的拒绝边界依 README 保留。
