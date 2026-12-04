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
|term-01|visage|146|hot|31.677 / 45.518|39.368 / 76.112|43.435 / 998.705|15 / 15 / 15|
|term-01|visage|146|cold|179.556 / 228.359|188.329 / 332.523|214.047 / 368.370|15 / 15 / 15|
|term-02|cœur|34|hot|20.550 / 27.090|25.217 / 31.717|27.711 / 34.941|15 / 15 / 15|
|term-02|cœur|34|cold|172.866 / 313.996|193.326 / 428.134|184.022 / 404.109|15 / 15 / 15|
|term-03|étoile|13|hot|17.486 / 37.726|24.617 / 53.519|25.879 / 47.120|15 / 15 / 15|
|term-03|étoile|13|cold|159.596 / 693.733|161.409 / 627.505|178.164 / 612.563|15 / 15 / 15|
|term-04|train|9|hot|15.303 / 27.861|21.021 / 200.577|23.394 / 57.895|15 / 15 / 15|
|term-04|train|9|cold|174.509 / 567.111|157.454 / 565.258|156.772 / 429.236|15 / 15 / 15|
|term-05|chat|12|hot|15.823 / 27.691|17.856 / 22.753|25.868 / 32.368|15 / 15 / 15|
|term-05|chat|12|cold|150.133 / 211.463|165.946 / 392.762|158.675 / 282.919|15 / 15 / 15|
|term-06|violon|1|hot|14.011 / 21.322|15.984 / 45.988|22.464 / 25.808|15 / 15 / 15|
|term-06|violon|1|cold|153.358 / 275.458|152.596 / 315.668|167.559 / 274.077|15 / 15 / 15|
|term-07|vélo|8|hot|16.455 / 27.862|19.089 / 30.666|24.176 / 34.872|15 / 15 / 15|
|term-07|vélo|8|cold|159.747 / 277.276|152.226 / 661.955|172.415 / 294.055|15 / 15 / 15|
|term-08|cactus|1|hot|14.531 / 18.787|15.624 / 35.192|23.154 / 63.043|15 / 15 / 15|
|term-08|cactus|1|cold|150.743 / 181.709|153.768 / 220.797|184.483 / 1165.798|15 / 15 / 15|
|and-01|cœur AND battant|2|hot|33.509 / 87.609|39.299 / 52.538|49.463 / 105.256|15 / 15 / 15|
|and-01|cœur AND battant|2|cold|312.684 / 437.589|323.259 / 388.005|336.358 / 512.610|15 / 15 / 15|
|and-02|pomme AND verte|1|hot|28.101 / 100.750|31.787 / 157.583|44.086 / 187.037|15 / 15 / 15|
|and-02|pomme AND verte|1|cold|312.363 / 455.865|304.822 / 426.302|327.185 / 540.011|15 / 15 / 15|
|and-03|ours AND polaire|1|hot|28.542 / 56.514|31.687 / 88.732|44.456 / 49.193|15 / 15 / 15|
|and-03|ours AND polaire|1|cold|305.362 / 799.610|346.403 / 570.931|327.665 / 421.074|15 / 15 / 15|
|and-04|chaussons AND danse|1|hot|28.071 / 32.088|32.157 / 51.156|44.026 / 83.994|15 / 15 / 15|
|and-04|chaussons AND danse|1|cold|311.431 / 1396.430|309.489 / 453.903|328.757 / 454.684|15 / 15 / 15|
|and-05|brosse AND dents|1|hot|29.674 / 37.255|33.079 / 39.048|44.937 / 65.668|15 / 15 / 15|
|and-05|brosse AND dents|1|cold|312.623 / 379.943|325.373 / 795.920|326.664 / 429.406|15 / 15 / 15|
|and-06|boîte AND levé|2|hot|30.895 / 38.728|37.606 / 89.824|46.209 / 99.047|15 / 15 / 15|
|and-06|boîte AND levé|2|cold|289.889 / 420.153|317.160 / 397.700|339.353 / 464.228|15 / 15 / 15|
|and-07|camion AND pompier|4|hot|30.996 / 121.570|34.311 / 39.949|45.377 / 105.907|15 / 15 / 15|
|and-07|camion AND pompier|4|cold|305.143 / 479.100|317.370 / 763.356|314.767 / 440.833|15 / 15 / 15|
|and-08|pleine AND lune|2|hot|31.837 / 38.848|39.929 / 49.484|46.860 / 83.854|15 / 15 / 15|
|and-08|pleine AND lune|2|cold|298.742 / 626.228|334.976 / 386.413|332.343 / 885.773|15 / 15 / 15|

