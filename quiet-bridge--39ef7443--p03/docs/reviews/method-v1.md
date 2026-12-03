# V1 方法独立审查 · 静桥符号

对象为批次 20261202-39ef7443 的 P03，源码基线 `f3da0328063a31145dc5b060c88bbc599a147d2a`。评审人为独立方法审查代理 `/root/method_review`。2026-12-02 UTC。核对了 V0 方案、正式 README、示例和两个 Python 模块、测试。

**评定**　长间隔零桥的不可区分反例、给定模板的高斯错误率和干净重建示例在项目定义内成立。主图中桥幅增大时，模板观察者读到的到底是什么，需要用一个新的对照解释。

**高优先级 · 已知模板靠桥中央的极性突变识别标签。** `quietbridge.py:89–95` 对整条记录的右半段取反，右声包和右半桥一起改变。主图取 gap=192、窗长 128、步幅 32。有差异的三个帧中心 480、512、544，其分析窗均未包含声包非零样本。将左右声包在两个候选中都清零，得到的逐格幅谱差数组与原条件完全相同。在三家族、八个种子、三个正桥幅的 72 对中，最大绝对差为严格的 0。因而原设定中，标签已编码进已知桥的相位，在这组几何上观察声包并非条件。README 已披露取反定义；关于能否决定声包相对极性的解读仍需要这个对照。此结论限于上述主图几何，步幅 16 时帧覆盖不同。

**建议和可验收结果。** 保留预设的右半段变号；另外固定两候选的整根桥，仅改变右声包，分列报告 D 和理论错率。明确桥模板与声包相对符号之间的约定。例子 tone、种子 7、桥幅 .01 的原始 D=0.03233311808614839，固定桥后的 D=0.05016554405214784。固定窗、噪声 σ=.03、三家族八种子时，原始 24 个条件的理论错率算术平均为 0.2941879059583383，固定桥分支为 0.19111439969997615。两者仍然是给定两个模板的判别结果。应新增测试覆盖零桥、已知桥中央标签及固定桥仅右声包变化。实际 `python -m unittest -q`，7 项通过。

**复算最小例子**（在项目目录执行）。

```python
import numpy as np
from quietbridge import Transform, packets
tr=Transform(128,32,"gaussian")
pair=packets("tone",192,.01,7)
a,b=pair.plus,pair.minus
def contrast(x,y):
    return abs(tr.analysis(x))-abs(tr.analysis(y))
def bridge_only(x):
    return np.r_[np.zeros(416),x[416:608],np.zeros(416)]
z=contrast(a,b)
print(np.flatnonzero(np.any(z != 0, axis=1))*32)
print(np.max(abs(z-contrast(bridge_only(a),bridge_only(b)))))
fixed=a.copy()
fixed[608:] *= -1
print(np.linalg.norm(z),np.linalg.norm(contrast(a,fixed)))
```
