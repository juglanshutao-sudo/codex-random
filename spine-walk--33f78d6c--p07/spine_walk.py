"""Trace EPUB 3 table-of-contents links to static document positions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

OCF = "{urn:oasis:names:tc:opendocument:xmlns:container}"
OPF = "{http://www.idpf.org/2007/opf}"
EPUB = "{http://www.idpf.org/2007/ops}"
HTML = "{http://www.w3.org/1999/xhtml}"
SVG = "{http://www.w3.org/2000/svg}"
XML = "{http://www.w3.org/XML/1998/namespace}"
CONTAINER = "META-INF/container.xml"
CONTENT = {"application/xhtml+xml": HTML + "html", "image/svg+xml": SVG + "svg"}
MAX_XML = 16 * 1024 * 1024
MAX_TOTAL_XML = 96 * 1024 * 1024


class Problem(ValueError):
    def __init__(self, code, message, severity="error"):
        self.code = code
        self.severity = severity
        super().__init__(message)


def decode(part):
    if re.search(r"%(?![0-9A-Fa-f]{2})", part):
        raise Problem("INVALID_URL", "百分号后需要两个十六进制数字")
    try:
        return unquote(part, errors="strict")
    except UnicodeDecodeError:
        raise Problem("INVALID_URL", "百分号编码必须为 UTF-8") from None


def resolve(base, raw):
    """base is a decoded ZIP path, with trailing slash for a directory."""
    if raw is None or not raw.strip():
        raise Problem("EMPTY_HREF", "填写目标文件或 #片段")
    raw = raw.strip()
    try:
        parts = urlsplit(raw)
    except ValueError as exc:
        raise Problem("INVALID_URL", str(exc)) from None
    if parts.scheme or raw.startswith("//"):
        raise Problem("EXTERNAL", "目标位于容器外，无法在本次离线检查中验证", "unchecked")
    if parts.query:
        raise Problem("QUERY", "带查询参数的目标需要在阅读器中验证", "unchecked")
    if parts.path.startswith("/") or "\\" in parts.path:
        raise Problem("INVALID_PATH", "使用相对于源文件的 OCF 路径")
    path = base
    if parts.path:
        stack = base.split("/")[:-1]
        for segment in parts.path.split("/"):
            name = decode(segment)
            if name in ("", "."):
                continue
            if name == "..":
                if not stack:
                    raise Problem("OUTSIDE_ROOT", "路径越过 EPUB 根目录")
                stack.pop()
            elif "/" in name or "\\" in name or "\0" in name:
                raise Problem("INVALID_PATH", "路径段包含编码的分隔符或空字符")
            else:
                stack.append(name)
        path = "/".join(stack)
        if path and (parts.path.endswith("/") or decode(parts.path.rsplit("/", 1)[-1]) in (".", "..")):
            path += "/"
    return path, decode(parts.fragment)


class Book:
    def __init__(self, archive, report):
        self.zip = archive
        self.report = report
        self.files = Counter(archive.namelist())
        self.bytes_used = 0
        self.spots = {}

    def issue(self, group, source, where, raw, error, target=""):
        group["issues"].append(dict(source=source, location=where, href=raw, target=target,
                                    code=error.code, severity=error.severity, message=str(error)))

    def check_file(self, path):
        if not self.files[path]:
            raise Problem("MISSING_FILE", "容器中没有此文件，检查相对目录、拼写及大小写")
        if self.files[path] != 1:
            raise Problem("DUPLICATE_ENTRY", "ZIP 中存在同名条目，移除多余副本")

    def xml(self, path):
        self.check_file(path)
        info = self.zip.getinfo(path)
        if info.file_size > MAX_XML or self.bytes_used + info.file_size > MAX_TOTAL_XML:
            raise Problem("SIZE_LIMIT", "XML 读取达到单文档或全书预算", "unchecked")
        self.bytes_used += info.file_size
        try:
            data = self.zip.read(info)
            return ET.fromstring(data)
        except (ET.ParseError, LookupError, ValueError, RuntimeError, NotImplementedError, BadZipFile,
                OSError, zlib.error) as exc:
            raise Problem("UNREADABLE_XML", str(exc)) from None

    def positions(self, path, media):
        key = (path, media)
        if key not in self.spots:
            try:
                if media not in CONTENT:
                    raise Problem("FOREIGN_CONTENT", "此媒体类型的阅读器回退路径需要另行验证", "unchecked")
                root = self.xml(path)
                if root.tag != CONTENT[media]:
                    raise Problem("CONTENT_ROOT", "文档根元素与清单声明的媒体类型不符")
                ids = {}
                for number, element in enumerate(root.iter(), 1):
                    for ident in {element.get("id"), element.get(XML + "id")} - {None}:
                        ids[ident] = -1 if ident in ids else number
                self.spots[key] = ids
            except Problem as exc:
                self.spots[key] = exc
        result = self.spots[key]
        if isinstance(result, Problem):
            raise Problem(result.code, str(result), result.severity)
        return result

    def package(self, package, group):
        root = self.xml(package)
        if root.tag != OPF + "package" or root.get("version") != "3.0":
            raise Problem("PACKAGE_VERSION", "需要 EPUB 3 的 OPF package（version=3.0）")
        manifest = {}
        by_path = {}
        navs = []
        for i, item in enumerate(root.findall(OPF + "manifest/" + OPF + "item"), 1):
            ident, href = item.get("id", ""), item.get("href", "")
            loc = f"manifest/item[{i}] id={ident}"
            try:
                if not ident or ident in manifest:
                    raise Problem("MANIFEST_ID", "清单项需要唯一 id")
                path, fragment = resolve(package, href)
                if fragment:
                    raise Problem("MANIFEST_FRAGMENT", "manifest href 应指向整份资源")
                if path in by_path:
                    raise Problem("DUPLICATE_RESOURCE", "同一资源被多条 manifest item 引用")
                manifest[ident] = path
                by_path[path] = item.get("media-type", "")
                if "nav" in item.get("properties", "").split():
                    navs.append(path)
                self.check_file(path)
            except Problem as exc:
                # Remote publication resources are outside local TOC scope.
                if exc.code != "EXTERNAL":
                    self.issue(group, package, loc, href, exc)
        spine_index = {}
        for i, ref in enumerate(root.findall(OPF + "spine/" + OPF + "itemref"), 1):
            ident = ref.get("idref", "")
            path = manifest.get(ident)
            linear = ref.get("linear", "yes")
            row = dict(index=i, idref=ident, path=path, linear=linear, toc_hits=0)
            group["spine"].append(row)
            try:
                if path is None:
                    raise Problem("BROKEN_IDREF", "idref 在本地清单中没有对应 item")
                if path in spine_index:
                    raise Problem("DUPLICATE_SPINE", "同一资源在 spine 中出现多次")
                spine_index[path] = row
                if linear not in ("yes", "no"):
                    raise Problem("INVALID_LINEAR", "linear 只允许 yes 或 no")
                self.positions(path, by_path[path])
            except Problem as exc:
                self.issue(group, package, f"spine/itemref[{i}]", ident, exc, path or "")
        if not group["spine"]:
            self.issue(group, package, "spine", "", Problem("EMPTY_SPINE", "找不到阅读顺序 itemref"))
        if len(navs) != 1:
            raise Problem("NAV_COUNT", f"清单需要一个带 nav 属性的资源，找到 {len(navs)} 个")
        nav = group["navigation"] = navs[0]
        if by_path[nav] != "application/xhtml+xml":
            raise Problem("NAV_MEDIA", "导航文档应为 application/xhtml+xml")
        try:
            self.navigation(nav, by_path, spine_index, group)
        except Problem as exc:
            self.issue(group, nav, "toc", "", exc)

    def navigation(self, nav, by_path, spine_index, group):
        doc = self.xml(nav)
        if doc.tag != HTML + 'html':
            raise Problem("NAV_ROOT", "导航文档根节点应为 XHTML html")
        toc = [node for node in doc.iter(HTML + "nav") if "toc" in node.get(EPUB + "type", "").split()]
        if len(toc) != 1:
            raise Problem("TOC_COUNT", f"需要一个 epub:type=toc 的 nav，找到 {len(toc)} 个")
        base = nav
        base_element = doc.find(HTML + 'head/' + HTML + 'base[@href]')
        if base_element is not None:
            base, _ = resolve(nav, base_element.get('href'))
        if any(XML + "base" in node.attrib for node in doc.iter()):
            raise Problem("XML_BASE", "含 xml:base 的导航需要单独检查", "unchecked")
        links = list(toc[0].iter(HTML + "a"))
        if not links:
            raise Problem("EMPTY_TOC", "目录中没有可跳转的链接")
        previous = None
        for i, link in enumerate(links, 1):
            href = link.get("href", "")
            label = " ".join("".join(link.itertext()).split())
            row = dict(index=i, label=label, href=href, path=None, fragment=None, spine=None, state="error")
            group["toc"].append(row)
            try:
                path, frag = resolve(base, href)
                row.update(path=path, fragment=frag)
                self.check_file(path)
                if path not in by_path:
                    raise Problem("UNLISTED_TARGET", "将目标加入 manifest 或更正目录链接")
                if path not in spine_index:
                    raise Problem("OFF_SPINE", "目录目标没有列入 spine，请核对 idref 与目标章节")
                spine = spine_index[path]
                row["spine"] = spine["index"]
                ids = self.positions(path, by_path[path])
                if frag.startswith(("epubcfi(", "svgView(", ":~:text=")):
                    raise Problem("SPECIAL_FRAGMENT", "特殊片段语法需要阅读器验证", "unchecked")
                if frag and frag not in ids:
                    raise Problem("MISSING_ID", "在目标文档补回该 id，或将 href 指向现有 id")
                if frag and ids[frag] < 0:
                    raise Problem("AMBIGUOUS_ID", "目标 id 在文档内重复")
                pos = (spine["index"], ids.get(frag, 0))
                if previous and pos < previous:
                    self.issue(group, nav, f"toc[{i}] {label}", href,
                               Problem("TOC_BACKTRACK", "该链接跳到前一个成功链接之前，核对编排意图", "warning"), path)
                previous = pos
                row["state"] = "ok"
                spine["toc_hits"] += 1
            except Problem as exc:
                if exc.code == "EXTERNAL":
                    exc = Problem("EXTERNAL_TOC", "目录链接应指向本书的顶层内容文档或其中片段")
                row["state"] = exc.severity
                self.issue(group, nav, f"toc[{i}] {label}", href, exc, row["path"] or "")

    def run(self):
        container = self.xml(CONTAINER)
        roots = container.findall(OCF + "rootfiles/" + OCF + "rootfile")
        if container.tag != OCF + "container" or not roots:
            raise Problem("NO_ROOTFILE", "container.xml 缺少 rootfile 声明")
        for i, root in enumerate(roots, 1):
            href = root.get("full-path", "")
            group = dict(package=None, navigation=None, spine=[], toc=[], issues=[])
            self.report["renditions"].append(group)
            try:
                package, fragment = resolve("", href)
                if not package or fragment or root.get("media-type") != "application/oebps-package+xml":
                    raise Problem("INVALID_ROOTFILE", "rootfile 需要 OPF 文件及正确的 media-type")
                group["package"] = package
                self.package(package, group)
            except Problem as exc:
                self.issue(group, group["package"] or CONTAINER, f"rootfile[{i}]", href, exc)


def audit(path):
    report = dict(schema=1, book=Path(path).name, renditions=[], issues=[])
    try:
        with ZipFile(path) as archive:
            Book(archive, report).run()
    except (OSError, BadZipFile, Problem) as exc:
        report["issues"].append(dict(source=CONTAINER, location="container", href="", target="",
                                     code=getattr(exc, "code", "INPUT"), severity=getattr(exc, "severity", "error"),
                                     message=str(exc)))
    groups = report["renditions"]
    counts = Counter(i["severity"] for g in [report, *groups] for i in g["issues"])
    report["summary"] = dict(renditions=len(groups), spine=sum(len(g["spine"]) for g in groups),
                             toc=sum(len(g["toc"]) for g in groups),
                             reachable=sum(t["state"] == "ok" for g in groups for t in g["toc"]),
                             errors=counts["error"], warnings=counts["warning"], unchecked=counts["unchecked"])
    return report


def render(report):
    rows = [f"Spine Walk · {report['book']}"]
    for group in report["renditions"]:
        rows.append(f"\n{group['package']} → {group['navigation']}")
        for spine in group["spine"]:
            rows.append(f"  [{spine['index']:02}] {spine['path']}  linear={spine['linear']}  目录命中 {spine['toc_hits']}")
        for link in group["toc"]:
            rows.append(f"  {link['state']:9} {link['index']:02} {link['label']} → {link['href']}  [spine {link['spine'] or '—'}]")
    for group in [report, *report["renditions"]]:
        for issue in group["issues"]:
            rows.append(f"{issue['severity']} {issue['code']} {issue['source']} {issue['location']} "
                        f"{issue['href']} → {issue['target']}  {issue['message']}")
    s = report["summary"]
    rows.append(f"目录可达 {s['reachable']}/{s['toc']}，错误 {s['errors']}，提示 {s['warnings']}，待验证 {s['unchecked']}")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description="按阅读位置核对 EPUB 3 目录链接")
    parser.add_argument("epub", type=Path)
    parser.add_argument("--json", action="store_true", help="向标准输出写入 JSON 报告")
    args = parser.parse_args()
    report = audit(args.epub)
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
    if report["summary"]["errors"]:
        return 1
    if report["summary"]["unchecked"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
