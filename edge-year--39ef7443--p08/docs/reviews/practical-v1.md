# P08 V1 独立来源核查，待返工复验

评审 /root/practical_review，未参与实现。基线 d2670b5c1fe20d9b022b67e24b030c74c3d64ce3。独立下载原厂 PDF 并目读第 2 页表图，另打开编目目录与 AMIM。CLI 复测历史样例及六个单独的地域/符号组合。仓内七项测试通过。[探针](practical-probe.py) · [原始输出](practical-v1-run.txt)

| 来源核对 | 实际应用与复验判据 |
|---|---|
| Kodak《TI-2660》，2013 年 4 月。PDF SHA-256 为 b60e00ca356b8b38d236c1e7a1cdbf63d38b910ad4948cfff8fb85eb80bdd7c3。第 2 页美国表“●●●”只有 1928、1948，1968 是“++”。 | 在 US 来源输入两组符号，程序分别给出上述年份，例外成立。德国 1935 为“●■●”，同页美国 2002 也是“●■●”。V1 在地区未知时仅给当前表内 2002，指定 DE 则报告 unresolved。法国 1935 为“下半圆、方、下半圆”，指定 FR 时也返回 unresolved。对法德 1934–1939 年，厂方把 FILM 的 M 至第一符号间距 1/16 英寸归上半年、3/16 英寸归下半年。其他间距不可从这条规则给半年度。 [厂表第 2 页](https://www.kodak.com/content/products-brochures/Film/Guide-to-Identifying-Year-of-Manufacture-for-KODAK-Motion-Picture-Films.pdf#page=2) |
| 16mm Filmography 的 Hoogerhyde 098650 档案转录，字段可核实 16mm、reversal original、Kodachrome、circle、Production Date 1957。 | 项目保留 1957 作拍摄背景，复跑得到 1936、1956、1976 三个表内制造候选。档案转录不能单独确定厂地和制造年。[目录条目](https://16mmfilmography.org/film/home-movie-dr-p-hoogerhyde-collection-098650-silent/) |
| AMIM 附录 F 的图形说明强调制造年与拍摄年的区别，并以厂商字样可正读为读向，正负片图形明暗不同。 | 在未知产地的卷材上，操作员需要保留原始转录、读向与材料代次。查 2002 年候选应采用有这一年的 Kodak 原厂表；AMIM 此处的年表只到 1989 年。[AMIM 附录 F](https://www.itsmarc.com/crs/mergedprojects/archmov/archmov/appendix_f_eastman_kodak_edge_date_codes.htm) |

已声明的范围使 V1 的 one_in_scope 可解释，但已知法德档案恰有相同符号，因此未知产地的年份数可从一项变成两项。建议复验使用未知国家的“●■●”、指定德国、指定美国、法国 1935 两种合法间距及未知间距，确保国内外表与半年证据彼此独立；保留原有独立初审的重复键检查。以上为已发表记录与厂表复核，本次没有接触原件。
