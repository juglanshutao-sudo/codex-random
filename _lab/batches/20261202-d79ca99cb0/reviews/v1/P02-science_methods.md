# P02 · 问题与已有工作独立评审

评审人 science_methods，仅负责研究问题、对照与统计结论。批次 20261202-d79ca99cb0，基线 97116dd09eede742da78bb6a97c09d23a8f444c8，band-area--d79ca99cb0--p02。

## 方法背景与假设

pybaselines 的 AsLS 文档给出二阶差分、正负残差权重和点数对正则系数的影响。项目在 361 点时统一 λ，比的是两个既定管线。Eilers 2003 原始论文的补充材料还研究了直接处理不等距采样的 Whittaker 平滑。它为第三种处理方式提供了先例，当前两种流程的差别同时包含插值平滑、残差权重变化与坐标惩罚的影响，无法将全部变化唯一归因于某一项。[pybaselines AsLS](https://pybaselines.readthedocs.io/en/latest/algorithms/whittaker.html) · [Eilers 2003](https://doi.org/10.1021/ac034173t)

## 命令、比较与实测

在项目目录运行 `python -B band_area.py --out /tmp/d79-reviews/methods/rep02`，`diff -qr results /tmp/d79-reviews/methods/rep02` 退出 0，288 行可复现。另用 64 个未列入原报告的固定噪声种子 4001–4064，把非均匀网格关于扫描中点镜像，比较数值均为百分数单位的中位绝对相对面积误差。

|峰和设置|按点号 AsLS|等波数 AsLS|等波数误差较小的配对数|
|---|---:|---:|---:|
|分离，原不均匀网格，λ=100000|2.772|0.330|64/64|
|分离，原不均匀网格，λ=10000|1.562|5.099|0/64|
|重叠，原不均匀网格，λ=100000|1.098|4.439|0/64|
|边缘，原不均匀网格，λ=100000|47.266|12.635|64/64|
|边缘，镜像网格，λ=100000|12.485|12.928|0/64|

该镜像仅反转采样密度梯度，波数仍为升序，实际峰位和背景函数保持一致。

## 发现、影响与复验

非均匀采样下，等波数法对分离峰的优势随 λ 翻转，对边缘峰的优势随高密度采样位于哪一端翻转。64 个新种子下原网格默认参数的排序稳定。建议在现有灵敏度命令旁报告一次翻转结果，给出原始不等距方法文献以划清比较范围，并用反向密度网格作为外部条件复验。所有汇总仅描述指定的生成模型、参数与种子，不支持外推至真实仪器。原表内已知背景的积分误差小，不能据此把两个实际算法之差拆成独立因果贡献。

## 独立探针

在项目目录以 Python 执行以下代码。

```python
import sys
sys.path.insert(0,'.')
import band_area as b
import numpy as np
for case,(peaks,(lo,hi)) in b.CASES.items():
 for sampling,x in [('warped',b.grid('warped')),('mirrored',2600-b.grid('warped')[::-1])]:
  truth=b.gaussian_area(peaks,lo,hi)
  for lam in (1e4,1e5):
   errors=[]
   for seed in range(4001,4065):
    y,base,_=b.simulate(x,peaks,seed)
    fits=b.estimates(x,y,lam,.01);fits['known']=base
    errors.append([100*abs(b.integral(x,y-v,lo,hi)/truth-1) for v in fits.values()])
   e=np.array(errors)
   print(case,sampling,int(lam),'MApE chord,index,uniform,known',np.round(np.median(e,axis=0),3).tolist(),'uniform better',sum(e[:,2]<e[:,1]),'/64')
```
