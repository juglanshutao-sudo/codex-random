# 墙角那一格 · Corner Sight

关卡视线断言的离线检查器。用 `.` 铺地、`#` 画墙，指定两格中心和两套预期。运行后可以定位第一组挡墙，或逐次查看经过哪一条格边、哪一个顶点。需要 Python 3.9+，使用标准库。

![同一观察点，六个目标格随擦角规则改变](examples/corner-difference.png)

## 找出受擦角规则影响的所有格

从示例的 (0,0) 观察，42 个地板格里有 9 个始终可见、27 个始终受阻，另有 6 个只在擦角通行时可见。橙色菱形标出这六格。图上的编号对应右栏的目标坐标、闭墙首挡参数和同刻墙格。同一对墙角挡住 (2,2)、(3,3)、(4,4)、(5,5) 时，交点相同，参数随目标距离而变。[差异图](examples/corner-difference.svg) · [逐格 JSON](examples/corner-difference.json)

```sh
python3 sight.py compare examples/gallery.json --from 0 0
python3 check_field.py examples/corner-difference.json
python3 sight.py compare examples/quiet-room.json --from 3 2
```

`compare` 只需要场景的 `grid`，坐标必须位于地板。不加导出参数时，终端列出全部差异格及其首挡。选择 `--json NEW.json` 或 `--svg NEW.svg` 保存。SVG 在地图上标出全部变化目标，旁栏列前六项；JSON 的 `rows` 用 `+`、`!`、`.`、`#` 分别编码均可见、仅开方格可见、均受阻、墙，`differences` 给出所有变化格的首挡证据。所有地板计数均包含观察格。独立检查器从 JSON 内嵌地图出发，逐目标、双向、两种方格规则进行有理数矩形裁剪，同时检查差异列表的参数和全部首挡墙。完全封边的房间有 15 格均可见，差异为 0。[零差异图](examples/quiet-room.svg)

## 运行一张图

在本目录执行下列命令。临时目录每次新建，输出文件已存在时命令会报错。

```sh
out=$(mktemp -d)
python3 sight.py run examples/gallery.json --report "$out/witness.json"
python3 sight.py replay "$out/witness.json" --query twin-corner --policy closed --step 2 --svg "$out/closed.svg"
python3 sight.py replay "$out/witness.json" --query twin-corner --policy open --step 2 --svg "$out/open.svg"
```

在浏览器或 SVG 阅读器打开导出的图。坐标轴的原点在左上，右为正 x，下为正 y。浅绿色表示从观察格按当前策略可见的全部地板。斜线标出首挡集合，圆环定位当前事件。示例的第 2 个索引对应格角 `P=(2,2)`、`t=1/2`。线同时碰到 `(1,2)`、`(2,1)` 两墙，随后进入地板 `(2,2)`。打开两份图能看到角后视野随规则改变。[闭方格](examples/twin-closed.svg) · [开方格](examples/twin-open.svg)

省略 `--step` 时定位首挡。全程可见时定位最后一次入格。逐步探查可传 `--step 0` 至最后的有效索引。报告内嵌地图、断言、全部事件与两种结果，单独复制后可以复开。回放会先复算内嵌场景并核对整份见证。[可回放报告](examples/witness.json)

## 改一格做回归

复制样例，然后把第 5 行（索引 4）从 `........` 改成 `....#...`，封住单格窗口。继续使用原来的断言。

```sh
out=$(mktemp -d)
cp examples/gallery.json "$out/edited.json"
# 用文本编辑器修改 "$out/edited.json" 的地图行，然后运行
python3 sight.py run "$out/edited.json" --report "$out/edited-witness.json"
python3 sight.py replay "$out/edited-witness.json" --query window --policy open
```

原图 12 条策略断言全部成立。封窗后 2 条失败，均属于 `window`，首挡都是 `t=1/2 (4,4)`。地图中的 `single-corner` 只碰一面墙的顶点，两策略给出不同判定。`partition` 从左向右穿过隔墙，两策略都指向 `(4,3)`。示例还包含负方向斜线、零长度查询和同刻双挡。[地图与断言](examples/gallery.json)

退出码 `0` 表示全部断言成立或回放成功，`1` 表示有视线预期失败，`2` 表示输入、参数、报告或文件错误。即使返回 `1` 也会保存请求的见证，可直接给关卡 CI 使用。单次回放、SVG 图面和无障碍描述同时给出实际可见性、设计预期、通过或失败、判定原因。本刻挡墙描述当前步，全段首挡描述整条线。[封窗后失败的回放](examples/sealed-window.svg)重名查询、畸形行、非法格子、越界或墙上端点都给出定位。

## 格式与几何约定

```json
{
  "grid": [".#", ".."],
  "queries": [
    {"id":"corner", "from":[0,0], "to":[1,1], "expect":{"open":true, "closed":false}}
  ]
}
```

地图是等宽非空 ASCII 行。端点必须是地图内的地板，坐标从 0 起算。每条查询要求唯一可打印的名称和两套布尔预期。每格占单位方形，中心在 `(x+1/2, y+1/2)`。路径是 `P(t)=A+t(B−A)`，其中 `0≤t≤1`。

