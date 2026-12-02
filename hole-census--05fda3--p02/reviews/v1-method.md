# P02 孔数反推｜方法与实现初评

独立评审 B（方法与实现），create_batch 20261202-05fda3b412。未参与该项目研发、候选方案设计及图审。冻结提交 ab7789a1f28111e1e0def91bc3c8317ae03723af，来自 /workspace/scratch/05f-freeze-ab7789a1f2；运行目录为单独拷贝 /tmp/05f-method-B。环境 Linux x86_64，Python 3.12.14。所有下述实测均为本轮初评，修订版须另行复验。

## 主实验与额外几何参照

阅读 DESIGN.md、README.md、census.py、experiment.py、test_census.py、examples/annulus.json 及 docs/evidence/observations.csv，按整数线段相交、单外环包含深度、半开射线与广义 Pick 恒等式审查。面积与边界分别用鞋带式、各边 gcd，内点逐点枚举。轮廓验证可见各环是必要信息，推断函数只读 A、B、I；构造标签仅在评分时使用。固定 h=0 的基线是无孔先验。七个构造的四种变换是确定性复验，文档正确标出其相关性。

运行 `python -B -m unittest -q` 和 `python -B experiment.py > /tmp/05f-method-B/observations.csv`，再与随仓 CSV 作 cmp。10 项测试通过，28 行一致。h=0、1、2 命中 12/12、12/12、4/4，八种无效轮廓按预定原因拒收。另以宽 w=1..5、高 h=1..4、倍数 d=1..3 的60个轴对齐直角三角形独算：对两个正轴截距 a=wd、b=hd，以严格不等式 bi+aj<ab 遍历正整数内点，逐项核对程序的严格内点数与半整数面积；60/60 一致。

## M1 仅给三数时可返回已证不可能的孔数｜待作者修订复验

census.py:100–108 只检查正面积、最小总边界、非负内点、残差整数性和符号。运行 `python -B census.py counts 5/2 3 0`，退出 0，给出 conditional_holes=2，geometry=unchecked。域内应有三条简单互不接触的格点环，每条最少三个互异边界格点，必须 B≥9，而输入 B=3。即使无坐标，计数本身足以否决此结果。影响限 counts 入口。责任人 P02 实现者。应在求得 h 后检查 B≥3(h+1)，给出无法支持足够环的诊断；保留对分量数、其他几何条件的明确限定。复验包括该反例、合法最小三角形与原三数相同但分量数有歧义的例子。
