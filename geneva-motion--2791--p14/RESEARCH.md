# 工程问题与参照

机构学教师要给学生同一机构的三个观察角度：销在何处、哪一槽正在随动、速度和加速度如何随相位变化。手算一圈容易看出步距，多圈中槽号与轮角却容易在相位归零时一同复位。我们的目标是让几何图、扇区时长和时序数据相互校验。

参照于 2026-12-01 核读原作者教材或原始论文。

| 参照 | 采用的工程判断与验收 |
| --- | --- |
| [Yi Zhang、Susan Finger、Stephannie Behrens，CMU，第 8.4 节](https://www.scs.cmu.edu/~rapidproto/mechanisms/chpt8.html) | 图 8-4 以四槽模型演示曲柄销驱动与锁止。用每转四分之一圈作手算基准，在图上标两根轴、销和径向槽。锁止几何简化为理想停歇约束。 |
| [NPTEL，Indexing Mechanisms，第 3 节](https://archive.nptel.ac.in/content/storage2/courses/112103174/module4/lec5/2.html) | 一转进一槽；外槽轮运动扇区小于半圈。输出主动轮动停角和实际秒数，让学生比较不同槽数。 |
| [A. Nikolić 与 R. Bulatović，Optimization of Kinematic Characteristics of Geneva Mechanism，2011](https://scidar.kg.ac.rs/bitstream/123456789/19559/1/HMProceedings2011_393-398.pdf) | 原论文分别研究输出速度和加速度，关注交接点的加速度跃变。我们固定输入转速，显式保留边界左右极限和原始采样，供导数比较。 |

假设为等间距直径向槽、单点销、恒速逆时针输入、平面刚体、理想锁止。对照实验采用四槽已知端点、任意槽数周期增量、两档中心距、两档转速、接触时销到槽射线横向距离与径向范围、非切换点中心差分。数学模拟与独立数值检查是本项目的证据。没有实物测量；力、冲击应力、加工公差和锁止圆弧尺寸超出本模型。
