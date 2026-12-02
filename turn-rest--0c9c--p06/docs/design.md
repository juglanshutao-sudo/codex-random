# P06 · Turn Rest / 谱隙
2026-12-02。归属 create_batch 20261202-0c9c263bc407。
钢琴分谱，屏幕单页或纸本右页起始；双手都空才计入。排版师给每页最多小节数，演奏者给动作所需秒数。保留按小节位置及显示编号的指令，产出可重新导入的分页谱和逐切点证据。
实证：Dorico 用户针对连续演奏的钢琴询问如何选翻页位置，另一位刻谱者要求能够维持休止与前一小节的关系。没有访谈或市场量化。
https://forums.steinberg.net/t/optimizing-page-turns-what-is-involved-soft-question/1017766
https://forums.steinberg.net/t/how-to-make-convenient-page-turns-perhaps-by-gluing-bars-together/973159
三方基准（查阅文档）。LilyPond page-turn-breaking 允许休止处断页，有单双页概念；借鉴对翻页与分页的区分。MuseScore手册讲明页断，借鉴能在原谱定位的结果。Dorico frame breaks 可独立指定分谱的换框点，借鉴按演奏者归属导出。
https://lilypond.org/doc/v2.24/Documentation/notation/page-breaking
https://handbook.musescore.org/en_gb/formatting/pages-and-vertical-spacing
https://www.steinberg.help/r/dorico-pro/6.2/en/dorico/topics/page_formatting/page_formatting_frame_breaks_c.html
W3C MusicXML 4.0 核心时序：duration（divisions），chord 不移动游标，backup/forward，sound tempo（四分音符/分钟）。
https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/
https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/sound/
与库内 MeterWalk 最接近。其结果为逐小节时值核对。此处需从多谱表音占用和空窗边缘建立分秒证据、给出单双页安排和可导入谱。固定每页分组是对照。
V0：跨线连音、60→120 的手算反例。/tmp/0c9-p06/spike.py。
V1：标准库 Python CLI；单演奏分谱，MXL、XML，两变量分页路径，导出标记谱、HTML、JSON及所有边界。危险页保留原因，错输入纠正后重试。保留原创连线练习和外部 CC0 舒曼实谱。
V2：由负责人转交独立评审，根据复现修复，以保留输入复验。
V3：通过实谱与手算、固定分页对比和打印核对缩小实用差距。重点是识别双面同展开页、避免误报翻页、在原谱落实分页与复验。
