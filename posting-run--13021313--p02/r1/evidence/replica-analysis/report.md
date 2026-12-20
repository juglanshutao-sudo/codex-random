# CLDR 法语检索实测汇总

固定 1948 个文档、3992 个词和 16 个查询，15 轮共 1440 次。逐次有序答案匹配记录均通过，计时样本通过页驻留核验的有 1440 次。

机器为 AMD EPYC 9V74 80-Core Processor，文件系统为 overlay /tmp，操作系统页长为 4096 字节。热态要求全部操作数文件页驻留，冷态要求全部不驻留。错误或页状态不满足的样本从时延和配对中排除。

## 全词表空间

|格式|词文件数|封装总字节|头与目录字节|负载字节|
|---|---:|---:|---:|---:|
|gap|3992|129603|111776|17827|
|fill|3992|141528|111776|29752|
|raw|3992|1085824|111776|974048|

本归档以文件清单记载的长度和摘要为依据。复跑索引二进制文件时可逐项核对其 SHA-256。

## 逐查询、逐格式时延

下表数字为已核验样本的 p50 / p95（微秒）。p50 取中位数，p95 取 nearest-rank（排序后的第 ceil(0.95n) 项，15 个样本时等于最大值）。破折号表示没有符合条件的样本。raw 为直接位图对照，采用相同 PR01 封装和查询路径。

|查询|实际词|命中|缓存|gap µs|fill µs|raw µs|符合条件数 gap / fill / raw|
|---|---|---:|---|---:|---:|---:|---|
|term-01|visage|146|hot|32.628 / 43.514|41.641 / 73.048|43.795 / 89.012|15 / 15 / 15|
|term-01|visage|146|cold|183.192 / 216.371|189.922 / 314.736|213.356 / 255.809|15 / 15 / 15|
|term-02|cœur|34|hot|21.502 / 68.081|26.228 / 28.442|29.904 / 79.979|15 / 15 / 15|
|term-02|cœur|34|cold|184.123 / 251.603|190.963 / 316.019|177.053 / 219.416|15 / 15 / 15|
|term-03|étoile|13|hot|18.217 / 104.996|24.427 / 28.732|25.958 / 56.113|15 / 15 / 15|
|term-03|étoile|13|cold|159.676 / 189.451|166.156 / 196.371|183.232 / 230.141|15 / 15 / 15|
|term-04|train|9|hot|17.466 / 48.462|19.338 / 49.734|25.799 / 60.469|15 / 15 / 15|
|term-04|train|9|cold|160.749 / 505.930|162.060 / 921.035|184.213 / 288.919|15 / 15 / 15|
|term-05|chat|12|hot|16.665 / 27.831|20.691 / 37.215|25.938 / 46.710|15 / 15 / 15|
|term-05|chat|12|cold|177.533 / 266.906|172.495 / 207.397|177.333 / 304.862|15 / 15 / 15|
|term-06|violon|1|hot|16.074 / 22.604|17.596 / 29.544|24.806 / 32.808|15 / 15 / 15|
|term-06|violon|1|cold|177.043 / 204.764|170.843 / 238.574|168.860 / 427.273|15 / 15 / 15|
|term-07|vélo|8|hot|17.926 / 26.780|22.093 / 59.167|26.559 / 32.328|15 / 15 / 15|
|term-07|vélo|8|cold|172.766 / 275.118|170.753 / 210.161|194.498 / 264.412|15 / 15 / 15|
|term-08|cactus|1|hot|16.685 / 20.801|17.196 / 24.076|24.377 / 92.117|15 / 15 / 15|
|term-08|cactus|1|cold|169.932 / 377.019|168.861 / 203.491|174.529 / 241.678|15 / 15 / 15|
|and-01|cœur AND battant|2|hot|36.064 / 43.124|41.371 / 160.018|50.585 / 100.649|15 / 15 / 15|
|and-01|cœur AND battant|2|cold|351.501 / 383.859|362.107 / 466.522|355.627 / 428.304|15 / 15 / 15|
|and-02|pomme AND verte|1|hot|29.634 / 35.132|33.550 / 67.550|46.198 / 85.056|15 / 15 / 15|
|and-02|pomme AND verte|1|cold|361.075 / 1106.735|344.270 / 498.359|330.870 / 419.052|15 / 15 / 15|
|and-03|ours AND polaire|1|hot|28.633 / 42.503|36.254 / 104.275|44.916 / 90.183|15 / 15 / 15|
|and-03|ours AND polaire|1|cold|346.093 / 446.632|392.792 / 606.108|356.088 / 518.483|15 / 15 / 15|
|and-04|chaussons AND danse|1|hot|29.574 / 50.595|35.763 / 69.323|45.547 / 55.242|15 / 15 / 15|
|and-04|chaussons AND danse|1|cold|311.211 / 402.526|316.129 / 374.185|339.693 / 494.833|15 / 15 / 15|
|and-05|brosse AND dents|1|hot|31.847 / 37.726|35.442 / 43.365|48.061 / 71.266|15 / 15 / 15|
|and-05|brosse AND dents|1|cold|342.458 / 537.967|328.808 / 384.389|339.152 / 414.404|15 / 15 / 15|
|and-06|boîte AND levé|2|hot|32.458 / 133.478|41.201 / 68.762|49.233 / 126.257|15 / 15 / 15|
|and-06|boîte AND levé|2|cold|350.329 / 377.980|333.494 / 957.450|349.768 / 392.141|15 / 15 / 15|
|and-07|camion AND pompier|4|hot|33.620 / 37.185|35.783 / 77.695|49.133 / 108.541|15 / 15 / 15|
|and-07|camion AND pompier|4|cold|330.420 / 462.315|337.510 / 428.525|335.077 / 425.781|15 / 15 / 15|
|and-08|pleine AND lune|2|hot|36.053 / 42.583|42.654 / 213.747|48.271 / 58.046|15 / 15 / 15|
|and-08|pleine AND lune|2|cold|323.370 / 868.327|356.298 / 508.654|361.376 / 623.484|15 / 15 / 15|

