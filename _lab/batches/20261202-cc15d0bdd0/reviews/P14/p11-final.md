# P14 终审通过

评审者 p11，独立于 P14 作者。2026-12-03 UTC，Linux、Python 3.12.14，设置 PYTHONDONTWRITEBYTECODE=1。冻结提交 `54b98c66e088f80f2ee7daefad7420a43662ccf1`。用只读 `git ls-tree` 得到项目树 `d1c252cb446b6370bf0450dd2ac452aacc0b976e`。在 /tmp/p11-clock-final 下复制项目，逐对象重算该树的 SHA-1 并核对相同。阅读新版 README、clock.py、machine.py、causal.py 和新增回归用例，仅在临时目录运行。

## 上次两项缺陷

- 用 V1 审查时保存的原始反例运行 `python clock.py run /tmp/p11-clock-review/ordered.lus --inputs /tmp/p11-clock-review/ordered.json`。第一拍输入键顺序 right、left，第二拍相反。现在两行依声明顺序为 left/right/delta = 9/2/7、14/3/11，错列已修复。
- 在 Python 导入 compile_node、Machine，运行 `m=Machine(compile_node('node c(x:int) returns(y:int); let y=x; tel')); d={'x':5}; a=m.step(d); d['x']=99; b=m.step(d); d.clear()`。保存的 a.inputs 为 {'x':5}、b.inputs 为 {'x':99}，对应输出各为 5 和 99。历史输入可变引用已修复。

## 独立的跨拍反例

在副本上级目录建立 witness.lus，严格保留下列行号。在 witness.json 写五拍对象，x 为 4、7、11、13、17，g 依次真、假、真、假、真，并交替 JSON 键序。

```lustre
node witness(x:int;g:bool) returns(y:int;hold:int);
let
 y = pre (if pre g then x + pre x else -3);
 hold = 0 -> (pre hold + y);
tel
```

实际运行命令如下。

```sh
python clock.py run ../witness.lus --inputs ../witness.json --strict --json > ../result.json
for t in 0 1 2 3 4; do
  python clock.py why ../witness.lus --inputs ../witness.json --stream y --at "$t" --json > "../why-$t.json"
done
python clock.py why ../witness.lus --inputs ../witness.json --stream hold --at 4 --json > ../hold.json
python clock.py why ../witness.lus --inputs ../witness.json --stream y --at 5
```

逐份重新 json.load，以 root 定位值，从 facts 中取 operation=input 的全部叶，与手算的确切叶集合断言相等。实测 y 依次为空洞 3:6、空洞 3:14、11、−3、24。t=0 的起源是外层延迟尚无前拍，t=1 的起源是内层条件延迟的首拍。前两查询均无输入叶。t=2 的叶恰为 g@0、x@1、x@0；t=3 只出现 g@1=false；t=4 的叶恰为 g@2、x@3、x@2。即使 g@3 和 g@4 已经变化，解释仍沿正确旧条件取值。hold@4 的解释可追到 hold@3、2、1 的同一空洞与 hold@0 的初值 0。严格运行返回 1，越界查询返回 2 并报告轨迹只有 5 拍。

## 正常流程与结论

`python clock.py demo` 完成；`python clock.py check examples/phases.lus` 得 initial b→a / later a→b；`python clock.py check examples/cycle.lus` 返回 2 并定位 4:15。运行 `python clock.py run examples/pickup.lus --inputs examples/run.json --registers --json > ../pickup.json`，重新打开 JSON 得 shown 为 −1、−1、13、−1、34。`python test_clock.py` 的 18 项测试通过。`python experiment.py > ../experiment.json` 复得窗口匹配 16/16、重排匹配 6/6。

两项 V1 缺陷经原反例关闭，V3 的反向解释通过独立构造的跨拍、条件、空洞与反馈核定。就文档限定的基础时钟和 int/bool 子集，建议通过此次终审，无待修阻断项。大拍号的历史保留成本是文档已说明的边界，未进行全量 Lustre 语言或极限性能对照。
