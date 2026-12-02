# 素数证词 · Prime Affidavit

用一份可复算的 JSON 证明某个整数是素数。构造端只需掌握足够多的 `n−1` 因子。接收方带走 `verify.py` 和证书，自行输入预期检验的整数即可。两个脚本只用 Python 3.9+ 标准库。

## 实际样本

AtCoder Library 的卷积默认模数是 998244353，接口要求模数为素数。在本例中 `n−1 = 2²³ × 119`。取 `F = 8388608` 已足够大，只用一个底数 3 和一个基例 2 就能验证素性。该文件证明模数素性，卷积实现所用单位根的阶另需验证。[AtCoder 卷积接口](https://atcoder.github.io/ac-library/production/document_en/convolution.html)

```sh
python3 build.py 998244353 --trial 2 > modulus.json
python3 verify.py 998244353 modulus.json
# Verified prime 998244353
python3 verify.py 23 examples/23.json
python3 verify.py 561 examples/561.json
```

生成器返回码 0 表示有素数证明或合数见证。返回码 3 表示搜索未定，JSON 记录当前进度。返回码 2 表示命令参数无效。核验返回码 0 表示证据成立，1 表示证据被拒绝，错误包含失败的 JSON 节点位置。拒绝证书后，候选数的素性仍需另行判断。

```sh
python3 build.py 211 --trial 2             # F=2, R=105, minimum_F=15
python3 build.py 211 --trial 3 --hint 7    # 递归核验提示，得到素数证明
python3 build.py 97 --trial 2 --bases 2    # 已知 F=32，底数 2 和 3 都无效
python3 verify.py 101 examples/97.json    # 目标错配，返回 1
```

## 证书与边界

每个素数节点保存候选数、乘积 `F`、余因子 `R` 和若干不同的因子。每条边的 `q,e,a,proof` 分别是素因子、重数、见证底数及该因子的递归证明。唯一的公理节点是 `{"n":2}`。核验器从子证明复算 `F = ∏qᵉ`，验证 `n−1 = FR`、`F² > n`，并逐个检查

```text
a^(n−1) mod n = 1
gcd(a^((n−1)/q) mod n − 1, n) = 1
```

对任一素因子 p | n，这些条件保证相应底数模 p 的阶含有所需 q 的幂次。因此 F 整除 p−1，任一 p 都大于 √n，排除了合数。每个 q 可以使用自己的底数。合数文件提供严格介于 1 与 n 之间的整除因子或 Fermat 反例底数。561 在底数 2 的 Fermat 等式成立，示例文件给出可逐项验证的因子 3。

构造接受 2 至 2¹²⁸−1。默认每次试除扫描上限 1000，每个 q 最多测试 64 个底数，自 2 顺序尝试，递归调用上限 512。各上限分别可设为 0–100000、0–256、1–512。扫描达到剩余数平方根时可直接提名余因子，所有提名仍须递归证明。可重复给出 `--hint` 指定根节点 `n−1` 的候选因子，至多 128 个；非因子属于输入错误。合数提示不会成为已证素因子。资源不足时，回执给出已证因子、余因子、整数门槛与加法短缺量。核验器限制 256 KiB、512 节点和 128 层深度。大数 JSON 应使用精确整数解析器。

## 核查与版本记录

```sh
python3 -m unittest -v
python3 evidence/v0_probe.py
```

- V0 独立枚举 3–600。试因子上限 7、见证底数 2–16 时签发 53 个结果，错签 0 个。341、561 均通过弱化到仅底数 2 的 Fermat 检查。脚本与原始数据存于 [evidence](evidence/v0.json)。
- V1 的完整路径包含生成、交换和独立核验。对 2–4096 的每个整数与独立筛法对照，另测伪叶、重边、坏底数、篡改乘积、指数、余因子、严格平方界和目标错配。核验器与实际模数证书复制进一个空目录后以隔离模式运行。[实测输出](evidence/v1-tests.txt) · [实例文件](examples/)

## 参照与来源

- FLINT 的 Primality proving 文档定理 1 给出每个 q 可用独立底数的版本与逐素因子阶的论证。本实现采用该处的严格平方界。FLINT 同页还介绍扩展判据与 ECPP，此处采用单一 n−1 判据。[定理及证明](https://flintlib.org/doc/algorithms/number-theory/primality-proving.html)
- HAC 第 4 章 Fact 4.40 给出了部分分解、模幂、gcd 与素因子同余类的联系。章末注记讨论分因子选择底数；书中还有更弱的门槛与其他构造方法。[作者提供的章节，页 144、166](https://cacr.uwaterloo.ca/hac/about/chap4.pdf)
- PARI 的 `primecertisvalid` 示例先验证 ECPP 证书，再扰动一个整数并复验失败。测试采用同一交换与篡改工作流程。本项目文件使用在此定义的 Pocklington JSON，PARI 的证书编码另有规范。[PARI 官方示例](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#primecertisvalid)

代码、测试和示例由本项目编写，依据公开数学定理，使用 [MIT 许可证](LICENSE)。
