# P01 问题与文献独立评审 · V1

评审者 `/root/review_theory`，批次 20261202-9b6d7c，2026-12-02。冻结提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `12793f86602d388d1bc7d11550509358852830c7`。Linux x86_64，Python 3.12.14。按 git ls-tree 和 git hash-object 逐文件核对基线后，在 /tmp/theory-9b6d7c 下的独立副本运行。

## 判定与承诺

两类不可区分性都有明确的否定条件。给定任一面板，出现一个不同的有限域维数即可推翻该对见证。按 PROTOCOL 取 d 从 1 至 120，分别加上 2、3、5、7，重算得 3540、1940、1300、957 对碰撞，最后一个面板先碰到 (2,4)。实验中的 13.4% 只描述该有限族。对任意素数均无法区分 d=2 与 d=4 则有独立证明，d₂ 的模 p 秩只由 p 是否整除 d 决定。

## 核对原文

Hatcher 例 2.40 以环和给定次数的附着构造 Moore 空间，例 2.50 比较不同系数下实射影空间的同调。定理 3A.3 的短正合列将当前维的张量项置于左端，上一维的 Tor 置于右端，其适用条件是自由阿贝尔链群。Sage 的 homology 示例将实射影平面的约化零维与普通零维区分，Maxim 例 3.2.2、5.3.17 则可交叉核对克莱因瓶的附着字和两条莫比乌斯带的计算。文档中 bᵢ 表示 Hᵢ 在有理系数下的维数，单个边界矩阵的有理秩另在 JSON 中给出。[Hatcher，定理 3A.3](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf#page=273) · [Sage，homology](https://doc.sagemath.org/html/en/reference/topology/sage/topology/cell_complex.html#sage.topology.cell_complex.GenericCellComplex.homology) · [Maxim，Klein Bottle](https://people.math.wisc.edu/~lmaxim/topbookf.pdf#page=98)

## 独立复核与改进

在导出副本运行 `python -B -m unittest -q` 得 8 tests OK；`python -B experiment.py --limit 120 --primes 2 3 5 7 --out review-run` 后重新读取 panels.csv，面板类别数依次为 2、4、8、15，总分母均为 7140。

现有最小反例的两个群总阶不同。若课堂提问者另知群阶，Z/2 与 Z/4 可立即分开，不能用这对例子回答加强后的问题。补充探针以相同的 cells=(1,2,2)、零 d₁ 及 d₂=diag(2,8)、diag(4,4) 写两份 JSON，运行 `python -B shadow.py a.json --compare b.json --primes 2 3 5 7`。实得 F₂ 维数 (1,2,2)，各奇素数维数 (1,0,0)，末尾 True、False。两群皆有 16 个元素，前者有 8 阶元，后者的元素阶至多为 4。这是可直接加入范例的更强边界；原预注册命题通过。另可将 PROTOCOL 的 M(p,1) 明写为 M(ℤ/p,1)，与 Hatcher 的群参数记号相同。