| 报告字段 | 含义 |
|---|---|
| `events[].t, point` | 新格首次接触的参数和绝对点坐标，分数均已约分，以字符串保存 |
| `entered` | 此后路径在该格内部，初始事件是观察格 |
| `grazed` | 只在这个顶点接触的旁格。角点同时给出两格 |
| `blockers.open / closed` | 该事件按指定规则挡住视线的全部墙格 |
| `outcomes.*.first` | 最早遮挡事件及其全部墙格，可见时为 `null` |
| `visible, expected, passed` | 判定、设计者预期及比较结果 |

`open` 仅把进入墙格内部算作遮挡。`closed` 也计入顶点接触。穿入开方格墙的首挡参数记录其内部相交区间的下确界，便于与闭方格在同一边界位置比较。同刻墙格按 `(x,y)` 排序，集合内部没有先后。起终点相同时只发一个 `t=0` 事件。所有方向沿相同规则运行。可见性对称，反向观察的第一面墙可能改变。

快速遍历比较 `(2ix+1)·|dy|` 和 `(2iy+1)·|dx|`，相等时同时跨过两条格边，记录两个旁格。单对遍历的工作量随 `|dx|+|dy|` 线性增长。整图视野用最大公约数合并与观察点共线同向的目标，向最远目标遍历一次，同时更新两套约定。遇到进入式墙格即停止该方向，最坏工作量仍随射线总长度增长。SVG 绘制阶段把有理坐标转成显示像素，JSON 保留精确值。

## 验证和样本

```sh
python3 verify.py
python3 check_cli.py
python3 check_scale.py
python3 sight.py run examples/libtcod-gallery.json
```

- 先验假设是两策略只在仅触墙角时发生可见性分歧。独立基线用分数裁剪每一面墙的两个坐标区间，两轴交集为单点时只算闭墙。实验变量是墙层、观察格与目标格的有序组合及开闭策略。失败标准包括事件参数、进入/擦角格、首挡墙集合、可见性或变换后见证的任一处不一致。
- 3×3 全部 512 种墙层共 11,520 组有序地板点对，得到 23,040 个策略结果，裁剪分歧 0。端点互换检查 23,040 次，八个旋转/反射变换的首挡见证检查 184,320 次。1,776 组点对的两种策略判定不同，784 个策略结果出现并列首挡。另对各轴有符号位移 −8…8 的 289 条线核对所有进入与擦角事件。[穷举输出](evidence/v0-exhaustive.json)
- 27 次公共 CLI 调用复核退出码、逐步见证、封窗后预期相反的正负两例、文件防覆盖、报告篡改、坏输入和外部样本。重生成的两个 SVG、内嵌报告与随附版本一致。[逐次命令与原始输出](evidence/v2-cli.json)
- 整图归并遍历与独立双向裁剪覆盖 3×3 全部 2,304 个合法观察场景。另测 16×12 无墙房、7×5 有墙房、真实 46×20 地图和 128×96 四柱图。四柱图有 12,284 个地板格、95 个策略差异目标，校验 49,136 个方向/策略组合。[规模与计时实测](evidence/v3-field.json)
- 外部实物样本取自 libtcod 1.24.0 的 46×20 视野演示图。保留全部墙，空格和透明窗口映射为地板，仅投影视觉属性。窗口 `(35,13)` 允许跨层视线，柱子 `(29,8)` 能造成直穿遮挡或策略分歧。6 条断言的预期按这三个可直接检查的位置填写。原 C 样例声明为公有领域。[随附场景](examples/libtcod-gallery.json) · [上游源文件](https://github.com/libtcod/libtcod/blob/1.24.0/samples/samples_c.c#L479-L500)

## 需求观察与参照

2026-12-03 通过 HTTPS GET 查阅以下文章原文。三篇均有可直接观察的设计取舍。由这些材料推断，关卡作者需要可写入回归套件的角点约定与可复开的失败位置。本项目未收集关卡团队的使用访谈。

| 参照 | 原文中查看的内容 | 本项目可检验的差异 |
|---|---|---|
| [Amit Patel：Line drawing on a grid](https://www.redblobgames.com/grids/line-drawing/) | Grid walking、Supercover lines、Line of sight 对比过角时横纵两步和对角步 | 单一事件可同时记录进入格与两侧擦角格。运行 `twin-corner` 查看并列首挡 |
| [Adam Milazzo：Roguelike Vision Algorithms](https://www.adammil.net/blog/v125_Roguelike_Vision_Algorithms.html) | Corner peeking、Narrow spaces、Pillars 章节列出可视效果，对称性被列为性质 | 单格柱在 `diagonal-edge` 只擦角，在 `pillar-row` 穿入墙内。复跑可比较两种期望 |
| [Albert Ford：Symmetric Shadowcasting](https://www.albertford.com/shadowcasting/) | Symmetry 与 How it works 解释地板中心和菱形墙模型 | 本项目采用正方形墙，穷举核对地板双向可见，裁剪基线独立处理正方形接触 |

## 阶段与许可

[V0–V3 阶段记录](evidence/stages.md) 记载研究基线、体验核查和当前边界。原创程序、文档与示例按 [MIT](LICENSE) 提供，外部地图另见 [来源和版本](SOURCES.md)。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
