# P02 独立方法与界面评审

审阅基线 `22a79a0d`，研究评审 B。先读两张截图，再检查模型与预登记，随后独立运行验证。状态为需修正退化矩阵的错误人数推荐。

## 界面盲审与实操

目标 .9、上限 24 时，两种屏宽都直接显示绿色 Relative · ranking 4，橙色 Absolute · agreement 23。虚线和实线可在图上交叉核查对应的人数趋势。手机的预设名称被截断，但结果在首屏可读。命令 `python tests/browser.py /tmp/rater-ref-b` 在 1280 和 390 像素宽度实际操作，默认 2/10，改参数后 4/23；负分量、无效输入隐藏结果和恢复均通过。

## 方法与实测

平衡完全交叉的两因素方差分解对应一次观测下的对象、评分者、交互与残差合并项。将负方差矩估计截零的选择在界面披露。G 的误差项只有剩余项，Φ 还包括评分者项，均按未来面板人数缩减。外推依赖未来评分者的可交换与独立；单一算例上的一致系数无法替代绝对分一致性的评估。

`node tests/boundaries.js` 和 `python tests/reproduce.py /tmp/rater-check-b` 通过作者现有验证。19 组样本、228 个评分人数的汇总中，发表算例 4 人的 G=0.9093155424、Φ=0.6200505476；用一致性系数替代绝对系数会高估 0.2892649948。以上不能覆盖下一种预登记里明确涉及的退化情形。

## 需修正：无法区分的对象被推荐 6 位评分者

```sh
node <<'JS'
const {study}=require('./model.js');
for(const matrix of [Array.from({length:15},()=>[0,1,4]),Array.from({length:3},()=>[.1,.2,.3])]){
  const r=study(matrix,20,.8);
  console.log(r.raw,r.curve[0].relative,r.crossings.relative,r.crossings.absolute);
}
JS
```

每个对象对应的整行完全相同，方差分解应给出 P=E=0，G 的分母为零；评分者间确有差异，所以 Φ=0。第一例得到 P=3.52170047e−32、E=5.28255070e−32，单人 G=0.4，系统推荐 6 人；绝对分阈值显示 above budget，实为零对象方差下无法达到。第二例得到 E=1.44444746e−34，排序显示 unreachable。两例的正确排序结果均为 undefined。错误影响用户是否可以区分对象的判断。建议用能保留重复行退化条件的稳定分解，并测试真正微小但非零的个体差异，不要全局清零小方差。复验应同时走 CLI 与网页，以上两组均禁出人数，绝对系数应保持零。

## 最终复验 · V4 · b8715679

首先查看 V4 两种屏宽截图。六行敏感性结果同时保留，超范围的奇数对象行带有独立原因，偶数行仍显示排名 1、绝对 3。实操 `python tests/browser.py /tmp/7ce-b-final/ui2`，桌面与手机默认样例改目标至 .9 后为 4、23；重复行显示 Undefined 与 Unreachable；发表算例和混合尺度的实际下载 CSV 与对应留档逐字节一致。

重新运行本报告中的整数、小数反例。两者均精确给出对象=0、残差=0，排名 undefined，绝对 unreachable，单人 G 为 null，Φ 为零。**原先推荐 6 人及 above budget 的问题关闭。** `node tests/degeneracy.js` 还验证一个真实微小的对象方差 3.23e−27，再缩放后的方差 1.51e−123，排名仍为 1。`node tests/boundaries.js` 通过无效参数、预算与子集失效隔离。`python tests/reproduce.py ../b-rater` 再现 19 组、228 行估计。`python tests/sensitivity.py ../b-sensitivity` 对 17 组输入、232 行与独立分数法逐次重新拟合，样例的全体 2/10、剔除第 4 位评分者 2/14、偶数对象 25/80、第一列全加四分 2/26 均一致。

独立更换极小值后复验 `sensitivity([[2**-470,2**-470,2**-470],[4,5,6],[2**-469,2**-469,2**-469],[1,1,2]])`。六个场景中，只有 Odd subject rows 的两项为 outside numeric range，其余五个场景仍可计算。该行为与全矩阵拟合可接受、子样本非零跨度低于支持下限的性质一致。V4 通过方法与界面复核；结果属于样本条件下的点估计及删样敏感性，仍须满足完整交叉设计和随机评分者前提。