## 同轮比较

比值为 fill/gap。严格更快的票数只在同一轮、同一查询且两边均核验的样本上计算。至少 12 对、至少 80% 严格同向，且逐对比值的中位数 ≤0.9 或 ≥1.1，才记录该方向。未达门槛记为 unresolved。same / opposite 分别表示更省字节的格式与更快格式同向 / 反向。单次全表查询中两种压缩格式的目录长度相同，体积方向与逻辑读量方向恰好一致。

|查询|缓存|配对|fill 快 / gap 快 / 平|比值中位|描述性方向|空间更小|逻辑量更小|耗时对空间 / 逻辑|
|---|---|---:|---|---:|---|---|---|---|
|term-01|hot|15|1 / 14 / 0|1.2481|gap|fill|fill|opposite / opposite|
|term-01|cold|15|5 / 10 / 0|1.0208|unresolved|fill|fill|unresolved / unresolved|
|term-02|hot|15|2 / 13 / 0|1.2154|gap|fill|fill|opposite / opposite|
|term-02|cold|15|5 / 10 / 0|1.0288|unresolved|fill|fill|unresolved / unresolved|
|term-03|hot|15|1 / 14 / 0|1.2237|gap|gap|gap|same / same|
|term-03|cold|15|7 / 8 / 0|1.0134|unresolved|gap|gap|unresolved / unresolved|
|term-04|hot|15|4 / 11 / 0|1.1326|unresolved|gap|gap|unresolved / unresolved|
|term-04|cold|15|7 / 8 / 0|1.0147|unresolved|gap|gap|unresolved / unresolved|
|term-05|hot|15|4 / 11 / 0|1.1312|unresolved|fill|fill|unresolved / unresolved|
|term-05|cold|15|9 / 6 / 0|0.9254|unresolved|fill|fill|unresolved / unresolved|
|term-06|hot|15|5 / 10 / 0|1.0690|unresolved|gap|gap|unresolved / unresolved|
|term-06|cold|15|9 / 6 / 0|0.9931|unresolved|gap|gap|unresolved / unresolved|
|term-07|hot|15|3 / 12 / 0|1.2022|gap|gap|gap|same / same|
|term-07|cold|15|10 / 5 / 0|0.9617|unresolved|gap|gap|unresolved / unresolved|
|term-08|hot|15|7 / 8 / 0|1.0786|unresolved|gap|gap|unresolved / unresolved|
|term-08|cold|15|9 / 6 / 0|0.9819|unresolved|gap|gap|unresolved / unresolved|
|and-01|hot|15|1 / 14 / 0|1.1531|gap|fill|fill|opposite / opposite|
|and-01|cold|15|4 / 11 / 0|1.0333|unresolved|fill|fill|unresolved / unresolved|
|and-02|hot|15|4 / 11 / 0|1.2092|unresolved|gap|gap|unresolved / unresolved|
|and-02|cold|15|10 / 5 / 0|0.9523|unresolved|gap|gap|unresolved / unresolved|
|and-03|hot|15|2 / 13 / 0|1.1391|gap|gap|gap|same / same|
|and-03|cold|15|3 / 12 / 0|1.1522|gap|gap|gap|same / same|
|and-04|hot|15|3 / 12 / 0|1.1246|gap|gap|gap|same / same|
|and-04|cold|15|7 / 8 / 0|1.0136|unresolved|gap|gap|unresolved / unresolved|
|and-05|hot|15|0 / 15 / 0|1.1070|gap|gap|gap|same / same|
|and-05|cold|15|10 / 5 / 0|0.9872|unresolved|gap|gap|unresolved / unresolved|
|and-06|hot|15|1 / 14 / 0|1.2915|gap|gap|gap|same / same|
|and-06|cold|15|13 / 2 / 0|0.9523|unresolved|gap|gap|unresolved / unresolved|
|and-07|hot|15|5 / 10 / 0|1.1006|unresolved|gap|gap|unresolved / unresolved|
|and-07|cold|15|5 / 10 / 0|1.0441|unresolved|gap|gap|unresolved / unresolved|
|and-08|hot|15|1 / 14 / 0|1.1505|gap|gap|gap|same / same|
|and-08|cold|15|2 / 13 / 0|1.1152|gap|gap|gap|same / same|

