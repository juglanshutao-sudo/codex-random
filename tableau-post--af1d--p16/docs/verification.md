# 版本核验

## V2 · 同长度的不同子序列见证

独立评审在 V1 的九字母邮件样例发现：将最长弱增位置 [2,4,5,8] 换为 [2,4,5,6] 时，保存的证书遭拒。后者选择 A,B,B,D，长度仍为 4。原因是校验器把生成器选择的特定索引直接当作规范答案。

新校验器保留对增长坐标和形状的精确检查，独立求最优长度，并按定义验索引和符号。复核时同步把最长严格降位置换为 [1,4,7]，选中 C,B,A，同样合法。向两个独立进程传入这份替代证书，真实输出如下。

```text
verify 0 {"valid": true, "length": 9, "shape": [4, 3, 2], "saved_certificate_checked": true, "word_compared": false}
reverse 0 ["C", "A", "C", "B", "B", "D", "A", "C", "A"]
```

复跑 `python3 -B -m unittest discover -s tests -v`，V2 共 13 项通过。新增反例覆盖索引乱序、重复与越界位置、布尔数、浮点数、长度不足、破坏严格降、坏增长顺序及空词。用 `python3 -B -m unittest discover -s tests -p test_certificate.py -v` 单独复核。


## V3 · 构造并复算 Knuth 变换链

Magma 的双词例保留了同 P 不同 Q 的结果，SymCat 进一步给出了两条带弱不等式的局部变换及行读代表元。V3 在命令行提供具体变换步骤。固定一个词，按原顺序处理前缀，把已处理部分维持为对应表从底行向上逐行读出的词。某行的携带值 x 顶替 b 时，先用 K2 将 x 经行尾移到 b 后面，再用 K1 将 b 移到本行最左端；b 由此到达下一行在读词中的右邻位置。这保持了前缀的行读形式。对两份词做相同处理，到达共同代表元后反向走第二条链即可连接两词。

```sh
python3 -B post.py knuth examples/same-p-a.json examples/same-p-b.json --moves
python3 -B -m unittest discover -s tests -p test_knuth.py -v
```

第一条命令实际输出为：

```json
{"equivalent": true, "shape": [2, 1], "normal_word": ["wax", "ink", "seal"], "moves": [[1, "K1"]]}
```

枚举 3,280 个三字母词的测试用独立实现逐个窗口核对 K1/K2 不等式，再实际交换数组元素，最终逐项比对 P 的行读词。另对全部 729 个长 6 的词与其类别内滚动选取的另一成员生成双向连接，重放至指定目标。完整套件 17 项通过。对于不同类别，回归另验证同形不同值、空表不同形的反例坐标。
