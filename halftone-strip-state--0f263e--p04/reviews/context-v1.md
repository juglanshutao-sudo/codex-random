# 独立评审 A · V1 文献与接缝效应

评审人 `/root/research_context`，2026-12-02。冻结版本 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`。决定：精确恢复及拒绝联合假设均通过。请区分绝对色偏与重置引入的增量，并补足分条处理的文献定位。

## 参照与研究问题

Webb 解释蛇形扩散中单个像素能改变之后的点阵，并以高斯视觉滤波评价另一个 Gibbs 优化方法。Ulichney 列出平坦色阶点阵的径向频谱和各向异性，本文的锁缝谐波只取部分方向。Li、Allebach 将块分两组，沿边界交接误差；尤其是图 7 和 Case 2 已明确讨论输入图按条到达、输出按条发往成像引擎。V3 的新意应定位到固定蛇形顺序的可恢复断点、同位窗比较及可核对的接缝代价。论文的二维块顺序及处理器内存约束给出真正不同的基线。[Webb](https://www.cs.cmu.edu/afs/cs/usr/webb/html/sidfinal.html) · [Ulichney](https://cv.ulichney.com/papers/1988-blue-noise.pdf) · [Li、Allebach](https://www.imaging.org/common/uploaded%20files/pdfs/Papers/2002/PICS-0-267/7130.pdf)

仓内 Ink Budget 在同图比较阈值、Bayer、单向及蛇形扩散，改变观察尺度；此处固定核、行奇偶和扫描次序，仅改变跨缝误差记忆。精确传递与整图是可由逐行归纳预期的相等关系；构成实质研究假设的是 16 对预定色阶/相位的局部变化与绝对偏差的联合门槛。互补色阶对称，试验不能提供打印机总体的概率估计。

## 从原始点阵独立重算

以下核验未导入产品的测量函数，在冻结的压位点阵上用 NumPy 的一维卷积分别沿两轴滤波。

```sh
python -B - <<'PY'
import numpy as n
a=n.load('evidence/study/rasters.npz')
c=[k for k in a if k.endswith('_carry')]
print('carry',sum(n.array_equal(a[k],a['full_'+k.split('_')[0]]) for k in c),len(c))
d=n.arange(-8,9)
g=n.exp(-0.5*(d/2)**2)
g/=g.sum()
def blur(v,ax):
    pad=[(0,0),(0,0)]
    pad[ax]=(8,8)
    return n.apply_along_axis(lambda r:n.convolve(r,g,'valid'),ax,n.pad(v,pad,mode='symmetric'))
effects,absolute,paired=[],[],[]
for name in sorted(k[4:] for k in a if k.startswith('src_flat')):
    src=a['src_'+name]/255
    for phase in (0,7):
        seams=[s for s in range(phase or 16,144,16) if 8<=s<136]
        rms,means=[],[]
        for mode in ('carry','reset'):
            err=n.unpackbits(a[f'{name}_16_{phase}_{mode}'],axis=1,count=160)-src
            filt=blur(blur(err,0),1)
            band=n.concatenate([filt[s:s+4,8:-8] for s in seams])
            rms.append(n.sqrt(n.mean(band**2)))
            means.append(n.mean(err))
        effects.append(rms[1]/rms[0]-1)
        absolute.append(abs(means[1]))
        paired.append(abs(means[1]-means[0]))
print([round(x*100,6) for x in (n.median(effects),max(absolute),max(paired))])
PY
```

实测 `carry 80 80`，局部 RMSE 相对增幅中位数 76.405760%，重置的最大绝对色偏 1.334508 个百分点，相对连续扫描的最大配对变化 1.111111 个百分点。预设的绝对色偏门槛是 <1 个百分点，在 25% 局部门槛达标后仍应拒绝联合假设。

**解释，小修。** 色阶 24、相位 7 的整图已经偏暗 0.223397 个百分点，重置后偏暗 1.334508，两者相减才得到重置新增的 1.111111。V3 验收：把这两种读数并列，并注明 Li、Allebach 的分条先例。随设备变化的点增益、视觉感受及同吞吐量条件的块算法对比仍是未测差距。
