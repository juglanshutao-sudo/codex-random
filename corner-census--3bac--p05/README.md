# Corner Census · 口袋魔方角块核验器

输入六个面的贴纸，检查一个 2×2×2 魔方能否从指定配色的复原态经转面得到。可达时列出八个角块的位置、朝向和重建贴纸。不可达时给出可以回到原始记录核对的证据，例如 URF 三张贴纸的地址、重复角块的两个位置，或八个扭转值的模三余数。适用于制作谜题题面、核对手工录入和回放操作序列。

## 运行

在本目录运行，使用 Python 3.8 或更高版本的标准库。开发及验证环境为 CPython 3.12.14。

```sh
python3 -B census.py inspect examples/solved.txt
python3 -B census.py turn "R U2 F' L"
python3 -B census.py turn "R U2 F' L" --format facelets > my-scramble.txt
python3 -B census.py turn "R U2 F' L" --from my-scramble.txt --undo --format facelets
python3 -B census.py inspect examples/rolled-up-scan.txt --check-scan --format json
python3 -B -m unittest -v
```

第三条命令导出的内容应为 `BUDRBLDRFDLFBLUBLRFUFDUR`，第四条恢复到 `UUUURRRRFFFFDDDDLLLLBBBB`。第五条示范一次有意的失败，退出码为 1，并在 JSON 中给出 U 面照片顺时针转 270° 的候选修正。[实际回放输出](evidence/replay.txt) · [照片诊断输出](evidence/rolled-scan.json)

### 怎么拍六个面

先按复原配色确定六个字母，U/D、R/L、F/B 各为一对相对面。把每种贴纸颜色都换成其**复原时**所在面的字母。始终从外侧正视当前面，每面依次录入左上、右上、左下、右下。表中“照片上方”是该照片上边紧邻的另一个面，右方同理。B 面也从外侧看。

| 输入顺序 | U | R | F | D | L | B |
|---|---|---|---|---|---|---|
| 照片上方 | B | U | U | F | U | U |
| 照片右方 | R | B | R | R | F | L |

六组按 `U R F D L B` 顺序拼成 24 个大写字母，可加空格或换行。例如刚对复原态做一次 F 转面，应录得 `UULL URUR FFFF RRDD LDLD BBBB`。该例能检验录入时 L、R 两面的左右方向。地址 `R1` 到 `R4` 就是 R 面的四个格子，按上述顺序从 1 开始计数。

### 命令与返回值

| 操作 | 行为 |
|---|---|
| `inspect [FILE]` | 检查输入，省略文件名或传 `-` 时从标准输入读取 |
| `inspect FILE --check-scan` | 对不合法、长度和字母正确的记录，试验每个面单独旋转 90°、180°、270° 后的可达性，列出所有生效的候选。方向相对于原始照片，输入文件始终保留 |
| `turn SEQUENCE [--from FILE]` | 由复原态或导入态顺次执行动作。可用 `--from -` 读取标准输入 |
| `turn SEQUENCE --undo` | 逆序并反转每一步；从已导出的终态执行即可恢复起点 |
| `--format text/json/facelets` | 两个命令均支持。facelets 成功时产生可直接重读的单行输出。JSON 在成功或输入错误时输出结构化数据到标准输出 |

从被转动面的外侧看，`U R F D L B` 代表顺时针 90°，`'` 或 `′` 表示反向，`2` 表示 180°。紧凑记法 `RF2U'` 和空格分隔记法均可，空序列保持初态。命令解析六个外层面的转动。括号、整块旋转和宏需要先展开成支持的记法。单引号请放在 shell 的双引号内。

退出码 0 表示可达并完成操作，1 表示贴纸记录无效，2 表示记法、命令或文件读取错误。文本和 facelets 模式的诊断写到标准错误。判定为无效的原始记录即使附有修正建议仍返回 1。

## 为什么奇排列可以通过

角位顺序为 URF、UFL、ULB、UBR、DFR、DLF、DBL、DRB。每个名称同时规定读取三张贴纸的循环顺序。例如在 URF 位依次读 U4、R1、F2。在三元组中，角块自身的 U 或 D 色出现在第 0、1、2 项，扭转值就分别是 0、1、2。允许循环置换，镜像排列会改变手性。

八个角块必须各出现一次，八个扭转值的和必须是 3 的倍数；这两项与合法的角块手性共同给出本模型的充要条件。2×2×2 没有棱块可与角块配对约束奇偶性。一次 U 就是一个奇排列。更强的实例是两块对换、所有扭转仍为零，下面的序列可从复原态生成 [odd-swap.txt](examples/odd-swap.txt)。

```sh
python3 -B census.py turn "U' R U R' U' R' F R2 U' R' U' R U R' F' U" --format facelets
python3 -B census.py inspect examples/odd-swap.txt
python3 -B census.py inspect examples/single-twist.txt
python3 -B census.py inspect examples/duplicate-pieces.txt
```

定向参照系系于六个面在空间中的位置。实体二阶没有可见的中心。固定坐标后有 8! × 3⁷ = 88,179,840 个可达记录；把整体的 24 种持握朝向视为同一个局面，才得到常用的 3,674,160。本工具保留原始持握朝向。它能撤销已知序列；任意输入态的最短解、自动识别照片颜色、异形角及带图案贴纸不在本模型内。

## 实现与证据

- [角块模型](corners.py)保存每个转面的来源位置与扭转增量。解码依次检验颜色计数、角块颜色组合、手性、清单与扭转和。
- [贴纸几何模型](sticker_oracle.py)给每个贴纸一个空间位置和面法向，绕指定面的外法向旋转所在层。它独立构造全部贴纸置换，不读取角块映射表。回放时每个 90° 子步均比较两种模型的 24 张贴纸。
- [检查用例](test_census.py)包括已发表的 F 转面、固定一角时的浅层距离计数、任意合法起点的逆转、畸形输入、重复角块，以及一对角块的构造性对换。[实验与阶段记录](evidence/ITERATIONS.md)
- [来源、工作流与参照差距](REFERENCES.md)记录查阅材料和适用边界。本项目原始代码、合成样本与实验记录采用 [MIT 许可证](LICENSE)。使用工具为 Python、unittest、shell 和网页文献检索。项目负责人为本批 P05；独立审查由批次协调者维护。
