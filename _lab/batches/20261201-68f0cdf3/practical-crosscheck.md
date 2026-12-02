# 六项实用工具的交付抽核

独立复核任务 `/root/audit_method`。使用 CPython 3.12.14，在六个最终冻结提交上从其他工作目录调用公开 CLI。自建夹具和输出均在临时目录。以下给出测试输入的构造与核心命令，文件名为相应夹具的简称。六项功能检查均通过。逐一解析六个项目中 20 份 Markdown 的相对文件链接，121 个引用目标均可在交付仓库定位。每项另回看一份以上外部资料；软件检查覆盖下列样本与条件。

## P05 字体点名册

`ecfd4bd09c9ac9a0ee2162f711e257feb2d79dc4`。将样本中的两个原版 Noto Sans Thai 文件复制至两层含空格及中文的目录，并放入一个零字节的 incomplete.ttf。运行 `python -B rollcall.py --strict --json 发布目录`。程序退出 2，同时保留两个正常字面、两份与原件一致的 SHA-256，单独定位损坏文件。移走该空文件后再运行，退出 0，正常字面的明细不变。包内含两个字体、发行版权与完整 OFL 文本。Adobe 排障资料确有显示名不一致而内部 PostScript 名相同的实例；本工具对安装前文件做静态检查。[Adobe Fonts 排障](https://helpx.adobe.com/fonts/web/getting-and-using-fonts/font-addition-errors.html)

## P06 气体置换体积计

`756ce894633ceafc9c5e3b8960d8d256aedff6a9`。将 published.json 各循环的 base、high、equilibrium 全部替换为 3p+197，并修改单位标签。对原表运行 `python -B helium_cup.py examples/published.json --reading-error 0.5`，对变换表运行 `python -B helium_cup.py changed.json --reading-error 1.5`。两份完整报告的标定、样品、独立检验球对象相等。密度为 2.6875898451573974 g/cm³，界限同为 [2.636081782645593, 2.738890656308721]。压力误差界也按单位缩放，所有派生区间相同。IODP 方法部分确有钢球标定与轮换检查球以识别漂移的流程；项目据此说明复算用途。[IODP Expedition 330，Pycnometer system](https://publications.iodp.org/proceedings/330/102/102_8.htm)

## P07 感光楔账本

`a70a14992103da72a9c0d911b436c2ce8fb4d1aa`。使用 README 的双表命令，两次运行 `python -B wedge.py analyze samples/paired/film.csv --wedge samples/paired/reference.csv --incident-logh H --scale relative --name shift --base .10 --base-source film --target 0 .1 .5 1.3 --gradient .1 .8 --out 新目录`，H 分别取 3、7.25。比较两份 JSON，所有有效区间端点均准确平移 4.25，对应状态仍为平台、唯一、唯一、超量程。0.1 的新交点为 5.171428571429，梯度两次均为 0.519549370444。从上游原始表取 He 和 6 min 列，与本地 21 阶逐项核对相同。项目区分了这些实测密度与反算的楔校准表，归档了样本 GPL-2.0 全文及来源。[上游原始测量](https://raw.githubusercontent.com/RafalLukawiecki/film_tests/master/delta100.ddx1.4.csv)

## P08 重试采石场

`f1baace4b0049f063b1fbaed1ef32d068e0b7af8`。准备两次构建，每次均有 Linux 和 Windows 两个 scope，每份报告均使用同名套件 Example、类 Util、用例 case。Linux 连续两次通过，Windows 连续两次失败。四份文件使用各自的构建路径。运行 `python -B quarry.py manifest.json --limit flaky=0 --json result.json`，退出 0；产物有两个测试身份，flaky=0、persistent=1、ambiguous=0。GitLab 文档确认同名用例可能只保留第一条，固定跨构建 scope 能在本例保留来源。另一次尝试在两个构建复用完全相同的报告路径，程序明确诊断并退出 2；README 的清单说明可补充“每个构建归档独立路径”。[GitLab 单测报告](https://docs.gitlab.com/ci/testing/unit_test_reports/)

## P09 网格折边

`c44d70e7cf6f8e57d48e985e557eb2abdc1fe722`。同一 OBJ 内使用两个独立对象。第一个是走向一致的闭四面体，四面的索引为 132、124、143、234；第二个是使用负索引 -3、-2、-1 的单独三角片。运行 `python -B mesh_hem.py two.obj --allow-boundary -o report.json` 返回 0。移去边界参数重复运行返回 1。两次均检测 5 面、9 边、2 个定向分量、0 条同向或非流形边，唯一闭合边界为 [5,6,7,5]，正确定位开放对象。LOC 资料说明 OBJ 位置索引和多边面，Blender 3.3 手册列出流形与走向检查。英文旧版手册本次直接访问返回 402，已用官方同版其他语言页交叉核对。[LOC 格式说明](https://www.loc.gov/preservation/digital/formats/fdd/fdd000507.shtml) · [Blender 3.3 手册](https://docs.blender.org/manual/sr/3.3/addons/mesh/3d_print_toolbox.html)

## P13 句法层台

`c4610b0e09f1181a5713a59e75762b8e005ddc82`。将 attachment.json 的 5 个终结符依次替换为 👩🏽‍🔬、看见、狐狸 群、借由、◎。将五元素 JSON 数组送入标准输入，以 `python -B terrace.py 文法.json - --compare 1 2 --json` 与 `--compare 2 1` 各运行一次。两次均有 2 个分析，原 token 完整保留。最小共同选择区间均为 [1,5)，三处差异的跨度完全一致，first、second 两侧在交换序号后逐项对调。结果表明这里按 token 编号，含空格或多个 Unicode 码点的 token 仍占一个位置。NLTK 教材确实展示了同一跨度的两个 VP 分析在简单 WFST 中无法区分的例子，项目以该场景说明教学用途。[NLTK 教材第八章](https://www.nltk.org/book/ch08.html)
