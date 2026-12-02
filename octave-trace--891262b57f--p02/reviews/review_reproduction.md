# P02 · R3 独立数值复现审查

目标为 八度事件概率的留族检验。项目目录 `octave-trace--891262b57f--p02`。目标提交 `74ea478bdad97accb4a305ea9beda310ea3e3da7`。审查人 `/root/review_reproduction`，未参与项目实现。环境为Linux x86_64，CPython 3.12.14，NumPy 2.3.5，SciPy 1.17.0，OPENBLAS_NUM_THREADS=1。

**审查判定：通过。**

对部分克隆执行普通 git archive 时缺少一个非本项目对象，改从该提交的 git ls-tree -rz 清单读取每个具名原始 blob，用 Git 对象的 SHA-1 格式逐一验明后写入临时目录，再在那里运行。四项目共核验 65 个 blob。此过程未读取其他提交或从网络补充缺失源码。

检查了 pitch.py 的相关、自相关峰细化和事件判据，experiment.py 的整片段分组、训练/开发/留出、概率输出与重抽，及 score.py 的帧边界。执行 `OPENBLAS_NUM_THREADS=1 python -B experiment.py --out rerun` 和 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`，10 项测试通过。rerun 全部五个文件逐字节与 evidence/main 一致。frames.csv.gz 的 SHA-256 为 c6fba4382ed2392d8c9f8626164bf81d5c995b5bed8c0da6373f2f8e1731b260。

从 CSV 的 Hz 比值直接比较围绕 2 和 0.5 的频率区间，17,280 个标签全部一致，6,223 个事件。先把 Brier 差值在片段内均值，再平均 1,920 个片段，得 −0.0144368712915，摘要为 −0.0144368712883，差约 3×10⁻¹²，符合 CSV 的概率小数精度。95% 片段区间 [−0.02191518, −0.00711277]，低于 +0.010 的目标。

**独立跟踪与负控。** 在四族、两个衰减和两个信噪比的 16 段音频上，逐延迟直接点积计算重叠段相关，采用协议规定的局部峰与三点细化，不调用原 FFT 或特征函数计算参照。144 帧与发布估计最大差 1.4211×10⁻¹³ Hz。另取完全相同的 440 Hz 正弦观察，视作 220 Hz 基频的仅剩偶谐波成分或 440 Hz 的纯音。九帧都估为 440.0020–440.0085 Hz，这两种条件下的事件数分别为 9 与 0。单凭这段波形无法区分两种源条件，有助于界定概率校准的外推范围。未发现需要修正的主流程问题。

<details><summary>独立核验脚本（在项目工作副本完成上述 rerun 后运行）</summary>

```python
from pathlib import Path
import csv,math,gzip,hashlib,sys
import numpy as np
from collections import defaultdict
sys.path.insert(0,str(Path.cwd()))
from pitch import analyze,synth
ref=Path('evidence/main');out=Path('rerun')
for path in sorted(ref.iterdir()):
 b=path.read_bytes();assert b==(out/path.name).read_bytes()
 print(path.name,hashlib.sha256(b).hexdigest())
rows=list(csv.DictReader(gzip.open(out/'frames.csv.gz','rt')))
g=defaultdict(list); doubles=0
for row in rows:
 e=float(row['estimate_hz'])/float(row['f0']); b=2**(50/1200)
 event=int(2/b<e<2*b or .5/b<e<.5*b)
 assert event==int(row['event'])
 g[row['clip_id']].append((float(row['p_selected'])-event)**2-(float(row['p_odd'])-event)**2)
 doubles+=event
assert all(len(v)==9 for v in g.values())
print('ratio labels/events',len(rows),doubles,'independent mean',np.mean([np.mean(v) for v in g.values()]))
def direct(frame):
 f=frame-frame.mean()
 corr={lag:float(np.dot(f[:-lag],f[lag:])/(np.linalg.norm(f[:-lag])*np.linalg.norm(f[lag:]))) for lag in range(17,268)}
 peaks=[k for k in range(18,267) if corr[k]>=corr[k-1] and corr[k]>corr[k+1] and corr[k]>0]
 j=next((k for k in peaks if corr[k]>=.92*max(corr[u] for u in peaks)),max(range(18,267),key=corr.get))
 a,b,c=[corr[j+i] for i in (-1,0,1)]
 return 16000/np.clip(j+np.clip(.5*(a-c)/(a-2*b+c),-.5,.5),18,266)
err=[]
for name in ['inverse','inverse_square','exponential','formant']:
 for snr in (0,20):
  for atten in (0,-30):
   w=synth(name,220,snr,atten,7); _,f,_,_=analyze(w)
   err.extend(abs(direct(w[i*160:i*160+1024])-val) for i,val in enumerate(f))
print('time-domain vs FFT NCCF',len(err),'max Hz',max(err))
t=np.arange(2304)/16000
w=np.sin(2*np.pi*440*t)
_,f,_,_=analyze(w)
print('identical-observation control estimated range',float(f.min()),float(f.max()),'events with labels 220 vs 440',sum(abs(np.abs(1200*np.log2(f/220))-1200)<50),sum(abs(np.abs(1200*np.log2(f/440))-1200)<50))
```

</details>

## 最终独立复核 · 2026-12-01

复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`，审查人 `/root/review_reproduction`，未参与实现。分别按 Git 树哈希核验、提取此提交四个项目共 144 个 blob，在干净的项目工作副本运行下述命令。运行目录应为对应项目根目录，输出目录须尚未存在。复核环境沿用本报告前列版本。

从旧实现重新读取普通和奇次模型的列集，实际为 (0,1,2,3,4,5) 和 (0,1,2,3,6,7)，是替换两列的比较。新版保留原来的分组和主结果；FOLLOWUP_PROTOCOL.md 将普通加奇次的联合模型、匹配带宽支持的阶数比较、冻结模型的环境变化分别登记为后续探索。

```sh
export OPENBLAS_NUM_THREADS=1
python -B experiment.py --out rerun
python -B diagnostics.py --out rerun-diagnostics
python -B shifts.py freeze --out rerun-frozen
python -B shifts.py evaluate --models rerun-frozen --out rerun-shifts
python -B -m unittest -v
python -B reviews/reproduction_probe.py
```

四个新输出目录的全部证据文件与归档逐字节一致，15 项测试通过。独立从预测概率按片段计算 Brier，普通减联合差为 +0.00683339146（1,920 段 / 17,280 帧）。匹配混合阶减匹配奇次阶为 −0.02029820985（1,706 段 / 14,939 帧，214 段无合格帧）。两项回答不同的问题。

对新的 576 个配对单元、各四种条件和九帧，以 Hz 比值直接重建事件，全部 20,736 行吻合。已见频率白/粉红噪声事件数为 1,867/2,111，插值频率分别为 1,869/2,113；四层普通减奇次 Brier 分别为 0.01296454、0.02680823、0.01298812、0.02800183。已见音高下，粉红减白的平均 Brier 变化为普通 +0.08314358、奇次 +0.06929989，单元 108 却为 −0.32821009、−0.34194647。该反例由配对单位的原始九帧重新计算。

**最终判定：通过。** 跨四个合成包络的平均差、固定模型在已见包络的新条件中的平均差，以及单音波形本身的标签歧义，均需各按其设计解释；数据未覆盖真实乐器。