## 同轮比较

比值为 fill/gap。严格更快的票数只在同一轮、同一查询且两边均核验的样本上计算。至少 12 对、至少 80% 严格同向，且逐对比值的中位数 ≤0.9 或 ≥1.1，才记录该方向。未达门槛记为 unresolved。same / opposite 分别表示更省字节的格式与更快格式同向 / 反向。单次全表查询中两种压缩格式的目录长度相同，体积方向与逻辑读量方向恰好一致。

|查询|缓存|配对|fill 快 / gap 快 / 平|比值中位|描述性方向|空间更小|逻辑量更小|耗时对空间 / 逻辑|
|---|---|---:|---|---:|---|---|---|---|
|term-01|hot|15|0 / 15 / 0|1.2508|gap|fill|fill|opposite / opposite|
|term-01|cold|15|2 / 13 / 0|1.0970|unresolved|fill|fill|unresolved / unresolved|
|term-02|hot|15|2 / 13 / 0|1.2271|gap|fill|fill|opposite / opposite|
|term-02|cold|15|5 / 10 / 0|1.1019|unresolved|fill|fill|unresolved / unresolved|
|term-03|hot|15|1 / 14 / 0|1.4096|gap|gap|gap|same / same|
|term-03|cold|15|8 / 7 / 0|0.9769|unresolved|gap|gap|unresolved / unresolved|
|term-04|hot|15|1 / 14 / 0|1.2660|gap|gap|gap|same / same|
|term-04|cold|15|10 / 5 / 0|0.8889|unresolved|gap|gap|unresolved / unresolved|
|term-05|hot|15|1 / 14 / 0|1.1399|gap|fill|fill|opposite / opposite|
|term-05|cold|15|3 / 12 / 0|1.1512|gap|fill|fill|opposite / opposite|
|term-06|hot|15|1 / 14 / 0|1.1386|gap|gap|gap|same / same|
|term-06|cold|15|8 / 7 / 0|0.9779|unresolved|gap|gap|unresolved / unresolved|
|term-07|hot|15|2 / 13 / 0|1.2013|gap|gap|gap|same / same|
|term-07|cold|15|8 / 7 / 0|0.9600|unresolved|gap|gap|unresolved / unresolved|
|term-08|hot|15|4 / 11 / 0|1.0835|unresolved|gap|gap|unresolved / unresolved|
|term-08|cold|15|6 / 9 / 0|1.0251|unresolved|gap|gap|unresolved / unresolved|
|and-01|hot|15|2 / 13 / 0|1.1469|gap|fill|fill|opposite / opposite|
|and-01|cold|15|8 / 7 / 0|0.9932|unresolved|fill|fill|unresolved / unresolved|
|and-02|hot|15|3 / 12 / 0|1.1517|gap|gap|gap|same / same|
|and-02|cold|15|6 / 9 / 0|1.0473|unresolved|gap|gap|unresolved / unresolved|
|and-03|hot|15|3 / 12 / 0|1.1053|gap|gap|gap|same / same|
|and-03|cold|15|3 / 12 / 0|1.0661|unresolved|gap|gap|unresolved / unresolved|
|and-04|hot|15|0 / 15 / 0|1.1403|gap|gap|gap|same / same|
|and-04|cold|15|8 / 7 / 0|0.9909|unresolved|gap|gap|unresolved / unresolved|
|and-05|hot|15|1 / 14 / 0|1.1231|gap|gap|gap|same / same|
|and-05|cold|15|5 / 10 / 0|1.0705|unresolved|gap|gap|unresolved / unresolved|
|and-06|hot|15|1 / 14 / 0|1.2897|gap|gap|gap|same / same|
|and-06|cold|15|7 / 8 / 0|1.0014|unresolved|gap|gap|unresolved / unresolved|
|and-07|hot|15|3 / 12 / 0|1.1241|gap|gap|gap|same / same|
|and-07|cold|15|4 / 11 / 0|1.0723|unresolved|gap|gap|unresolved / unresolved|
|and-08|hot|15|0 / 15 / 0|1.2180|gap|gap|gap|same / same|
|and-08|cold|15|5 / 10 / 0|1.0755|unresolved|gap|gap|unresolved / unresolved|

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
