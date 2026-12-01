# 三影铸形 · Shadow Foundry

把正视、右视、俯视三张方格剪影合成一座体素雕塑。你可以在文本编辑器里画图，得到能投出这些影子的最大造型。如果某一笔无法成立，校样用红叉指出位置，诊断报告说明另外两张图允许的深度。

![原作《潮门》的 OBJ 实际导入 Blender 后渲染的正交斜视图](docs/tide-gate.png)

原作《潮门》有两座渐升的阶台，后端由一道横梁接合。绕到右侧可以看见阶梯，从上面看则是一条开口向前的叉形平面。[三向校样](examples/tide-gate/proof.svg) · [下载 OBJ](examples/tide-gate/hull.obj) · [有矛盾的校样](examples/marked-plan/proof.svg)

## 做一次雕刻

在本目录运行。主工具使用 Python 3.10+ 标准库，离线可用。末尾参数是一个**新的输出目录**，其父目录需已存在。

```sh
python3 foundry.py examples/tide-gate.json my-gate
python3 foundry.py examples/tide-gate-conflict.json my-marked-gate
```

打开输出目录中的 `proof.svg` 查看雕塑和黑色实际投影。打开 `hull.obj` 可用 Blender 等工具旋转模型，导入时选择 Y Forward、Z Up。OBJ 每个单位对应一个格边。报告 `report.json` 保存完整三向回投影、面数、封闭性和每个矛盾点的两组候选坐标。归档的 `input.json` 可以重新编辑加载。

第二条命令将俯视图最前一行中央补黑，退出码为 3，并照常生成整套诊断。正视图要求此处高度为 3 或 4，右视图只允许 0 或 1，两组高度没有交集。在 `my-marked-gate/input.json` 把俯视图最后一行的 `##.#.##` 改回 `##...##`，运行下面的命令，即可重新得到相同的 60 个体素。

```sh
python3 foundry.py my-marked-gate/input.json my-repaired-gate
```

退出码 0 表示全部吻合，3 表示有无法满足的像素，2 表示输入或输出路径有误。损坏的图稿会在创建成品目录前报错。结果保留已存在的目录，重跑时选择新名称。

## 方格方向

复制 [《潮门》的源图](examples/tide-gate.json)。三个数组里每个字符串都是从左到右的一行，第一行画在最上方。用 `#` 填黑、`.` 留白。可选 `name` 是作品名。x 向右，y 从前向后，z 向上。诊断的行号、列号从左上角的 0 开始，空间坐标从前左下角的 0 开始。

| 视图 | 看向 | 向右一列 | 向上一行 | 画幅 |
| --- | --- | --- | --- | --- |
| `front` 正视 | 从前方朝 +y | +x | +z | 宽 × 高 |
| `right` 右视 | 从右侧朝 −x | +y | +z | 深 × 高 |
| `top` 俯视 | 从上方朝 −z | +x | +y | 宽 × 深 |

每轴 1–48 格，输入最多 64 KiB。允许三个尺寸不同。全白图稿产生空模型和空白投影。多个不相连的部件也可导出。共棱或共点接触可能造成非流形表面，报告分别统计对应的棱和顶点。打印稳定性和灯距需要在实体条件下另外判断。

## 从剪影到可复核表面

三个视图中的白格都排除了沿视线的一整排体素。只有三个投影点全黑的体素能够保留。任何满足原稿的造型都包含在这些体素中，因此剩余体素全部投回三张图之后，还缺的一笔就不可能通过增加合规体素补上。若全部吻合，这个体积就是包含其他可行造型的最大解。影子相同的雕塑可以有不同的内部。

导出器仅在体素贴着空气的面生成单位四边形，共享顶点，法线朝外。复核器从写入的 OBJ 文件再次读取网格，沿三个轴扫描进入/离开表面的次序，比较三个方向得到的实体，再生成正交校样。每条棱的邻面数和每个顶点局部面的连接关系共同决定 `closed_two_manifold`。空模型该值为 false。

## 实测与依据

```sh
python3 -m unittest -v
python3 test_oracle.py
# 可选，Blender 4.3，重新射线核验并生成上面的 PNG
blender -b -t 4 --python-exit-code 1 -P docs/render_study.py
```

2×2×2 空间中的 256 种实体产生 166 组不同的三向投影。对全部 4,096 组三幅 2×2 输入，程序给出的可行性、可行解的最大体积集合，以及不支持像素的位置均通过独立穷举。Blender 4.3.2 回读《潮门》得到 140 个顶点、138 个四边形、约 60 立方单位的有向体积，83 条像素中心射线与三幅原稿一致。[阶段记录](docs/development.md) · [Blender 回读](docs/blender-observations.txt)

调研于 2026-12-01。Mitra 与 Pauly 用乐高拼出同时投射三种货币符号的雕塑，在位图上标出矛盾区域，又为实物增加底座。这是采用三张草图开始设计的实际案例。该研究提供形变近似，这里保留原稿，把冲突交还给画图者决定。[Shadow Art，作品及流程](https://www.graphics.stanford.edu/~niloy/research/shadowArt/shadowArt_sigA_09.html)

Laurentini 说明了正交投影沿平行线扫掠后的体积交集，并展示了同一组三幅影子对应多个不同实体的情况。本文用固定三轴和单位立方格落实这个性质。[CVPR 1993，体积交集与视觉外壳](https://cgvg.polito.it/Articles/cvpr93.pdf)

RIT 的 DIRSIG 导入示例说明 OBJ 的从 1 开始的共享顶点索引和四边形右手法线。剪影与视线方向另存 JSON，方便交接后复算。[DIRSIG OBJ，单面示例](https://dirsig.cis.rit.edu/docs/new/obj.html)

源程序、原作图稿、导出的雕塑和预览均随 [MIT 许可](LICENSE) 提供。示例几何和渲染脚本为本项目原创。参考文献、外部软件及其标志保留各自权利。
