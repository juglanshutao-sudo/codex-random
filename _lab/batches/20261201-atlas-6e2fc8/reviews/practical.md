# 跨版读报与语料移轴独立复核

评审 /root 为批次协调者，未参与 P05/P06 程序或夹具实现。V1 实现固定在 583407d8567ca927aa8336a317ef2751e07ea692。Python 3.12.14，Linux。目录中的 practical_probe.py 以交付仓库根目录为工作目录。

## P05

已运行 8 项作者测试，并用 verify_public.py 对实存公开报刊核对，DIVL10 涵盖两个页面、5 个块、340 行及 3,154 个 OCR 词元。人工阅读 METS 文件树、ALTO 解析和输出逻辑。额外在 ARTICLE 放入 fptr(bell)、子 CAPTION(market-block)、fptr(lead)。V1 退出 0，但实际次序为 bell、lead、market-block，与 XML 中三个连续元素次序不符。影响混合嵌套文章的阅读顺序及引用位置。P05-ORDER 交负责人修正，须重跑同一输入及馆藏样本。

## P06

已运行 verify.py 的五组检查，核对源、目标 EAF 和 mapping。独立探针将第二片段移至无标注时段，并在第一份 HEADER 添加名为 session-note 的 PROPERTY。V1 返回成功、输出第一段 7 个标注，两个输入片段中只有一个产生记录，原属性和值未出现在任何输出。P06-EMPTY 要求在每片段的映射与 CLI 明示零标注情况，保留合法空白。P06-HEADER 要求至少在来源对照保留用户属性，或在输出明确给出被排除的字段和值，避免静默丢失采集说明。由作者修正后按同一探针复验。
