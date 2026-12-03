"""Produce a Chinese meeting agenda with locators in both exports."""
from collections import defaultdict
from html import escape


LABELS = {
    "topic_old_only": "议题仅见旧包", "topic_new_only": "议题仅见新包",
    "topic_field": "议题字段", "comment_new_only": "评论仅见新包",
    "comment_old_only": "评论仅见旧包", "comment_revised": "已有评论修订",
    "viewpoint_new_only": "视点记录仅见新包", "viewpoint_old_only": "视点记录仅见旧包",
    "file_reference_changed": "文件引用变化", "file_availability_changed": "文件可用性变化",
    "file_content_changed": "文件内容变化", "file_missing": "引用文件缺失",
    "comment_viewpoint_unresolved": "评论引用的视点记录缺失",
    "title": "标题", "owner": "负责人", "status": "状态", "markup": "来源",
    "text": "评论", "author": "作者", "date": "日期", "modified_author": "修订人",
    "modified_date": "修订日期", "viewpoint_guid": "引用视点", "viewpoint": "视点文件",
    "snapshot": "截图", "present": "文件存在", "missing": "文件缺失",
}


def literal(value):
    # Render export-supplied values as text, even within Markdown table cells.
    if value is None:
        return "—"
    text = escape(str(value), quote=False)
    for char in ("|", "*", "_", "[", "]", chr(96), "\\", "~"):
        text = text.replace(char, f"&#{ord(char)};")
    return "<code>" + "<br>".join(text.splitlines()) + "</code>"


def display(value):
    if not isinstance(value, dict):
        return literal(value)
    if "state" in value:
        lines = [literal(value["path"]), LABELS[value["state"]]]
        if "sha256" in value:
            lines.append("SHA-256 " + literal(value["sha256"]))
        return "<br>".join(lines)
    if "comments" in value:
        labels = [f"{LABELS[k]} {literal(value[k])}" for k in ("title", "owner", "status")]
        labels.append(f"评论 {len(value['comments'])} 条，视点 {len(value['viewpoints'])} 个")
        return "<br>".join(labels)
    return "<br>".join(f"{LABELS[k]} {display(v)}" for k, v in value.items() if v is not None) or "—"


def markdown(data):
    changes, issues = defaultdict(list), defaultdict(list)
    for index, entry in enumerate(data["changes"], 1):
        changes[entry["topic_guid"]].append((index, entry))
    for index, entry in enumerate(data["findings"], 1):
        issues[entry["topic_guid"]].append((index, entry))
    lines = ["# BIM 两轮协调议程", "",
             f"旧包 {literal(data['old_package'])}，共 {data['old_topic_count']} 个议题。",
             f"新包 {literal(data['new_package'])}，共 {data['new_topic_count']} 个议题。", ""]
    if data["owner_filter"] is not None:
        lines += [f"负责人筛选 {literal(data['owner_filter'])}，匹配两轮中的任意一轮。", ""]
    lines += [f"纳入 {data['selected_topic_count']} 个议题，发现 {len(data['changes'])} 项变化、"
              f"{len(data['findings'])} 项待核查引用。", "",
              "仅见一轮表示该轮导出包含这条记录。议题关闭须以原始状态字段为据。", ""]
    if data["topics"]:
        lines += ["按行回查两个原包：从运行目录执行 "
                  "`python3 -m bcf_rounds.trace 结果目录/changes.json 行号`（如 C1 或 F1）。", ""]
    if not data["topics"]:
        lines.append("当前范围内无变化或待核查引用。")
    for guid, pair in data["topics"].items():
        current = pair["new"] or pair["old"]
        lines += [f"## {literal(current['title'])}", "", f"Topic GUID {literal(guid)}", ""]
        for side, label in (("old", "旧轮"), ("new", "新轮")):
            topic = pair[side]
            if topic:
                lines.append(f"- {label}负责人 {literal(topic['owner'])}，状态 {literal(topic['status'])}，"
                             f"来源 {literal(topic['markup'])}")
            else:
                lines.append(f"- {label}导出未见此议题")
        if changes[guid]:
            lines += ["", "| 变化 | 旧值 | 新值 |", "| --- | --- | --- |"]
        for index, row in changes[guid]:
            title = f"C{index} · " + LABELS[row["kind"]]
            if row["field"]:
                title += " · " + LABELS[row["field"]]
            if row["entity_guid"]:
                title += "<br>" + literal(row["entity_guid"])
            lines.append(f"| {title} | {display(row['old'])} | {display(row['new'])} |")
        if issues[guid]:
            lines += ["", "待核查引用", ""]
        for index, issue in issues[guid]:
            side = "旧轮" if issue["side"] == "old" else "新轮"
            lines.append(f"- F{index} · {side} {LABELS[issue['kind']]} · {LABELS[issue['field']]} "
                         f"{literal(issue['value'])}（记录 {literal(issue['entity_guid'])}）")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