## 原始位图对照与查询工作量

每格列出操作数完整文件字节 / 实际解码逻辑负载字节。两词 AND 合计两份文件，重复轮次和冷热复用相同索引。文件系统页与文档号页、每组排除数、纳秒级结果详见 CSV。

|查询|gap 字节|fill 字节|raw 字节|
|---|---:|---:|---:|
|term-01|176 / 148|81 / 53|272 / 244|
|term-02|67 / 39|60 / 32|272 / 244|
|term-03|45 / 17|55 / 27|272 / 244|
|term-04|38 / 10|40 / 12|272 / 244|
|term-05|42 / 14|36 / 8|272 / 244|
|term-06|30 / 2|32 / 4|272 / 244|
|term-07|39 / 11|40 / 12|272 / 244|
|term-08|30 / 2|33 / 5|272 / 244|
|and-01|98 / 42|93 / 37|544 / 488|
|and-02|63 / 7|74 / 18|544 / 488|
|and-03|64 / 8|75 / 19|544 / 488|
|and-04|66 / 10|77 / 21|544 / 488|
|and-05|71 / 15|83 / 27|544 / 488|
|and-06|80 / 24|87 / 31|544 / 488|
|and-07|71 / 15|79 / 23|544 / 488|
|and-08|87 / 31|93 / 37|544 / 488|

[全量查询统计](query-cells.csv) · [配对方向及票数](paired.csv)
