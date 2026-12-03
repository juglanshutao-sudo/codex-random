# 版本记录

## V0 · 有效框和显式框

运行 tools/v0.py，先看实际投件 PDF 字典，再让 Poppler 列出有效框。对象 2 0 R 只有 MediaBox，pdfinfo 却给出四个相同的派生框。先验目标、难点与风险见 evidence/v0/plan.md，原始输出和实验指纹在同一目录。由此确定 V1 必须同时报告框的值和来源。

## V1 · 可交接的独立程序

增加工作单、11 项有界规则、逐页对象、Form/DeviceN 追踪及 TIFF 分版；添加车间可传阅的纯文本、CSV、JSON 和每页 PNG 单版拼图。用确定性生成的五种控制输入和公开实际投件完成盲于文件名的 CLI 实验。正件 11 通过，真实样本 4 失败、9 通过、1 未知。未嵌入控制件的 Ghostscript 字体替代警告导致渲染可置信度标记为未知。

套印中心在两张专色版的灰阶均为 0；双色 DeviceN 中心为 128、192。四个过程版在同四个位置均为 255。大小写变体人为引入第三张实际着墨的 amber 版，两条独立规则同时退回。tools/verify.py 同时验证页树继承、旋转 UserUnit、选页、加密/坏件、禁用解析依赖与分版设备的反馈。真实版本、原始输出、Poppler 的第二读法和 V1 指纹见 evidence/v1/。

V1 仍把图像色空间、Pattern 绘制资源和注释外观留在未覆盖清单；还需将更复杂实际投件纳入验收。独立评审和后续迭代尚待进行。

## V2 · 回应独立评审的两次误判

评审从 V1 独立归档发现 Warm/Red、Café 被退件，Warning Red 被误列人工复查。evidence/v2/v1-probe.txt 用评审探针重放了原问题。V2 对设备文件名只做一次百分号解码，将所得原始字节按严格 UTF-8 与 PDF 中的墨名对照。原生文件路径保持设备输出，JSON 增记色名字节十六进制。无法解码的设备名走未知分支。识别设备的标准分色声明行后，再检查其余日志中的诊断。

tools/verify_names.py 新增八次实际导出，逐例重开 TIFF、JSON 和 CSV。包含同页同时使用 Warm/Red 与字面 Warm%2FRed，分别匹配两个原始 TIFF，均为 3,888 有墨像素。正常 Warning Red 声明通过，另附真实日志摘录核对与独立 warning 行回归。tools/verify.py 和原评审 probe.py 在 V2 重放。证据见 evidence/v2。V1 的未嵌入字体控制件仍由 font.program 准确退回；对本环境 renderer.log 的复查显示附加诊断来自 Fontconfig 缓存错误，字体替代本身未获该日志证实。
