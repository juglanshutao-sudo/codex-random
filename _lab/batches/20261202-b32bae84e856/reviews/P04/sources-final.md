# P04 最终独立评审 · 公差、印刷值与强限域

**通过。** 端点比较修复、V1 意见要求的重新分组和新增公共刻度试验均可复证。文稿清楚标出实验已发表的量和另外施加的假设。

独立评审 A，未参加实现。本轮固定提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `fbab6f8ab2a2b79791843182802ae237e9ed5aae`。以 `git archive fbab6f8ab2a2b79791843182802ae237e9ed5aae` 解包，在该副本的项目根目录运行下述命令。V2 与 V3 共享本次冻结提交，阶段证据由该树内的前后样例与复算结果给出。

`python -B test_physics.py` 共 17 项通过。`python -B reproduce.py --out reviewer_rebuild` 重建后，`cmp` 核对 `evidence/regrouped.json`、`evidence/scale_and_rounding.csv` 与重建同名文件，二者均逐字节相等。独立复核从转录表和教学输入开始执行如下命令。

```sh
python -B - <<'PY'
import csv,json,math,statistics
from falling_ball import measure,faxen,compare
rows=list(csv.DictReader(open('data/phetmatsri_2013.csv')))
F=lambda z:1-2.10444*z+2.08877*z**3-.94813*z**5
a=[(float(r['lambda']),float(r['d_mm'])/float(r['D_mm']),float(r['k'])) for r in rows]
for printed,regroup in [(True,False),(False,False),(False,True)]:
    small=[abs(100*(F(w if printed else z)*k-1)) for w,z,k in a if (z if regroup else w)<=.31]
    print(len(small),statistics.median(small))
k=1/faxen(.028)
for obs in (math.nextafter(k,0),k,math.nextafter(k,2)):
    y=compare(.028,obs,0,0)
    print(y['faxen_in_k_interval'],y['faxen_box_contains_one'])
r=json.load(open('examples/shared_ruler.json'))
nominal=measure(r)['faxen_Pa_s']
for e in (-.01,.01):
    x=dict(r)
    x.pop('common_length_scale_halfwidth')
    for field in ['d_mm','D_mm','L_mm']:
        x[field]*=1+e
    p=measure(x)
    print(p['lambda'],p['faxen_Pa_s'],p['faxen_Pa_s']/nominal)
PY
```

V2 将两种包含关系放入同一阻力因子坐标系。λ=0.028、双零宽、k=1/F 时两项均为真，k 在任一侧相邻的可表示浮点数两项均为假。

V3 的小组中位绝对误差依次为印刷坐标 3 件、4.5890336%；以几何坐标重算但保持原组 3 件、4.3988705%；重新按几何分组 2 件、3.6319089%。原表“0.31”对应的尺寸之比约 0.311203，是移动的一条。各口径的强组仍有五件误差全部超过 100%。已有表 4、5 是相同来源的 12 个汇总实验，3 行或 2 行的中位数不支持对所有装置推断。作者此前已识别文献中的参考液文字歧义，保留阻力表和明显偏离行，Ma 的全行程标定也保留了端部和速度条件的限制。[Phetmatsri 等表 4–5](https://ejournals.swu.ac.th/index.php/sej/article/download/3620/3635/11896#page=13) · [Ma 等参考试验](https://www.pure.ed.ac.uk/ws/files/8697591/High_throughput_viscosity_determinations.pdf#page=4)

若 d、D、L 三项长度都乘 c，F(d/D) 固定，d²/L 恰好乘 c。独立修改三项原输入验证 ±1% 时黏度为 1.08970514 与 1.11171939 Pa·s，分别为名义值的 0.99 与 1.01，λ 恒为 1/6（浮点误差以内）。JCGM §5.2.4 确认共用仪器可产生输入相关。±1% 是另设的确定性压力条件，公开装置是否共用一把尺并无记录；该范围没有被当成实验 95% 区间。这项工作将公差传播和已知壁面公式用于发表数据的可重复核查，物理机制和校准模型均有明示的适用范围。[JCGM 100:2008 §5.2.4](https://www.bipm.org/documents/20126/20763265/JCGM_100_2008_E.pdf/cb0ef43f-baa5-11cf-3f85-4dcd86f77bd6#page=34) · [黏度计原书章](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=914504#page=8)
