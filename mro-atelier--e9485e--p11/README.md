# MRO Atelier · 一次基类改序，谁还会收到调用？

两个版本的 `Report` 都由自己实现 `render`，但重排基类后，打印用的 `Stamp` 消失在调用链中。MRO Atelier 读入两个 JSON 类声明，用 Python 的 C3 规则求出接收类的方法解析顺序（MRO），追踪每次同名 `super()` 委托，并给出升级前后实际调用到的实现。维护者可在修改 mixin 组合前用这一小份声明检查分派契约。

## 重放一次升级

在本目录使用 Python 3.10 或更新版本。仅使用标准库，验证环境为 CPython 3.12.14。

```sh
python atelier.py diff examples/before.json examples/after.json Report
python atelier.py inspect examples/before.json Report --method render --steps
python atelier.py inspect examples/conflict.json PrintAndArchive
python verify.py
```

前两条命令对应同一个报告导出器。第一版的直接基类是 `[Stamp, Preview]`，第二版交换了顺序。两个版本的类都能创建。以下为分派结果。

| 接收类及方法 | 交换前 | 交换后 |
| --- | --- | --- |
| `Report.render` | Report → Stamp → Preview | Report → Preview |
| `Report.footer` | Stamp → Document | Stamp → Document |

`Report.render` 调用 `super().render()`。第一版的 Stamp 继续委托，第二版先到达 Preview 并返回。两版中 Document.render 都没有执行。看类名排列时容易漏掉这个提前返回。差异 JSON 列出有变化的 `render`，带 `--method footer` 可只看另一个方法，MRO 改变仍单独报告。[两份完整输入](examples/) · [实际升级差异](evidence/v1/upgrade.json) · [每步合并的队列](evidence/v1/before-trace.json)

## 一次改序会波及哪些接收类？

升级一个包含多个组合类的库时，维护者往往只知道改了哪个 mixin。可以用 `impact` 读取两版完整声明，自动找出需要比较的接收类。

```sh
python atelier.py impact examples/library-before.json examples/library-after.json
python atelier.py impact examples/library-before.json examples/library-after.json --method render --fail-on-change
```

该例只改动 Layout 的两个直接基类顺序。工具追踪两版中的继承关系，发现 9 个声明中有 4 个位于改动的继承路径上。

| 接收类 | 升级后的结果 |
| --- | --- |
| Layout、Sheet | render 从 Stamp → Preview 变为 Preview，原有 Stamp 步骤被跳过。 |
| Manual | MRO 变化，自身的 render 仍直接返回，两版调用相同。 |
| Combined | 新 Layout 与 Archive 对 Stamp、Preview 的先后要求相反。组合类从可创建变为不可创建，报告附约束环。 |

`declarations_changed` 列出编辑的声明，`reordered_only` 标明基类集合是否相同。工具收集两版中的传递后代，比较每个候选接收类的状态、MRO、失败证据及所选方法的调用链。 `receivers_changed` 包含实际产生差异的接收类，方法覆盖可能让继承路径上的类留在 `unchanged_candidates`。 `outside_closure_count` 是没有依赖改动声明的接收类数量。该比较亦能处理类新增、移除和方法行为变更。重复的 `--method` 会保留首次顺序，每项调用变化只计一次。带 `--fail-on-change` 时，若任一接收类报告差异则退出 1。当前实现为每个候选单独求解两版，输出成本随祖先规模及接收类个数增加。[升级前](examples/library-before.json) · [升级后](examples/library-after.json) · [全库影响报告](evidence/v3/library-impact.json)

## 声明自己的类

```json
{
  "classes": {
    "Writer": {"bases": ["Ink", "Paper"]},
    "Ink": {"methods": {"print_page": "super"}},
    "Paper": {"methods": {"print_page": "return"}}
  }
}
```

将声明保存为 `writer.json`，运行 `python atelier.py inspect writer.json Writer --method print_page`。名字可以向后引用。空基类列表和省略 `bases` 均表示继承内建 `object`。列表顺序保留，重复基类、未知引用、拼错的字段和重复 JSON 键会产生输入错误。`object` 由工具提供。普通方法名以外的双下划线前缀名称无法进入模型。

每个被声明的方法选择一种行为。 `super` 表示无条件把同一次调用委托给接收对象 MRO 中下一个实现。 `return` 表示执行并终止。省略方法表示该类没有实现它。`owner` 是接收类上首个命中的定义，`searched` 记录查找经过的类（包括无此实现的中间类），`calls` 记录实际进入的定义。`end` 可为 `return`、入口不存在的 `missing_method`，或委托后找不到下一实现的 `missing_super_target`。

