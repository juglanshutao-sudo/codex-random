#!/usr/bin/env python3
"""Render this batch's 16 saved project states as a Markdown gallery beside this script."""
import argparse
import html
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

BATCH = "20261201-f33702"
BATCH_PATH = "_lab/batches/" + BATCH
CATEGORIES = dict(zip("ABCDEFG", ("视觉与交互作品", "完整游戏", "实用独立软件", "创作工具",
                                   "AI 工作流应用", "工程与科研", "基础系统")))
STATES = {"registered": "已登记", "in_progress": "在研", "in_review": "审查中",
          "blocked": "阻塞", "replaced": "已替换", "branch_saved": "仅分支已保存",
          "reviewed": "独立复验通过", "delivered": "已交付", "completed": "已完成"}


def text(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def markdown(value):
    return re.sub(r"([\\\[\]*_`|])", r"\\\1", html.escape(text(value), quote=False))


def link(label, path):
    return f"[{markdown(label)}](../../../{quote(path, safe='/')})"


def references(value):
    if isinstance(value, str):
        yield value
    if isinstance(value, (tuple, list)):
        for item in value:
            yield from references(item)
    if isinstance(value, dict):
        for item in value.values():
            yield from references(item)


def generate(root, ref):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args])

    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    objects = {}
    for record in git("ls-tree", "-r", "-t", "-z", commit).split(b"\0"):
        if record:
            header, path = record.decode().split("\t", 1)
            objects[path] = header.split()[2]

    def read_json(path):
        try:
            return json.loads(git("cat-file", "blob", objects[path]).decode("utf-8-sig"))
        except (ValueError, KeyError) as exc:
            raise ValueError(f"{path}: {exc}") from exc

    def saved_links(folder, label, *sources):
        located = []
        for item in references(sources):
            paths = [posixpath.normpath(posixpath.join(folder, item))]
            if item.startswith((folder + "/", "_lab/")):
                paths.append(item)
            for name in paths:
                if name in objects:
                    if name not in located:
                        located.append(name)
                    break
        return [link(label if len(located) == 1 else f"{label} {i}", name)
                for i, name in enumerate(located, start=1)]

    topics = read_json(BATCH_PATH + "/topics.json")
    slots = [f"P{i:02}" for i in range(1, 17)]
    if sorted(t["slot"] for t in topics) != slots or len({t["path"] for t in topics}) != 16:
        raise ValueError("topics.json must contain P01–P16 and 16 unique project directories")
    counts = dict.fromkeys(("delivered", "research", "demand"), 0)
    records = []
    for topic in sorted(topics, key=lambda t: t["slot"]):
        folder, slot = topic["path"], topic["slot"]
        meta_path = f"{folder}/project.json"
        saved = folder in objects
        data = read_json(meta_path) if meta_path in objects else {}
        if not isinstance(data, dict) or data.get("slot", slot) != slot or data.get("batch_id", BATCH) != BATCH:
            raise ValueError(f"{meta_path}: batch or slot mismatch")
        accepted = data.get("acceptance", {})
        if not isinstance(accepted, dict):
            raise ValueError(f"{meta_path}: acceptance must be an object")
        if accepted.get("delivered") is True:
            counts["delivered"] += 1
            for key in ("research", "demand"):
                counts[key] += accepted.get(key) is True
        name = text(data.get("title")) or topic["name"]
        title = link(name, folder + "/") if saved else markdown(name)
        cat = data.get("category") or topic["category"]
        state = text(data.get("status")) or ("目录已保存，状态待补" if saved else "已登记，待保存")
        mechanism = text(data.get("mechanism")) or text(data.get("core_mechanism")) or topic["mechanism"]
        purpose = text(data.get("purpose")) or topic["purpose"]
        parts = [f"## {slot} · {title}", f"{markdown(CATEGORIES.get(cat, cat))} · {markdown(STATES.get(state, state))}",
                 f"{markdown(purpose)}。{markdown(mechanism)}。"]
        if saved:
            version = text(data.get("version"))
            parts.append((markdown(version) + " · " if version else "") + f"项目树 `{objects[folder][:12]}`")
            if folder + "/evidence/desktop.png" in objects:
                parts.append("!" + link(name + " · 桌面运行截图", folder + "/evidence/desktop.png"))
            materials = saved_links(folder, "运行说明", "README.md")
            materials += saved_links(folder, "演示", data.get("demo"))
            materials += saved_links(folder, "移动视图", "evidence/mobile.png")
            evidence = saved_links(folder, "验证材料", data.get("evidence"))
            materials += evidence or saved_links(folder, "验证材料", "evidence")
            reviews = saved_links(folder, "审查", data.get("review"), data.get("reviews"),
                                  data.get("review_report"), data.get("review_path"))
            materials += reviews or saved_links(folder, "审查", "reviews", "review", "REVIEW.md") or ["审查记录待补"]
            materials += saved_links(folder, "迭代记录", data.get("docs"))
            if meta_path in objects:
                materials.append(link("项目元数据", meta_path))
            parts.append(" · ".join(materials))
            if text(data.get("run")):
                parts.append("在项目目录运行 <code>" + html.escape(text(data["run"])) + "</code>")
        records.append("\n\n".join(parts))

    summary = [f"# 实验室作品 · {BATCH}", "统计采用各项目负责人保存的事实元数据与主智能体验收标记。"
               "下方列出各槽位在本次 Git 快照中的进度。", "| 验收项 | 数量 |",
               "| --- | ---: |", f"| 已交付项目 | {counts['delivered']} / 16 |",
               f"| 探索研发达标项目（至少 4 项） | {counts['research']} |", f"| 需求有据达标项目（至少 4 项） | {counts['demand']} |"]
    if BATCH_PATH + "/report.md" in objects:
        summary[1] += " [交付报告与复现结果](report.md)"
    return "\n\n".join(summary[:2] + ["\n".join(summary[2:])] + records) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--output", type=Path, help="Markdown path; defaults to stdout")
    args = parser.parse_args()
    try:
        body = generate(args.repo, args.ref)
        if args.output:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=args.output.parent,
                                             delete=False) as handle:
                handle.write(body)
            os.replace(handle.name, args.output)
        else:
            sys.stdout.write(body)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"gallery: {exc}\n")


if __name__ == "__main__":
    main()
