# Palette Tide · 归航灯

![《归航灯》：渡船驶入晚霞里的海港。水面、夕阳倒影与引航灯按三个独立节奏循环。](evidence/harbor/loop.gif)

在一张索引色 PNG 上，让凉色潮纹、橙色反光和塔灯各自改变方向和速度。画面的每个像素一直保存相同的索引；修改的是「这个索引在这一刻显示什么颜色」。原创场景《归航灯》含 50 色，360 × 202 像素，预设循环 24 刻、1.92 秒。画师可修改 JSON 或使用命令另存版本，直接将无损逐帧 PNG 送入合成软件、将 GIF 发给合作者查看。 [原创底图](examples/harbor.png) · [可重开工程](examples/harbor.json) · [24 帧 PNG](evidence/harbor/frames/) · [周期清单](evidence/harbor/cycle.json)

## 调一版缓潮，再重开

在本目录运行。需要 Python 3.10+ 与 Pillow；实测 Python 3.12.14 / Pillow 13.0.0。首次安装可执行 `python -m pip install -r requirements.txt`。输出使用新文件名或新目录。

```sh
python tide.py show examples/harbor.json
python tide.py frame examples/harbor.json sunset.png 5
python tide.py band examples/harbor.json slow-tide.json 潮纹 --step -2 --every 3 --phase -1
python tide.py show slow-tide.json
python tide.py export slow-tide.json take01
```

打开 `sunset.png` 检查第 5 刻的构图。缓潮版让水纹每 3 刻反向跨过两个槽位，并提前一个颜色槽，与倒影和灯火重新对齐。重开该版可看到三个分周期均为 12；打开 `take01/loop.gif` 预览时长 0.96 秒，`frames/0000.png` 至 `0011.png` 和 GIF 帧一一对应。色带名相同即编辑已有条目；工程另存到别的目录时会更新 PNG 的相对路径。分发工程时将引用的源图一同提供。

## 把工程移交给合作者

发送单张 GIF 可供观看；若对方需要继续改色带，运行 pack，然后将生成的整个目录交给对方。包内的 score.json 固定引用同目录 source.png，收件人可以把文件夹移动或改名，再检查接收内容。源图已从不透明索引与色表重新编码，作者备注、ICC 及其他 PNG 附加数据不随包传递。

```sh
python tide.py pack slow-tide.json harbor-delivery
python tide.py check harbor-delivery
python tide.py frame harbor-delivery/score.json recipient-preview.png 5
python tide.py band harbor-delivery/score.json recipient-version.json 引航灯 --phase 1
python tide.py pack recipient-version.json harbor-delivery-2
```

check 独立核对工程与源图文件、色表和索引矩阵的 SHA-256、尺寸与周期。纯重压缩可改变文件摘要；调换两个颜色会额外报告 palette_sha256；改一个像素索引会额外报告 index_sha256。这些记录用于对照双方认可的移交清单，清单本身未签名。接手者可以用普通命令继续创作并为下一版生成新的清单。 [可搬移的完整示例](evidence/handoff/) · [核对输出](evidence/v3-handoff.txt)

## 从自己的索引画开始

```sh
python tide.py new examples/harbor.png blank.json --title 港口灯光 --tick-cs 8
python tide.py band blank.json lights.json 灯 --first 46 --last 49 --step 1 --every 3 --phase 2
python tide.py export lights.json lights-take
```

输入为单张不透明索引 PNG，所有像素索引须存在于内置调色板。第一和最后索引均计入范围，编号从 0 开始。每条带至少含两色且不能与其他带重合。在文本编辑器打开工程可改名、删除某一带或调整全局 `tick_cs`（每刻的厘秒数）。空色带列表输出一个静态刻。若在画图软件重新排序色表，请同步修改各带的索引。当前交付以无 ICC 工作流的 RGB 色表值为准。

|字段|含义|
|---|---|
|`first / last`|色表带两端。带外颜色保持源图数值。|
|`step`|每次移动的槽数。正数把原颜色送往较大索引，负数送往较小索引，0 在指定相位停住。|
|`every`|两次移动之间的整数刻数。|
|`phase`|第 0 刻相对源图的颜色位移，单位为槽位。允许负数。|

第 t 刻移动量为 `phase + step × floor(t/every)`。长度 n 的色带经过 `n/gcd(n,abs(step))` 次移动复位；若每次移动等于整圈，则分周期记 1 刻，否则分周期为移动次数乘以 every。各带分周期的最小公倍数给出全部**索引槽排列**的重复周期，重复颜色或画面未使用的槽可能令视觉重复更早。末帧接回第 0 帧，文件中没有多附一帧端点。可用 frame 单独查看任意正负整数刻。

## 交付与核验

```sh
python verify.py
python evidence/v0/probe.py
ffprobe -v error -count_frames -show_entries stream=width,height,nb_read_frames,duration evidence/harbor/loop.gif
```

V0 的双带探查发现 Pillow 会把 12 刻合为 6 个延时更长的 GIF 图像块。V1 只编码一次全帧 LZW 索引数据，然后为每刻写入对应的局部色表和显示时长。即使两刻外观一致，交付帧号仍可直接对应时间轴。FFprobe 独立读得 24 帧、1.920000 秒。自验通过公开命令从空白建谱、更改方向/步幅/相位、重新打开项目，并用独立的原表项到目标槽映射逐帧检查 PNG 像素索引、色表、GIF 的 RGB 与时长。同时检查暂停、重色、重叠区间、已有输出和超长周期。 [V0 实测](evidence/v0/output.txt) · [V1 核验](evidence/verification.txt)

单图上限 400 万像素。GIF 宽、高各自最多 65535 像素，任一轴超过此值仍可用 frame 获取单张 PNG。完整导出上限 4096 刻和 1.8 亿像素·刻；show 仍可查看更长周期，frame 可单独渲染所需刻。GIF 的基础时钟为 10ms；某些播放器会拉长很短的逐帧延迟。当前样例使用 80ms/刻。 [参照、立项取舍和素材来源](docs/choices.md) · [可复画的原图脚本](examples/paint.py)

批次 20261201-e9485e，负责人 P12。V1 独立评审指出两处输入边界。V2 已修正，V3 加入可搬移工程与内容核对。 [初审与后续复验](docs/reviews/p02.md) · [逐阶段变更与验证](docs/iterations.md)
