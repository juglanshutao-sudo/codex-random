# 选题与最小试验

Python 类库维护者评估含同名方法的 mixin 改动时，必须同时问两个问题。继承顺序是否合法？组合类第一次选中谁，以及谁接下来会运行？Django 的类视图文档明确要求在组合 mixin 时检查重名方法与分派顺序。项目的实例选择报告渲染与预览组件，避免依赖框架版本或初始化服务。[Django 类视图的 mixin](https://docs.djangoproject.com/en/5.2/topics/class-based-views/mixins/)

V0 直接建立 Python 菱形继承并交换基类，分别打印朴素深度遍历、内建 MRO 和实际方法调用，再尝试组合两个相反排列。结果显示 DFS 重复访问 Document 和 object，第一版调用 Stamp、Preview，第二版只调用 Preview，把两版再合并则发生 TypeError。[最小实验](../evidence/v0/probe.py) · [实际输出](../evidence/v0/stdout.txt)

V1 采用可手写且不执行的 JSON 类图。将 C3 步骤、失败证明和接收类的模拟调用并列输出，用两个版本的同名接收类识别分派变化。主要困难是区分类图环和排序约束环、避免把 super 的接收类误写为当前定义的直接父类。对照由解释器构造普通类、实际调用绑定方法，并与独立算法逐项比较。候选替代是从包的 Python 源码提取图，会引入装饰器、基类表达式及导入环境等另一组问题；本项目保留手动描述的证据边界。
