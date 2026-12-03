# 初审 · 平滑非均匀网格上的模态误差

在 Linux x86_64、Python 3.12.14 上，以 /root/research_replication 身份从 `a9b4dc391091ad687d845d48fda7cfa3f146d5f5` 的 Git 对象逐文件提取 string-dispersion--c42c47--p01 至新建临时目录。设置 `OPENBLAS_NUM_THREADS=1`。数值环境为 NumPy 2.3.5、SciPy 1.17.0，绘图使用 Matplotlib 3.10.8。以下是可在仓库根执行的取样命令，此后所有命令均在临时副本运行。

```sh
repo=$PWD
project=string-dispersion--c42c47--p01
rev=a9b4dc391091ad687d845d48fda7cfa3f146d5f5
trial=$(mktemp -d)
git ls-tree -r "$rev" -- "$project" | while read -r mode kind oid file; do
    mkdir -p "$trial/$(dirname "$file")"
    git -C "$repo" cat-file blob "$oid" > "$trial/$file"
done
cd "$trial/$project"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$trial/mpl" MPLBACKEND=Agg
```

## 冻结实验复现

```sh
python lab.py study --out rerun
cmp evidence/study/measurements.csv rerun/measurements.csv
cmp evidence/study/orders.csv rerun/orders.csv
python verify.py
python lab.py spectrum --elements 17 --epsilon .2 --out must-not-exist
```

两表与冻结档逐字节一致，1,584 条测量、27 条阶估计，六项测试全通过。对测量表取最大缩放残差为 3.494015700384586e−15。在 N=96、ε=.5、a=.5 时第 47、48、49 模态相对误差依次为 −0.1341942618、+0.1388200695、+0.3036643551。最后一条命令拒绝奇数交替网格，给出 `an alternating mesh requires an even number of elements`，未创建输出目录。

## 独立反例与算法交叉校验

固定端、单位长度和原先的第 2 模态，改用平滑单调且嵌套的网格映射 x(s)=s+0.095 sin(2πs)。其导数下界约 0.403。相同细分的节点在下一级仍是节点。独立参考值通过令 K−λB 的第二小特征值为零寻找；对角和次对角直接由单元长度生成，参考值计算未调用项目装配或广义求解函数。下表中 e 为频率有符号相对误差。

| 单元数 | 正常 CLI 的 e | 加密阶 | 两算法的 e 之差绝对值 | CLI 缩放残差 |
|---:|---:|---:|---:|---:|
|16|+8.721701410e−4| |5.33e−15|5.89e−16|
|32|+2.448298696e−4|1.832830|1.69e−14|8.35e−16|
|64|+6.286462179e−5|1.961459|5.46e−14|1.90e−15|
|128|+1.581947486e−5|1.990547|9.55e−14|1.24e−15|

```sh
python - <<'PY'
import csv,json,subprocess,sys
import numpy as np
from scipy.linalg import eigvalsh_tridiagonal
from scipy.optimize import brentq
prev=None
for n in (16,32,64,128):
    s=np.arange(n+1)/n
    x=s+0.095*np.sin(2*np.pi*s)
    x[-1]=1
    h=np.diff(x)
    path=f'graded-{n}.json'
    with open(path,'w') as f: json.dump(list(x),f)
    subprocess.run([sys.executable,'lab.py','spectrum','--nodes',path,'--weights','.5','--modes','2','--out',f'mesh-{n}'],stdout=subprocess.DEVNULL,check=True)
    with open(f'mesh-{n}/spectrum.csv') as f: row=next(csv.DictReader(f))
    def eig2(lam):
        d=1/h[:-1]+1/h[1:]-lam*5*(h[:-1]+h[1:])/12
        e=-1/h[1:-1]-lam*h[1:-1]/12
        return eigvalsh_tridiagonal(d,e,select='i',select_range=(1,1))[0]
    lam=brentq(eig2,20,60)
    err=np.sqrt(lam)/(2*np.pi)-1
    cli=float(row['signed_relative_error'])
    print(n,format(cli,'.10g'),format(np.log2(abs(prev/cli)),'.6f') if prev else '-',format(abs(cli-err),'.2e'),format(float(row['scaled_residual']),'.2e'))
    prev=cli
PY
```

## 判断和验收

均匀和已测试交替网格上的四阶结果可复现。此平滑形变网格上半混合改为高估，收敛率接近二阶。作者已将任意非均匀族列作开放范围，此结果补足该边界。建议 V3 把映射、观测阶和独立特征值对照纳入原始结果，验收时在 N=64→128 得到 1.95 至 2.05，且两算法频率相对误差之差低于 1e−10。只从小代数残差推断满足物理频率精度会判断错误。

相对三项参照，本实验独立核对了 Ainsworth/Wajid 长波混合中的适用网格，以及 Wess 单元质量与固定端消元；INF5620 的时间步与另一边界条件未进入本次方程。该反例也不能推断所有非均匀网格都只二阶。
