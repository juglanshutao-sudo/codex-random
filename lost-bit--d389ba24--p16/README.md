# 失位字 · Lost Bit

已知一个二元字在传输时恰好掉了一位。你知道原长度、所属码类以及剩下的位。这里可以找回完整的字，还可以问一个更细的问题：原来掉的是第几位？例如“111”还原成“1111”时，四个位置都说得通。工具会给出全部可能位置，并让别人用一个独立的检查器复核。

## 动手走一圈

Python 3.10 以上，无第三方依赖。在此目录执行以下命令。位置从 1 起算，枚举序号从 0 起算。

```sh
python vt.py size 4 0
python vt.py encode 4 0 1
python vt.py decode 4 0 011 > receipt.json
python vt.py verify receipt.json --expect 4 0 011
python vt.py rank 4 0 0110
python vt.py decode 4 0 111
python vt.py decode 1 1 ''
```

第一步返回 4，第二步选择字典序第 1 号字 0110。模拟删除其末位得到 011。解码命令给出原字、缺失位、所有可行位置的闭区间及校验算术。将恢复的 0110 送回 rank，得到原来的序号 1。这里的 `--expect` 从接收方提供原长度 4、码类 0 和接收字 011，将三项与证书记载逐项比对。长度 1 的示例展示空串的传递方式。[可直接校验的样例](evidence/example.json)

## 怎样定位缺位

VT 类由长度 n 和余数 a 确定，其中 a 从 0 到 n。将每个 1 的位置相加，对 n+1 取模即得到码类。对接收字 y，令 w 是其 1 的个数，d 是目标余数减去当前加权和后对 n+1 取到的最小非负剩余。

* 若删除了 0，原加权和值与当前值之差等于它右侧的 1 数，所以 d ≤ w。插入点左侧应有 w−d 个 1。
* 若删除了 1，差值为原位置加上右侧的 1 数，正好是 1+w+左侧的 0 数，所以 d > w。插入点左侧应有 d−w−1 个 0。

两个差值范围共同覆盖 0 到 n。每个可行插入位置都被相邻的反比特限定在同一段内；在这段的任一位置插入相同比特都产生同一字。解码耗时 O(n)，证书用首尾表示连续位置。verify 重算综合征、删除结果、算术和最大等位段，无需复用解码决策。

## 怎样构造一整个码类

后缀动态规划记录从位置 i 到末尾组成各剩余综合征 r 的字数。末尾空后缀只贡献余数 0，计数为 1。位置 i 可填 0 或 1，因此把下一行 r 与 (r−i) mod (n+1) 的计数相加。按字典序编码整数时，先查填 0 的子树大小，跳过它时扣掉对应计数；逆向累计跳过量即可求序号。预计算需要 O(n²) 个任意精度整数，建表后单次查询需要 O(n) 次计数操作。枚举编解码支持 n≤256；直接纠删不需要建表。接受 a 的可信来源和“恰好一位删失”为前提。换位、替换、两次删失和码类错误可能生成无关的合法输出。

## 在另一个接收端复核

V2 增加了独立输入核对。设通道记录给定原长度 7、余数 2、接收字 001110。第一份证书恢复 0011110，可能删除的位置是第 3–6 位。随附的另一份证书用相同接收字、余数 3 得到 0011101，第 7 位是唯一可能位置。两份证书里的算术各自成立。对第二份指定接收端的余数 2，验证器会以退出码 2 报告输入不匹配。[另一份证书](evidence/other-class.json) · [V2 对照](evidence/v2.txt)

```sh
python vt.py decode 7 2 001110 > received-seven.json
python vt.py verify received-seven.json --expect 7 2 001110
python vt.py verify evidence/other-class.json
python vt.py verify evidence/other-class.json --expect 7 2 001110
```

## 只数码字时能算多长

V3 的 `size` 用 n+1 的奇因子和 Ramanujan 和直接算精确类大小，支持原长度 1–10000。`encode` 和 `rank` 仍须建后缀计数表，支持 1–256。运行 `python vt.py size 10000 7` 得到 3007 位十进制整数。自动测试逐个比较 n=1–48 及 80、224、242、256 时所有余数与后缀表的总数，还验证了 n=999 时所有码类之和等于 2⁹⁹⁹。大数输出可按结果字段的十进制 ASCII 数字核对 SHA-256。[7 项测试和四个长码摘要](evidence/v3.txt)

## 验证与参照

V0 用纯枚举逐字逐位删除来检查码球能否区分源字。n=1…11 的每一个（余数，残字）都只对应一个原字；最长的等价位置段可达 n。V1 增加线性恢复、独立证书验证、组合计数及双向枚举编码。自动测试比较了全部原字的所有物理删除位置、1…9 位所有字典序号、被篡改的证书、空串和 256 位末端序号。在 Python 3.12.14 上运行 `python oracle.py` 和 `python -m unittest -v` 可复核。[V0 输出](evidence/v0.txt) · [V1 测试记录](evidence/tests-v1.txt)

* 实读 Sloane 综述第 2 节的综合征差分证明与码类大小表，据以检查位次、两分支边界与 n=4 实例。这里增加可移交的区间证书和字典序映射。[On Single-Deletion-Correcting Codes](https://neilsloane.com/doc/dijen.pdf)
* 实读 Chandak 的 VT_codes 使用文档，其接口同时支持 q 元字母、插入与删除、系统编码；本项目只处理二元单删，提供整个指定余数类的可逆序号及全部候选删除位置。未运行该项目或复用其代码。[VT_codes](https://github.com/shubhamchandak94/VT_codes/)
* 实读 Error Correction Zoo 对 VT 码的条目，核对所属编辑信道及构造。该图谱涵盖非二元变种与其他信道，本工具将理论条件落实为可重开的二元单删见证。[Varshamov–Tenengolts code](https://errorcorrectionzoo.org/c/vt_single_deletion)

批次 20261201-d389ba24，槽位 P16，负责人 /root/p16。实现、测试和证书样本为本批原创。

[独立评审记录](reviews/) · [版本与交付状态](project.json)
