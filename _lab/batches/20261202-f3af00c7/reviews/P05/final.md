# P05 独立复验通过

/root，未参与实现。冻结 f1446ab2b51d62060a2c02159690b7c5ec38e81a。用原首审的两个文件重新运行。在文件域 [0,0.5] 内放置至 0.827875 的层，现在退出并解释越界，同一输出目录可在改正后直接重试。合法文件中，全局 [1,2]、层 [1.25,1.75]、点 1.5 经 Praat 6.1.38 重新打开后均保留。

原首审 IH/ɪ 测例，指定 examples/ipa-arpa.json 后得到 5 个可测边界、0 个替换。另重开真实录音对应的严格和映射导出，核对原始标签与全部时间位置。python -B -m unittest discover -s tests -q 通过 12 组，check_praat_domains.py 与 check_praat_mapping.py 通过。PV-01 和 PV-02 已关闭，给定资料交换范围通过。
