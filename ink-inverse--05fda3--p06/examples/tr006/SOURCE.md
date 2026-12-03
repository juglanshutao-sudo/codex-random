# 来历与限度

这里的 patches.csv 是 ANSI/CGATS/GRACoL TR 006-2007 的节选、转换及固定划分。原表由 ANSI CGATS 与 GRACoL Committee 提供，原版权声明为 Copyright 2007 by NPES The Association for Suppliers of Printing, Publishing and Converting Technologies。原文件明示可分发基于此数据的派生作品，须标明技术报告来源；Debian 对 TR00*ti3 标注 Zlib，已附其完整声明。这里保留 Y=K=0 的每一组 C/M 首条记录和原 SAMPLE_ID，csv 字段经过改写。相同参考值的重复不作为复印噪声。原表给出 D50、2°、0/45、白衬背；未注明单台机器墨序。列序 C、M 只标注版片的通道。

- [ICC 特性数据登记](https://registry.color.org/cmyk-registry/cgats_tr_006)
- [TR006.ti3 文件与许可说明](https://sources.debian.org/src/icc-profiles-free/2.0.1%2Bdfsg-1/TR006.ti3/)
- [GRACoL 官方下载页](https://www.printing.org/library/standards/specifications-for-print-production/gracol)

本机 Debian icc-profiles-free 2.0.1+dfsg-1.1 的 TR006.ti3 SHA-256 为 6f78251a2e632ce937d71eae83f4db6e5b56d259ebb55e895969a109748c2717。运行 python scripts/extract_reference.py 可重建 CSV。照此复算检验的是实际行业标准特性表与程序的相容性；它不能检验某个工作室的孔版机。公开检索还找到用已校准单墨光谱建模的 [hafacc/color-separation](https://github.com/hafacc/color-separation)，其单墨光谱并不能提供本项目要求的固定纸张、固定印序及双色覆盖率实测矩形网格。未取得可核实授权且符合这些条件的孔版工作室网格。
