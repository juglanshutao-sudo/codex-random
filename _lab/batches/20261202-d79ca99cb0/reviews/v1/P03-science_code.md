# P03 · 独立方法与实现评审 B

批次 20261202-d79ca99cb0，冻结提交 `97116dd09eede742da78bb6a97c09d23a8f444c8`。目录 `tide-crest--d79ca99cb0--p03`。环境为 x86-64 Linux 6.18.64、Node.js 24.22.3。判定为主研究结果复现，页内导航会丢失当前实验条件，值得修正。

## 复现与独立核查

```sh
node tests/probe.cjs
node tests/model.cjs
node inspect.cjs 0.32 45 120 13 0 | cmp - evidence/example.json
node experiment.cjs /tmp/p03-independent
cmp /tmp/p03-independent/trials.csv evidence/trials.csv
cmp /tmp/p03-independent/summary.json evidence/summary.json
```

4/4 数值测试通过。评审中将实验写文件函数替换为内存逐字节比较，与上述临时目录方式等效。样例、768 行原始表和总结均一致。后两者 SHA-256 分别以 1d82baa523d6 和 7e219e27cedc 开头。输出 primary 为 19.444444 个百分点、峰时误差相对下降 0.982583、联合判定 false。

按海面方程单独求解析一阶导数，对 [1.6T,4.6T) 每 0.75 分钟括根，再二分 48 步，核对 4 个幅比 × 2 种增水条件的 82 个高低极值。所有个数和高低类型相符，相较程序的两分钟网格与抛物线细化，最大峰时差 0.05871 分钟。四种估算器共用观测，回归只接收 rows 和分潮数；名义频率已知，是明确的先验。极值配对按报告定义，命中极值均值与漏报、误报分开，共同高潮比较统一分母，避免用不同算法各自容易命中的事件作主对照。实验是回顾性重建，拟合使用缺口前后样本，压力组排除了异常项的模型基函数。

## B03 · 查看实验记录会重置正在比较的场景

index.html 页首链接的 href 为 #evidence，viewer.js 的 hashchange 对所有片段执行 restore 和 update(false)。用 Node vm 在最小 DOM 下实际运行 viewer.js，从 `#b=0.40&step=75&gap=0&surge=1&method=m4&zoom=0` 开始，再设置 location.hash 为 #evidence 并调用注册的 hashchange 处理器。幅比、间隔、断测、增水、方法、缩放从 [0.40,75,false,true,m4,false] 变成 [0.32,45,true,false,quadratic,true]。本沙箱内 Chromium 启动被 crashpad 的 socket 权限阻止，以上是实际控制器运行结果和 HTML 锚点审查。常规浏览器复验步骤为打开该带参数地址、点“实验记录”、回看控件与复制后的链接。

建议页内导航与状态编码共存，点击“实验记录”后应滚动到对应区域并保留选中条件，可刷新和分享同一场景。建议再把失配组拆为受扰动中心周期和两侧周期。M4 的 29/288 个错判由中心 19/96 和两侧 10/192 组成。原报告的 36/48 缺口真值命中中，36 个预测时刻也都在缺口内。这些分母可分清局部失配和全记录拟合对邻近周期的影响。
