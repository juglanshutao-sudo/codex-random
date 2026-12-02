# 查重修订后的系统候选

**有效槽位**为 P13 mro-loom、P14 flash-atlas、P15 span-micrometer、P16 biquad-bench。备选保留 Join Lens。最初的 Parse Fork、Frame Ledger、Civil Window 已退出；原调查保留追溯。已逐项浏览共享登记快照中的机制，发现 20261201-891262b57f 的「歧义见证林」、20261201-c345d13252 的「剪辑表帧审计」、20261201-a93e6c 的「calendar-fold」分别涉及相近或直接重复的关键能力。P14 的依据、三项参照和原始实验见 README.md、probes.py 与 results.json。三个替换选题的原始资料如下。

## P13 · MRO Loom 多重继承查找顺序（G/C）

**用户任务。** 类库维护者调整两个 mixin 的基类顺序时，需要确定某方法究竟由哪一个类提供，以及为什么一个无环继承图仍会被 Python 拒绝。Python 的官方案例展示了局部优先级和单调性无法同时满足的层次，建设静态、可解释的复查工具是由案例推导的产品机会。[Python MRO HOWTO](https://docs.python.org/3/howto/mro.html)

**三个参照及差距。** Python 的文档列出了合并的表头/表尾条件和多个错误例，适合作行为 oracle。Perl 的 mro::get_linear_isa 显式支持 C3 和 DFS，同一输入可比较二者在菱形上选择的真实基类。Dylan 规范以类优先列表说明多个父类和继承约束，提醒区分通用约束与某运行时的系结策略。拟交付物聚焦普通基类的 CPython C3，不实施 Perl 运行时缓存或 Dylan 泛型函数派发。[Python](https://docs.python.org/3/howto/mro.html) [Perl mro](https://perldoc.perl.org/mro) [Dylan Reference Manual](https://opendylan.org/books/drm/Classes)

**机制、I/O 和难点。** JSON 声明类名→有序基类列表与方法名。每一步选择不存在于任何列表尾部的首个表头，记录所消耗的列表、各个被阻挡表头的来源，输出顺序、方法链、两个图版本的差异及失败证据。无环但基类优先级矛盾、输入本身成环、重复父类是三种不同故障；类有多个子孙时避免重复计算并保留稳定左右优先级。输入是声明，自定义元类、描述符和运行时修改属性需报告范围。用 CPython type 的成功/失败和 __mro__ 对照，在小有向图上验证每个基类线性化为子序列；失败证书验证每个表头在某一现存表尾。探针真实调用 CPython 与 Perl，均返回 Good→Left→Right→Basis（Python 另含 object）。再将子类的父顺序反置相互矛盾，CPython 拒绝创建。

## P15 · Span Micrometer 齿轮公法线跨齿量测（F/C）

**用户任务。** 齿轮检验员根据图纸算出量公法线的名义读数，记录若干圆周位置的测量并判断与图纸的差异。KG Gear 技术手册明确建议在圆周多个位置取值，其表格给出跨齿数和以毫米计的参考值。目标用户提供实际测量或试算数据；未经实物量测的演示必须标为计算。[KG Gear，齿厚测量第4章](https://www.kggear.co.jp/en/wp-content/themes/bizvektor-global-edition/pdf/TechnicalData_KGSTOCKGEARS.pdf#page=60)

**三个参照及差距。** KHK 的技术负责人解释平行面千分尺测得的是基圆齿厚加若干基节，示例覆盖内齿与斜齿。KG Gear 提供标准与变位公式和多组表值，可逐项数值复核。TBK 的工程计算手册强调测头须在未修形的有效渐开线上接触，表明只用一个公式没法验证某个跨数在实物上适用。拟交付聚焦外直齿圆柱齿轮，对多次量测、图纸齿厚修薄、可测接触区和推断不唯一分别给出证据。[KHK 跨齿测量](https://khkgears.us/media/nesfeyuo/gear-solutions_khk_how-to-calculate-the-nominal-values-of-span-measurement-of-teeth-of-various-types-of-gearing.pdf) [KG Gear](https://www.kggear.co.jp/en/wp-content/themes/bizvektor-global-edition/pdf/TechnicalData_KGSTOCKGEARS.pdf#page=60) [TBK 齿厚检验](https://www.tbksoft.com/fileadmin/dokumente/tbk/etc/HTMLHandbuch/en/HTMLHandbuchch5.html)

**机制、I/O 和难点。** 输入模数 m、齿数 z、参考压力角 α、变位系数 x、跨齿 k 及可选齿厚修薄与量测不确定度。由基圆齿厚和基节推导 W；跨数加一时读数增量恒为基节。输出测量计划、名义 W、各读数的偏差、散布及在齿厚模型已知时的有效变位系数区间。度和弧度不能混用，修薄及磨损可与变位产生相同读数，名义参数之外要声明有效渐开线起止半径和测具接触前提。有限先验下不从单次读数同时识别变位与修薄。校验外部手册四位小数表值、多跨数差与逆算条件。探针以 m=1 mm、α=20° 的三组 (z,k) 对照 KG 表得到最大偏差 0.0000403 mm，在表格舍入范围内。对本来 x=0.25 的合成齿轮加入 0.1 mm 分度圆齿厚修薄，忽略修薄会把 x 反算为 0.1126，展示钢尺读数本身不能辨识成因。未做实物检定。

## P16 · Biquad Bench 固定点二阶滤波器状态核查（F/G）

**用户任务。** DSP 开发者把设计好的浮点 SOS 系数放进有限字长滤波器，除了频响漂移还需查饱和、符号约定和持续零输入后的残振。Arm 的 CMSIS-DSP 文档说明定点实现的反馈号、系数缩放、累加器和溢出条件；MathWorks 的专用函数检验零输入时的有限字长响应。[Arm CMSIS-DSP](https://arm-software.github.io/CMSIS-DSP/main/group__BiquadCascadeDF1.html) [MathWorks limitcycle](https://www.mathworks.com/help/dsp/ref/limitcycle.html)

**三个参照及差距。** Arm CMSIS-DSP 的 DF1 实现说明系数格式及累加边界；项目为自定义定点算术建模，不能由建模直接声称指令级 CMSIS 兼容。SciPy 的 sosfilt 提供双精度级联基线，使用转置直接型 II，内部状态坐标不能机械照搬 DF1。MathWorks 从不同初态观察零输入残振，借鉴区分试验的检出结果与对所有初态作出的证明。[Arm](https://arm-software.github.io/CMSIS-DSP/main/group__BiquadCascadeDF1.html) [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfilt.html) [MathWorks](https://www.mathworks.com/help/dsp/ref/limitcycle.html)

**机制、I/O 和难点。** 输入标准顺序 b0,b1,b2,a0,a1,a2、系数与状态字长、舍入、饱和/回绕、有限测试输入与状态。先归一化分母、逐系数量化，再由整型 DF1 状态递推；输出量化前后极点、线性频响偏差（注明与非线性整数输出的差别）、触边的样本索引、重复完整状态及周期回放。反馈符号、负半值舍入与何处截位决定轨迹；串联数节必须在零输入状态中保存所有历史，试验预算耗尽只能报告未发现。用独立有理数步进、小位宽穷举和 SciPy 零态浮点冲激验证。探针使用递推 y[n]=-0.75y[n−1]+0.0625y[n−2]，真实系数的最大极点模 0.82569，初态为 1 与 −1 个 LSB。最近整数舍入产生周期 2 的完整输出状态，而有理数基线第 8 步已降到 0.21289 LSB。该实验未在 DSP 实机运行。
