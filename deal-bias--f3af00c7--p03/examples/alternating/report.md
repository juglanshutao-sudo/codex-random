# 三家红牌数实验报告

输入牌序 `RBRBRBRBRBRB`。每家 4 张，只洗一次。
参数网格为 1/4, 1/2, 3/4。

- cyclic 使用 `ABCABCABCABC`。
- snake 使用 `ABCCBAABCCBA`。
- block 使用 `AAAABBBBCCCC`。

## 往返与循环的联合 TV 差

差值小于零时，往返更接近公平。

|起始牌序|q|往返减循环（精确值）|小数|
|---|---:|---:|---:|
|input|1/4|4718459/20185088|+0.233760|
|input|1/2|1115/7392|+0.150839|
|input|3/4|4718459/20185088|+0.233760|

rank.csv 给出联合 TV 及并列名次，seat_tv.csv 给出各席边际 TV。
worst.csv 列出每种模板在本次输入网格的所有最坏 q。原始计数和公平联合分布分别见 cut_counts.csv、joint.csv。
