# P04 Night Window 独立复现与反例评审 V1

**结论：通过本项独立评审。** 对预设的夜窗、不跨季节的模板和指定的线性插值流程，两项主差值及反例均可重复。评审人 /root/reproduce，未参与实现。冻结代码 b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3。源目录 night-window--7f16ad890e--p04，提取文件的 Git blob ID 与冻结树完全一致。环境为 Linux，CPython 3.12.14、NumPy 2.3.5。

## 重跑与数据核对

阅读 preregistration.md、README.md，逐段检查 experiment.py 的 schedules、Spectra、categories、decision 与噪声校准/注入实现。在冻结副本执行：

```sh
python experiment.py --out /tmp/repro7f-v1/out04
python verify.py --out /tmp/repro7f-v1/out04
```

新生成的 9 个数据文件（含 gzip 原始频谱/逐试次表）与 results/ 下的对应文件逐字节相同。独立比较不使用机器耗时。验证器通过 4,284 个示例功率、48 个条件阈值、6,144 个验证峰和 12,288 个注入结局。直接按 injections.csv.gz 的 cadence、band、method 分组计数，8 小时远频 GLS 对 998/1024，插值对 0/1024，插值其余为日混叠 955、未过线 67、其他 2。近频 GLS 宽/窄窗为 991/561。差值分别为 .974609375 和 .419921875；重跑的 95% 条件区间 [.964844,.983398]、[.388647,.450195]，均跨过预设最低效果的上方。

## 去噪后能否消除混叠

在模板 0 的原始 schedules.csv 上直接生成未加入随机噪声的 1.35 周/日正弦，相位 0.6。对 357 个频率逐个解含截距的普通最小二乘，并用 np.interp 在 1/16 天的格上补样、去均值后做复指数内积。以下为每张日程读入单列时间 t 后的独立探针（NumPy 为 np）。

```python
f = np.arange(4,361)/192
y = np.sin(2*np.pi*1.35*t+.6)
def rss(v):
    a = np.column_stack([np.ones_like(t),np.cos(2*np.pi*v*t),np.sin(2*np.pi*v*t)])
    residual = y - a @ np.linalg.lstsq(a,y,rcond=None)[0]
    return residual @ residual
g = np.arange(np.ceil(16*t[0]),np.floor(16*t[-1])+1)/16
u = np.interp(g,t,y)
p = abs(np.exp(-2j*np.pi*f[:,None]*g) @ (u-u.mean()))**2
print(f[np.argmin([rss(v) for v in f])], f[p.argmax()])
```

窄窗与宽窗的直接拟合均选 1.34895833，插值均选 0.34895833 周/日。规则六小时间隔时两者均为 1.34895833。即便无噪声，跨夜直线仍可能产生主混叠；相同真频和信号的规则采样反例显示，该结论依赖观测窗。这个探针只评价最高峰位置。注册结果还利用独立噪声阈值判断是否检出。没有影响本范围结论的重要问题。可选深化为固定夜窗后改变插值网格密度或补法，分别比较其贡献。
