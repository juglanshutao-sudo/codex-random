# 最后一块版 · 过汊

一只鹭立在浅水里，脚尖蹬出白浪，随后压低翅膀越过汊口。三幅动作同刻在一块横木上，共用稻黄、陶红、汊青、夜墨四道墨序。沿着鹭颈看，四遍墨叠完之后，第一刀留下的纸白依然可见。

[观看交互图册](index.html) · [六页 A4 横向图册](output/folio.pdf) · [下载成品图](output/edition.jpg) · [放大看套印误差](output/witness.png)

![过汊的三联成品](evidence/v2-edition.jpg)

## 打开图册

在本项目目录运行下列命令，再访问 <http://127.0.0.1:8016/>。现成图版和 PDF 可直接离线阅读。网页用本地 JavaScript、图像和字节表，不依赖外部服务。

```sh
python3 -m http.server 8016 --bind 127.0.0.1
```

1. 在「逐次试印」点选一道墨，比较纸面与左右翻转的木版。砖红标记本刀新刻，浅木色表示之前刻去的位置，墨绿表示仍可着墨的凸面。
2. 点击任意图像位置。读数列出该版面点原定的停印阶段，接着列出同坐标纸面点实际接到的各道墨。键盘回车选择中央，方向键移一格，Shift 加方向键移十格。
3. 在「试版台」点击「在试印上定位这一格」，回到鹭喙根部。纸面 (396, 265) 的四次对位分别碰到深度 4、4、1、4 的版面点，第三道汊青落空。
4. 每道印都可下载相应的镜像 SVG。黑色仅指本刀新挖去的部分，图上的 10 mm 基准用于校对打印比例。整块可印宽度为 260 mm，格网 1808 × 804，每格约 0.144 mm。电子刻制单含细于一般手刀刀幅的挖线。

## 原创图版与记录

| 道次 | 纸面印样 | 镜向版面 | 刻制文件 |
|---|---|---|---|
| 一 · 稻黄 | [试印](output/proof-01.jpg) | [木版](output/block-01.jpg) | [首刀留白](output/cut-01.svg) |
| 二 · 陶红 | [试印](output/proof-02.jpg) | [木版](output/block-02.jpg) | [第二刀](output/cut-02.svg) |
| 三 · 汊青 | [试印](output/proof-03.jpg) | [木版](output/block-03.jpg) | [第三刀](output/cut-03.svg) |
| 四 · 夜墨 | [试印](output/proof-04.jpg) | [木版](output/block-04.jpg) | [末刀](output/cut-04.svg) |

[纸墨、逐次面积、位移和压力测试原始数值](output/run.json) · [四种压力与位移工况](output/pressure.jpg) · [研究的三个参照及局限](docs/references.md)

## 重建项目与试自己的色稿

重建依赖 Python 3、NumPy 与 Pillow，图册文字使用 Noto Sans / Serif CJK 的 SC 字形。此环境字体装在 /usr/share/fonts/opentype/noto，其他系统可以在 build.py 顶部改字体路径。二进制输出随项目交付。下列命令在本目录执行。

```sh
python3 -B probe.py
python3 -B build.py edition
python3 -B verify.py
python3 -B build.py fit examples/target.png --inks-json examples/inks.json --island-budget 1800 --out /tmp/tidecut-fit
```

最后一个命令需要一个新目录或空目录。目标图、两到五种自定义油墨，以及可选的纸白/末道蒙版会一起参与分色搜索。用 `--paper-mask paper.png --final-mask key.png` 锁定指定格，蒙版取亮度大于 127 的像素，两者尺寸须与目标相同并互斥。也可用 `--inks 2` 至 `--inks 5` 采用内置墨组。每条墨包含名称、三通道 0–255 整数色及 (0,1] 的名义覆盖率。

