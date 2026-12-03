# 重测哪一段 · Traverse Witness

打开 [灯笼洞重测工单](evidence/field-order.md)。两条环路都差 16 米，共用测段在手簿第 6 行。另一片断开的网络只差 1 米，它的三段都有同样的解释力。工单保留三名候选，供整理者结合现场记录决定重测顺序。

## 使用

需要 Python 3.10 或更新版本，仅用标准库。在本目录运行以下命令。首条输出可打印的 Markdown，第二条保存包含原始行、各段三维向量及剩余误差的 JSON。请为重定向选择新的报告路径。

```sh
python3 witness.py examples/lantern.svx
python3 witness.py examples/lantern.svx --format json > report.json
python3 witness.py your-survey.svx --threshold 0.05 > work-order.md
python3 -m unittest -v
```

接收原文件的整理者可先核对报告中的 SHA-256，再按闭环证书的有符号行号逐项相加。每个分量单独排名。删段后余差平方和越低，该段对现有闭合差的解释越充分。先核对同一顺位的原手簿，查看是否反读方位、错抄编号或录入长度，再携带候选行号安排重测。拟加改正采用东、北、上坐标，表示单段假设下的拟合结果。桥段需要独立复测或新增连接才能验证。

## 数据约定

接受单个 UTF-8 文本，可带 BOM、空行、分号行尾注释。默认 `*data normal from to tape compass clino`，可用显式指令改变这五列的顺序。默认米和度。`*units tape metres|meters|feet` 与 `*units compass clino degrees|grads` 可在文件中切换，也可单独设置方位或倾角。方位北起顺时针，倾角向上为正。当原文件采用不同磁偏角或仪器校正时，应在导出此子集前完成相应转换。

站名使用 ASCII 字母数字、下划线和连字符，忽略大小写，两个端点须有名且不同。相同站对多次观测各自占一条边。每分量上限 128 个独立环。遇到洞组作用域、固定点、校正、后视、包含文件、缺测、简写等其他语法即退出 2，诊断指出源行。成功时退出 0 并将报告写往标准输出。

## 如何得到删段证据

1. 将距离、方位、倾角换算为每条边的 ENU 向量。生成林中的树边和每条额外边产生一条有向基本环。设环边矩阵为 B，观察向量为 X，则闭合向量为 Y = BX。
2. 假设每条边的三个坐标分量独立且具有相等方差。用 G = BBᵀ 表示共享边造成的回路相关性，通过 Cholesky 分解白化各轴残差。初始误差 S = tr(YᵀG⁻¹Y)，单位 m²，分量的筛查量是 √(S/独立环数)，默认阈值 0.01 米。
3. 让某条候选边自由改正，求能令 S 最低的三维改正量。余下的最小 S 等于直接删去此边后对余图重算的 S，所以不同生成林的证据可比较。按剩余 S 升序分组；差值在 max(1e-20 m², 1e-10 × 初始 S) 内保留同位。任一基本环都未出现的边是桥段。

单段假设及相等方差限制了结论。多个同时发生的错误可能相互抵消或将首位转移到正确测段。报告仅按每分量的证据排序，各分量的测量时间、可达性和仪器精度需另行考虑。相同闭合差可能来自距离、方位或倾角的不同组合。样例来自解析坐标构造，尚无外业复测验证。

## 对照与验收

- **Survex** 给出 NORMAL 三类观测、字段重排、单位及方向语义，作为只读导入契约。[Survex 数据格式](https://survex.com/docs/manual/datafile.htm)
- **Compass** 通过可疑测段帮助核对粗差。Groaning Cave 的历史复核发现过方位反读和转录错误，说明为何需要回到原始手簿。[Find Blunders](https://www.fountainware.com/compass/HTML_Help/Project_Manager/findblunders.htm) · [案例](https://www.fountainware.com/compass/Documents/BlunderDetection/Blunder_Detection.htm)
- **Walls** 的网络回路分析用于对照整条回路的闭合表现，本工具把回路与原始行、删边余差和不可辨候选放在同一张工单中。[Walls 手册](https://www.texasspeleologicalsurvey.org/software/walls/Walls_manual.pdf)

可复跑 [V0 整数坐标删边实验](evidence/probe_v0.py)，输出见 [原始结果](evidence/v0.txt)。[原创 SVX 手簿](examples/lantern.svx) 包含两环共享边、盲端、断开的三维单环与中途重排列。[端到端 JSON](evidence/field-order.json) 和 [V1 测试](evidence/v1-tests.txt) 记录两处闭合向量、真实删边对照、并列、输入完整性和拒绝超出范围的行。

批次 20261202-713f199d，P05，负责人 `/root/p05`，目录 `traverse-witness--713f--p05`。
