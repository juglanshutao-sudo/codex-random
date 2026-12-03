# 支出原表与许可

U.S. Bureau of Labor Statistics，Consumer Expenditure Surveys，2023 年报告表 2，标题为 *Quintiles of income before taxes: Average annual expenditures and characteristics*。2026-12-02 手工双向核对原表的项目名、五等分排序和数值，次日从原官网再次下载 HTML，独立解析后与先前手录 CSV 通过 cmp 核对全部 20 格。人口组是消费单元的税前收入五等分，单位为每消费单元年均美元。[原始报告与表 2](https://www.bls.gov/opub/reports/consumer-expenditures/2023/home.htm#table-2-quintiles-of-income-before-taxes-average-annual-expenditures-and-characteristics-consumer-expenditure-surveys-2023)

抽取程序按 HTML 表标识 table-2 和完整行名匹配，检验五个组的英文标签，去掉 All consumer units 汇总列。Food at home 与 Food away from home 分属食物的两项；Housing 和 Transportation 为两个互不重叠的大类。数据仅为所选四项。许可页面经 2026-12-03 实际下载核对，BLS 发布材料除个别第三方照片、插图外属公共领域；这里仅转录数字并署名 BLS。[BLS 许可说明](https://www.bls.gov/opub/copyright-information.htm)

脚本默认不联网。需从原站重新抽取时运行：

```bash
curl -fsSL https://www.bls.gov/opub/reports/consumer-expenditures/2023/home.htm -o /tmp/bls-2023.html
python extract_bls.py /tmp/bls-2023.html > /tmp/bls-extract.csv
cmp /tmp/bls-extract.csv data/bls-2023.csv
python check_bls.py
```

此次抓取的完整报告 HTML 的 SHA-256 为 01c8327e0bf243355fd16cd0c0f888c7bf38ea6db630f3700ac29a54f76224ce。站点导航或后续更正可改变页面哈希。项目附存了可离线重跑的数字表和每一行的输出。