程序枚举全部墨序，为每个未锁定目标色选取平方 RGB 误差最小的停印阶段；相同误差按输入墨序稳定决胜。自选的 `--island-budget` 以每格许可增加的 RGB 平方误差为单位，把完全孤立、且四邻有至少三处同深度的内点并入多数。隔奇偶两次处理，保护锁定区和图边。默认预算 0 保留逐色最优解。[226 × 100 原创测试色稿](examples/target.png) 使用 1,800 的预算合并了 46 个孤点，精确拟合误差与合并后误差同时记入 [分色报告](examples/fitted/fit.json)。超出取整 RGB 欧氏距离 3 的格点输出白色警示。[拟合图](examples/fitted/fit.png) · [无法匹配的格点](examples/fitted/out-of-range.png)

## 木版与纸张的两个坐标系

刻层图 d 的值是 0–4，含义是同一处凸面最后接受第几印。第 k 道上墨前，挖掉上一道剩余凸面中 d 小于 k 的地方。每块被挖走的材料只出现一次。纸面采用左上原点、右为正 x、下为正 y。若本印偏移 (dx,dy)，纸面 (x,y) 取自版面图示的 (x−dx,y−dy)。版面图示按纸面朝向计算，交给作者刻制的 SVG 再将整块水平镜像。

数字墨膜以覆盖率混合基底色与受下层反射影响的体色。给旧色 P、墨色 I、覆盖 a，单通道结果为 (1−a)P + aI(0.68 + 0.32P/255)。纸纤维、局部失墨、横向压力用固定种子生成。压力的名义满墨为 0.92，干印为 0.53。模型只预测该三通道数字工艺中的结果；未做真实木版雕刻、光谱测墨或实物压印。

## 迭代、压力测试与独立核验

| 阶段 | 制作和观察 | 证据 |
|---|---|---|
| V0 核心验证 | 先做两色与四色各一张 5 × 5 色稿，用独立标量程序穷举 2 和 24 种墨序。逐格重得全部停印阶段。两张独立单色必须同时出现的反例中，两块独立版误差为 0，同一块版最小误差为 759.1778。 | [假设与设计取舍](docs/design.md) · [实际试验数据](evidence/v0.json) |
| V1 首次成品 | 绘出三种鹭姿，把完整画面转换成四道新刻区域；实印后凸面由 1,368,974 减至 170,905 格。生成带纸边的第一张成品，交给独立读者。 | [初版成品](evidence/v1-edition.jpg) · [逐刀计数](evidence/v1-states.json) |
| V2 独立意见修整 | 右幅改为下压翼，移动月牙，清除喙前横纹；中幅加断续亮浪。批次负责人并排复看后确认三种动作可分。 | [独立审查与复验](review.md) · [修改版](evidence/v2-edition.jpg) · [新版计数](evidence/v2-states.json) |
| V3 工艺深化 | 将同时有套准误差的纸面与不可逆木版关联到同一格，导出自动选出的跳墨点及对齐/实印对照。完全对齐时无一纸格跳墨；成品小偏移使 47,043 格的叠墨序列不再是全局前缀。加入逐格读数、定点回放、成套分色输出、四工况及可打印图册。 | [逐刀独立重印](evidence/verification.json) · [定位对照](output/witness.png) · [浏览器操作](evidence/browser.json) · [印刷页回开](evidence/pdf-page.jpg) |

verify.py 另用 SVG XML 读回新刻矩形、逆镜像并逐刀重印。1,453,632 格中重复刻除与停印图重建差异均为零。独立重建每道纸色与逐次 JPEG 的通道平均绝对误差介于 1.8033 到 2.5581 个 8 位级，差异包含 JPEG 编码损失。单位用例覆盖极限偏移不回卷、全纸白与满版、80 个随机深度图、5 墨序强制范围与指定格冲突。

浏览器复测需 Playwright、Chromium 与本机回环权限，运行 `python3 -B check_viewer.py`。桌面实际点击跳墨证据、切镜像、用键盘移动十格和检查本刀下载指向。手机实际选择第三印并点击画面；390 px 宽下无水平溢出。[桌面](evidence/desktop.jpg) · [桌面镜像试版](evidence/stage.jpg) · [手机](evidence/mobile.jpg)

[独立终验](../_lab/batches/20261202-713f199d/reviews/P16/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
