# 三家红牌数实验报告

输入牌序 `RRRBRB`。每家 2 张，只洗一次。
参数网格为 1/2。

- cyclic 使用 `ABCABC`。
- snake 使用 `ABCCBA`。
- block 使用 `AABBCC`。

## 往返与循环的联合 TV 差

差值小于零时，往返更接近公平。

|起始牌序|q|往返减循环（精确值）|小数|
|---|---:|---:|---:|
|input|1/2|19/960|+0.019792|
|reversed|1/2|19/960|+0.019792|

rank.csv 给出联合 TV 及并列名次，seat_tv.csv 给出各席边际 TV。
worst.csv 列出每种模板在本次输入网格的所有最坏 q。原始计数和公平联合分布分别见 cut_counts.csv、joint.csv。