## 增量复验 · V5 · 86b3fc60

精确阈值的人数判定通过。运行 `python tests/target_literals.py`，三对象两评分者累加样例在 0.8、8E−1、0.79999999999999999 时，绝对信度人数均为 2；提高至 0.80000000000000001 后人数为 3。CLI JSON 与敏感度 CSV 一致。查看 V5 双屏目标截图并运行 `python tests/browser.py /tmp/7ce-b-v5/browser`，两种宽度均可实际输入两种阈值并下载相应的 2 人、3 人结果。`python tests/reproduce.py /tmp/7ce-b-v5/reproduction` 的 19 组、228 行全部通过；公开六对象样例在 0.8 时保留 2/10 人。

独立使用 Python Fraction 分解公开矩阵，得到 P=23/9、R=236/45、E=367/360。分别以 k=1、2、4、11、83、199 处的 G 与 Φ 为 v，对每一个 v 生成 (floor(v×10⁴⁸)+d)/10⁴⁸，d 取 −1、0、1。将 36 个目标作为十进制字符串传入 `study(matrix,200,text)`，两种指标共 72 个阈值人数和直接穷举 k=1…200 的精确分数答案全部一致。

**保留一项精确导出的往返缺陷**。合法目标 `1e-255`、`1e-400` 的人数计算正确，但 JSON 的 targetDecimal 与 CSV 的 target 展开后分别为 257 和 402 字符，超过同一输入端 256 字符限制。将导出的文本原样用于重算会报错。可以保留紧凑的等价科学记数形式，以使输出可直接重放。项目目录可运行以下命令复核。

```sh
node - <<'JS'
const M=require('./model.js'),a=[[0,2],[2,4],[4,6]];
for(const t of ['1e-255','1e-400']){
 const r=M.study(a,20,t), csv=M.sensitivityCSV(M.sensitivity(a,20,t));
 const exported=csv.split('\n')[1].split(',')[4];
 console.log(t,r.targetDecimal.length,exported===r.targetDecimal,r.crossings.absolute);
 try{console.log(M.study(a,20,exported).crossings)}catch(e){console.log(e.message)}
}
JS
```

V5 已关闭 4/5 两侧目标的精度问题。上述往返问题影响科学记数目标的审计重放；需在下一份冻结版本核对两种导出原样回填的结果。

## 增量终审 · V6 · a4618eae

**V5 的精确重放缺陷已关闭。** 原样运行上节反例。`1e-255` 与 `1e-400` 的 JSON、CSV 均输出 6 字符，回填后排序和绝对信度仍各需 1 人。检查实现可见，展开为定点小数后若超过长度上限，就保存此前已通过语法、指数及长度检查的原字面；两条路径均表示同一分数。

实际运行 `python tests/target_roundtrip.py`、`python tests/target_literals.py`、`python tests/reproduce.py /tmp/7ce-b-v6/published` 及 `python tests/browser.py /tmp/7ce-b-v6/browser`。11 组往返、4/5 阈值邻域、既有 19 组 228 行及两种屏宽通过。界面能将下载 CSV 的目标原样再次提交。0.80000000000000001 的累加样例绝对人数仍为 3。

额外在公开六对象矩阵上，以 `node cli.js examples/published.csv 200 TARGET` 与 `node sensitivity.js examples/published.csv 200 TARGET` 同时跑 10 个合法目标，使用 Python Fraction 验证输入与导出的值相等，并对二次运行逐字段比较整个 JSON 和 CSV 全表。边界包括 1e−254（输出 256 字符）、1e−255、1e−400、带前置零和正号的 +000.00000011e−400、两种恰长 256 的小数（0. 后 253 个零再接 1，以及 0. 后 254 个 9），另有极长尾数配负指数。10 组均满足精确值一致与可重放。用公开算例分量 P=23/9、R=236/45、E=367/360 对所有目标逐人数穷举，两项人数均一致；目标 0.8 为 2/10，0.9 为 4/23。1e−401 与 257 字符输入分别被拒绝，符合说明。本次未发现待修问题。极小目标的图形近似数值仍可能下溢为零，精确判定及审计重放使用文本字段。
