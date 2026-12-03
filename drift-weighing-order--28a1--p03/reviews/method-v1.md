# 方法评审 · P03

独立评审人 `/root/method`。冻结提交 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。复核环境为 Linux 6.18.64 x86_64、CPython 3.12.14 标准库。以下命令从对应项目目录运行。

**结论：均匀时刻和 A 专属固定偏时下的主要结论通过；输出数值范围需标定。** 基线使用同一读数预算、同数 A/B 和同一种均值估计量。逐条霍纳代入与分组矩计算是两条不同算路，序列生成和时刻解析由两者共用。

`python3 -B -m unittest -v` 通过 5 项。`python3 -B experiments/sweep.py | sha256sum` 给出 `79b0053e5259e34cc5938c385be0f64b6a471d18da023621229c0ee1ac0be9a9`，与 150 条原始记录一致。本项目文件自 `7e840ea8` 起内容相同。

**独立检验。** 生成多项式在 x=1 的 m 阶导数给出首个非零归一化矩的精确值。另以显式时间戳表示“仅 B 切到 A 时晚 1/4”，初始 A 准时，检查实际操作对线性斜率 1 的影响。

```sh
python3 -B - <<'PY'
from weigh import analyze
from fractions import Fraction as F
from math import factorial
for m in range(2,7):
    c = {'m':m,'coefficients':[0,1]}
    r = analyze(c)
    expected = F((-1)**m*factorial(m)*2**(m*(m-1)//2),2**(m-1))
    assert r['moments'][m]['mean_difference']==expected
    s = r['order']
    ts = [str(i+F(1,4)*(i>0 and s[i-1:i+1]=='BA')) for i in range(len(s))]
    print(m, expected, analyze(dict(c,times=ts))['observed_bias'])
PY
```

三列实测依次为 `2 2 1/8`、`3 -12 1/8`、`4 192 5/32`、`5 -7680 5/32`、`6 737280 21/128`。这给出了固定 A 偏时和换件时才发生偏时的可复算区别。若制作下一组操作建议，可以给出一条此类显式时间戳样例。

**须处理的边界。** 方法接受任意长系数表，Python 3.12 默认整数转十进制最多 4300 位。以下合法 JSON 可完成精确计算，但序列化失败，退出 1。这个返回码在使用说明中表示证书不相等。

```sh
python3 -B - <<'PY'
import json,subprocess,sys
c={'m':2,'scheme':'abba','times':[10**18+i for i in range(4)],'coefficients':[0]*240+[1]}
p=subprocess.run([sys.executable,'-B','weigh.py','/dev/stdin'],input=json.dumps(c),text=True,capture_output=True)
print(p.returncode,p.stderr.splitlines()[-1])
PY
```

实测 `1 ValueError: Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit`。应标明可输出的数值范围并在超限时给出明确输入错误，或支持大分数的完整导出。验收应区分输入超限和证书失败两种情况。
