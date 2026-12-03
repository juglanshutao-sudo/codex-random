# P05 · 木芯余量完整独立评审

独立评审 /root/referee_a，2026-12-02。普通项目，核查主操作、输入失败、持久化、数据、工艺限制。基线 001f0d8f，操作目录 /tmp/7ce-freeze/v1/P05。

## 数据与流程

逐项核查 USDA 第 13 章表 13–5 的七种木材、十四个径/弦向系数，均与 season.py 相符；公式 13–3 的 232 mm 白冷杉在 8%→11% 结果约 233.7 mm，使用范围 6%–14%。Tradefox 静态框槽计算区分每侧与总余隙。项目反解出的区间依赖固定框口、中心定位以及横纹方向；精确分数用于格点计算，不能消除实物误差。[USDA 第 13 章，pp. 13–16/17](https://research.fs.usda.gov/download/treesearch/62261.pdf) [Tradefox 框槽](https://tradefoxapp.com/calculators/carpentry/panel-in-a-grooved-frame/)

`python -B verify.py` 全部通过：四组工票/JSON、36 组设计共 2286 个刻度、10 组坏输入。独立从 stdin 调 CLI，把四种案例的 ticket 和 JSON 保存到 /tmp/7ce-refa-p05，重新打开并与冻结样本逐字节核对。可用以下命令复验。

```sh
for name in cabinet inch no-mark shallow; do
  python -B slot_season.py - < examples/$name.json > /tmp/refa-$name.txt
  python -B slot_season.py - --format json < examples/$name.json > /tmp/refa-$name.json
  cmp /tmp/refa-$name.txt evidence/$name.txt && cmp /tmp/refa-$name.json evidence/$name.json
done
python -B verify.py
```

公制例允许 410.5–413 mm 共六格，推荐 412；实测 410 mm 失败。将已测宽改为 412.01，返回 passes=true、on_grid=false，能区分已制成的离格工件和锯切刻度。把全部输入长度乘以 5/127 改为英寸，从 JSON 重读后仍有六格、推荐 2060/127 in，干季试切左边缺量 67/12700 in，与公制严格等价。重复键、空对象及 null 均返回退出码 2，stdout 为空、stderr 给出原因。两个不可行案例能分别识别连续区间冲突和缺少格点。

## 现场装配反例

```sh
python -B - <<'PY'
import json,subprocess
j=json.load(open('examples/cabinet.json'))
j.update(frame=dict(opening=500,left=8,right=8),fit=dict(engagement=5,clearance=1),
         tolerance=dict(opening=0,groove=0,cut=0),moisture=dict(dry=6,shop=14,wet=6),
         increment='1/2')
j.pop('trial')
p=subprocess.run(['python','-B','slot_season.py','-','--format','json'],
                 input=json.dumps(j),capture_output=True,text=True)
r=json.loads(p.stdout)
print(r['status'],r['recommendation']['cut'])
PY
```

输出 feasible、522 mm。车间 14% 时，两个槽底间总宽 516 mm，522 mm 的居中板两侧各穿过槽底 3 mm。季节要求确实在 6% 达标，程序却只把季节 PASS 印在下料工票上。工票允许车间含水率在季节区间以外，此时当场装配有实际歧义。建议明确判定涵盖的环境，并显示车间物理可装配性或提醒须调湿后合框。若产品定义采用当场装配，复验还应覆盖车间比干季更干导致咬合不足、车间与季节重合、等号恰好成立及两种单位。此评审未进行实木制作或长期观测。

## 冻结版最终复验 · 2026-12-03

提交 ba5e5d6e，工作目录 /tmp/7ce-freeze/v3/P05。独立从 stdin 经 slot_season.py 运行 shop-wet、relocate-trial 例，并重新解析输出 JSON；`python -B verify.py` 另验证七份可保存、重开的工票/JSON 均与发布件逐字一致。

初审原例的现行结果是 infeasible_continuous，装配日连续上界 514 mm，522 mm 试板在车间左槽的 clearance_min=-3 mm、clearance_margin=-4 mm，与实际 516 mm 槽底间距一致。验证同时覆盖车间比季节更干时控制下界、比季节更湿时控制上界、公英制转换、三含水率相同及 514 mm 单格等号成立。

对新增定位功能，我用 examples/relocate-trial.json，经 CLI 把 centering.offset 依次改为 -0.756201、-0.7562、-0.3938、-0.393799 mm，实测试板 passes 依次为 false、true、true、false。两侧闭区间端点均成立，无需显示舍入决定临界点。独立坐标角点程序共检验 2286 个旧刻度、252 个新刻度和 18 组端点，沿用的 400 mm 柜门在 ±0.5 mm 漂移下剩两个合格刻度。

**最终判定：通过。** 装配日未校验的缺陷关闭。建议值依赖指定中心偏差确能由工装维持，以及输入木材含水率与材料系数适用；未做实木长期观测。