不加 `--method` 会查所有在接收类祖先中声明的方法，比较时取两版并集；同一参数可多次使用。版本差异同时报告接收类是否新增、消失、无效，MRO 是否改变以及分派变化。方法只要入口、调用序列、结束方式都相同，就视为分派相同。增加一个只继承且不声明方法的类可能仅改变 MRO。两侧都找不到指定接收类时，命令会报告输入错误。

## 读懂一个失败的合并

`PrintAndArchive(Printer, Archiver)` 的两个父类分别要求 Stamp 在 Preview 之前、Preview 在 Stamp 之前。C3 先取 PrintAndArchive、Printer、Archiver，再也选不出合法表头。结果中的 `remaining` 保存这时各个序列，`cycle` 中的两个有向边注明了施加约束的父类 MRO。可据此回到声明端改变组合关系。若声明误将两个类写成彼此的祖先，则报告 `inheritance_cycle` 和父子引用路径。[冲突输入](examples/conflict.json) · [冲突证据](evidence/v1/conflict.json)

对每个类，独立合并各直接基类的 MRO 和本类的直接基类列表，反复取最左边且不出现在任何剩余尾部的表头。死锁时，将残余序列相邻元素还原成须先于的有向边并找环。失败可发生在目标类本身或其祖先；`at` 定位排序约束发生冲突的类。带 `--steps` 时保留各个已完成合并的队列快照；冲突处保留已选前缀与阻塞队列。整份文档做声明格式检查，只有目标类祖先参与排序。

`inspect` 成功返回 0，类不存在或不能线性化时输出 JSON 并返回 1。`diff` 正常生成报告时返回 0；用于持续集成可加 `--fail-on-change`，发生差异时返回 1。文件、格式、参数错误返回 2，诊断写到标准错误。

## 对照与已知边界

| 实际查阅的材料 | 该资料可解决什么问题 | 本项目的范围与差距 |
| --- | --- | --- |
| [Python C3 HOWTO](https://docs.python.org/3/howto/mro.html) | 给出单调线性化、局部优先序及不可合并类图的定义 | 按公式独立实现合并，追加带来源的冲突环与 JSON 轨迹。 |
| [Python 3.12 的 super](https://docs.python.org/3.12/library/functions.html#super) | 说明接收对象的动态 MRO、从所属类之后继续查找，以及签名兼容要求 | 验证传递给下一实现的顺序。参数绑定、描述符、内建特殊方法、元类自定义 MRO 与动态改基类超出范围。 |
| [Raymond Hettinger 的 super 实例](https://rhettinger.wordpress.com/2011/05/26/super-considered-super/) | LoggingOD 组合改变同一个 LoggingDict 实现的下一跳，并建议断言分派顺序 | 项目提供可对照的两版快照，方法体只建模为同名委托一次或直接结束。分支、跨方法调用、返回值与副作用须回到真实程序测试。 |
| [Django 类视图 mixin 文档](https://docs.djangoproject.com/en/5.2/topics/class-based-views/mixins/) | 框架维护者说明 mixin 组成会影响重名方法的顺序，指出组合的工程兼容问题 | 报告导出器是原创的小型例子，可手动移植调用契约。工具不导入待测框架，不推断第三方方法的控制流。 |

Python 文档采用 PSF 许可，文档代码示例另有 0BSD 许可，Django 文档随项目采用 BSD 3-Clause；Hettinger 原文作为署名方法资料查阅，权利归原作者。项目自写代码、生成 JSON 与样本，无第三方素材和运行依赖。[Python 文档许可](https://docs.python.org/3/license.html) · [Django 项目许可](https://github.com/django/django/blob/stable/5.2.x/LICENSE)

## 验证记录

V0 用真实 Python 菱形继承检查 DFS、MRO 和两种调用链。V1 的验证器在 128 个固定种子的生成图中，用 Python 的 `type` 构造类，检查 791 个可创建类的 `__mro__`，核对 361 个不可创建类及其失败证据，再对真实实例调用 2,373 次，比较执行链、首个定义与终止原因。固定输入还覆盖类图环、早停、漏掉的委托目标（生成图）、反向顺序冲突、无差异返回码和非法声明。生成图规模为每图 9 个声明、每类至多 3 个随机直接基类；这组结果可重放，不能代表所有 Python 程序的兼容性。[选题与 V0](docs/selection.md) · [验证原始输出](evidence/v1/verification.txt)

V2 根据独立评审修复重复筛选造成的变更计数虚增。V3 对九个接收类逐一用 CPython 创建、调用并与全库影响的结果核对，另测覆盖方法掩盖变更、方法单独改动、类新增、移除及无变化退出码。[独立评审](docs/reviews/p01.md) · [修订与验证](docs/iterations.md) · [最新验证输出](evidence/v3/verification.txt)

项目号 20261201-e9485e-P11，作者 P11，V2/V3 已交付独立复验。[机器可读项目索引](project.json)
