"""Local EPUB 3 input and Media Overlay serialization."""
import posixpath as posix
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from lxml import etree as E

X = "{http://www.w3.org/1999/xhtml}"
O = "{http://www.idpf.org/2007/opf}"
S = "{http://www.w3.org/ns/SMIL}"
EP = "{http://www.idpf.org/2007/ops}"
XML = "{http://www.w3.org/XML/1998/namespace}"
CT = "{urn:oasis:names:tc:opendocument:xmlns:container}"
BLOCKS = {X+t for t in "p h1 h2 h3 h4 h5 h6 li dt dd figcaption blockquote td th pre".split()}
SPECIAL = {X+t for t in "img audio video ruby rt rp script style br sub sup abbr".split()}


def require(test, message):
    if not test:
        raise ValueError(message)


def parse(raw):
    parser = E.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)
    root = E.fromstring(raw, parser)
    require(not root.getroottree().docinfo.internalDTD or not root.getroottree().docinfo.internalDTD.entities(), "不支持 XML 实体声明")
    return root


def serial(root):
    return E.tostring(root, encoding="UTF-8", xml_declaration=True)


def resolve(base, ref):
    u = urlsplit(ref)
    path = unquote(u.path)
    require(not (u.scheme or u.netloc or u.query or path.startswith("/") or "\\" in path), f"需要本地 EPUB 相对引用 {ref!r}")
    name = posix.normpath(posix.join(posix.dirname(base), path)) if path else base
    require(name not in ("..", ".") and not name.startswith("../"), f"引用超出书包 {ref!r}")
    return name, unquote(u.fragment)


def relative(base, target):
    return quote(posix.relpath(target, posix.dirname(base)), safe="/")


def clock(raw):
    raw = raw.strip()
    pat = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s|min|h)?", raw)
    if pat:
        return Decimal(pat[1]) * {"ms": Decimal(".001"), "s": 1, None: 1, "min": 60, "h": 3600}[pat[2]]
    pat = re.fullmatch(r"(?:(\d+):)?([0-5]\d):([0-5]\d(?:\.\d+)?)", raw)
    require(pat, f"无效 SMIL 时间 {raw!r}")
    return Decimal(pat[1] or 0)*3600 + Decimal(pat[2])*60 + Decimal(pat[3])


def clock_string(s):
    h, r = divmod(s, 3600)
    m, sec = divmod(r, 60)
    left, dot, right = format(sec, "f").partition(".")
    return f"{int(h):02d}:{int(m):02d}:{left.zfill(2)}" + (dot+right if right else "")


def text_of(e):
    return " ".join("".join(e.itertext()).split())


def identifier(e, used, n):
    if e.get("id"):
        return e.get("id")
    value = f"retake-segment-{n}"
    while value in used:
        value += "x"
    used.add(value)
    e.set("id", value)
    return value


@dataclass
class Segment:
    key: str
    text: str
    role: tuple
    sensitive: bool
    clips: list = field(default_factory=list)


def segment(e, path, anchor):
    chain = [e, *e.iterancestors()]
    block = next((E.QName(x).localname for x in chain if x.tag in BLOCKS), E.QName(e).localname)
    lang = next((x.get(XML+"lang") or x.get("lang") for x in chain if x.get(XML+"lang") or x.get("lang")), "")
    types = tuple((x.get(EP+"type"), x.get("role")) for x in chain if x.get(EP+"type") or x.get("role"))
    sensitive = any(x.tag in SPECIAL or not isinstance(x.tag, str) or not x.tag.startswith(X)
                    or any(k.startswith("{http://www.w3.org/2001/10/synthesis}") for k in x.attrib)
                    or x.get("aria-label") or x.get("hidden") is not None for x in e.iter())
    # A local override can change spoken language even when flattened text matches.
    for child in e.iterdescendants():
        if not isinstance(child.tag, str):
            continue
        local = child.get(XML+"lang", child.get("lang"))
        if local is not None and local.casefold() != lang.casefold():
            sensitive = True
    sensitive |= any(x.get(EP+"type") in ("footnote", "endnote", "noteref") or x.get("hidden") is not None for x in chain)
    return Segment(path+"#"+anchor, text_of(e), (block, lang, types), sensitive)


def draft_segments(body, name, used):
    """Anchor leaf narration blocks and preserve uncovered mixed XHTML text in reading order."""
    blocks = {e for e in body.iter() if e.tag in BLOCKS and not any(
        c.tag in BLOCKS for c in e.iterdescendants())}
    fragments = set()
    # Split only uncovered text nodes. Existing inline elements and their attributes stay intact.
    for text in list(body.xpath(".//text()")):
        owner = text.getparent()
        parent = owner.getparent() if text.is_tail else owner
        if not text.strip() or any(e in blocks or e.tag in (X+"script", X+"style")
                                    for e in [parent, *parent.iterancestors()]):
            continue
        span = E.Element(X+"span")
        span.text = str(text)
        if text.is_tail:
            owner.tail = None
            owner.addnext(span)
        else:
            owner.text = None
            owner.insert(0, span)
        fragments.add(span)
    out = []
    for node in body.iter():
        if node in blocks or node in fragments:
            if text_of(node) or len(node):
                item = segment(node, name, identifier(node, used, len(out)+1))
                item.sensitive |= node in fragments
                out.append(item)
    return out


class Book:
    def __init__(self, path, narrated):
        with ZipFile(path) as z:
            files = [f for f in z.infolist() if not f.is_dir()]
            require(sum(f.file_size for f in files) <= 512*1024**2, "书包超出 512 MiB 工作范围")
            require(len(files)==len({f.filename for f in files}), "书包有重名条目")
            self.files = {f.filename: z.read(f) for f in files}
        require(self.files.get("mimetype")==b"application/epub+zip", "mimetype 不属于 EPUB")
        require("META-INF/encryption.xml" not in self.files and "META-INF/signatures.xml" not in self.files, "加密或签名书包需要单独处理")
        container = parse(self.files["META-INF/container.xml"])
        roots = container.findall(".//"+CT+"rootfile")
        require(len(roots)==1, "需要单一 rendition")
        self.opf = roots[0].get("full-path")
        self.root = parse(self.files[self.opf])
        require(self.root.tag == O+"package" and self.root.get("version","").startswith("3."), "需要 EPUB 3 package")
        self.manifest = self.root.find(O+"manifest")
        self.metadata = self.root.find(O+"metadata")
        self.natural_ends = {}
        self.items = {}
        self.types = {}
        for el in self.manifest.findall(O+"item"):
            key = el.get("id")
            require(key and key not in self.items, "manifest id 重复或为空")
            name, _ = resolve(self.opf, el.attrib["href"])
            require(name in self.files and name not in self.types, f"资源缺失或重复 {name}")
            self.items[key] = (el, name)
            self.types[name] = el.attrib["media-type"]
        self.chapters = {}
        self.titles = {}
        self.xml = {}
        self.chapter_item = {}
        for ref in self.root.find(O+"spine").findall(O+"itemref"):
            item, name = self.items[ref.attrib["idref"]]
            require(self.types[name]=="application/xhtml+xml" and name not in self.chapters, "书脊需由各不相同的 XHTML 构成")
            doc = parse(self.files[name])
            self.xml[name] = doc
            title = doc.find(".//"+X+"title")
            self.titles[name] = text_of(title) if title is not None else ""
            self.chapter_item[name] = item
            ids = {}
            for node in doc.xpath("//*[@id]"):
                anchor = node.attrib["id"]
                require(anchor and anchor not in ids, f"重复或空的 XHTML id {name}#{anchor}")
                ids[anchor] = node
            overlay = item.get("media-overlay")
            if narrated:
                self.chapters[name] = self.read_overlay(name, ids, overlay) if overlay else []
            else:
                require(not overlay, "新版已含 Media Overlay；请提供纯文字新版")
                body = doc.find(X+"body")
                require(body is not None, f"缺少 XHTML body {name}")
                used = set(ids)
                self.chapters[name] = draft_segments(body, name, used)
        require(self.chapters, "空书脊")
        if narrated:
            require(any(self.chapters.values()), "旧版没有可读的 SMIL 音频段")

    def read_overlay(self, name, ids, overlay):
        _, smil = self.items[overlay]
        require(self.types[smil]=="application/smil+xml", f"overlay 类型无效 {smil}")
        root = parse(self.files[smil])
        out = []
        seen = set()
        for par in root.iter(S+"par"):
            t, a = par.find(S+"text"), par.find(S+"audio")
            require(t is not None and a is not None, f"每个 par 需要 text 与 audio {smil}")
            chapter, anchor = resolve(smil,t.attrib["src"])
            audio, _ = resolve(smil,a.attrib["src"])
            require(chapter==name and anchor in ids and anchor not in seen, f"文字锚点重复或无效 {chapter}#{anchor}")
            require(self.types.get(audio) in ("audio/mpeg", "audio/mp4"), f"需要 manifest 中的 MP3 或 M4A {audio}")
            start, end = a.get("clipBegin", "0s"), a.get("clipEnd")
            if end is None:
                if audio not in self.natural_ends:
                    from physical_audio import natural_end
                    self.natural_ends[audio] = natural_end(self.files[audio], self.types[audio])
                end = self.natural_ends[audio]
            require(clock(end)>clock(start), f"音频时段无效 {audio}: {start}–{end}")
            seg = segment(ids[anchor],name,anchor)
            seg.sensitive |= any(el.get(EP+"type") for el in [par,*par.iterancestors()])
            clip = {"audio": audio, "begin": start, "end": end}
            if a.get("clipEnd") is None:
                clip["natural_end"] = True
            seg.clips.append(clip)
            out.append(seg)
            seen.add(anchor)
        return out


def pack(files, path):
    with ZipFile(path, "w") as z:
        for name in ["mimetype", *sorted(set(files)-{"mimetype"})]:
            zi=ZipInfo(name)
            zi.compress_type = ZIP_STORED if name=="mimetype" else ZIP_DEFLATED
            z.writestr(zi, files[name])


def add_overlays(old, new, rows, output, excerpts=None):
    """Build a draft using only accepted decisions, in revised spine order."""
    files = new.files.copy()
    audio_paths = {}
    total = Decimal(0)
    used_ids = set(new.root.xpath("//*[@id]/@id"))

    def item(prefix, suffix, mime, register=True):
        key = prefix
        index = 0
        while key in used_ids or posix.join(posix.dirname(new.opf), key+suffix) in files:
            index += 1
            key = prefix+str(index)
        used_ids.add(key)
        name = posix.join(posix.dirname(new.opf),key+suffix)
        if register:
            E.SubElement(new.manifest,O+"item",id=key,href=key+suffix,attrib={"media-type":mime})
        return key, name

    def duration(value, ref=None):
        attrs = {"property":"media:duration"}
        if ref:
            attrs["refines"]="#"+ref
        E.SubElement(new.metadata,O+"meta",attrs).text=clock_string(value)

    for chapter, segments in new.chapters.items():
        accepted = [r for r in rows if r["chapter"]==chapter and r["action"] in ("REUSE","RECORDED")]
        files[chapter]=serial(new.xml[chapter])
        if not accepted:
            continue
        key, name = item("retake-overlay",".smil","application/smil+xml")
        new.chapter_item[chapter].set("media-overlay",key)
        root = E.Element(S+"smil",nsmap={None:S[1:-1],"epub":EP[1:-1]},version="3.0")
        body = E.SubElement(root,S+"body")
        seq = E.SubElement(body,S+"seq",{EP+"textref":relative(name,chapter)})
        seconds = Decimal(0)
        for r in accepted:
            par = E.SubElement(seq,S+"par")
            anchor = r["target"].split("#",1)[1]
            E.SubElement(par,S+"text",src=relative(name,chapter)+"#"+quote(anchor,safe=""))
            clip = r["clips"][0]
            source = clip["audio"]
            excerpt = excerpts.get(r["target"]) if excerpts is not None else None
            if source not in audio_paths:
                mime = old.types[source]
                # Reserve the ordinary resource number so unaffected chapters keep their URLs.
                suffix = ".mp3" if mime == "audio/mpeg" else ".m4a"
                _, target = item("retake-audio", suffix, mime, register=excerpt is None)
                if excerpt is None:
                    files[target]=old.files[source]
                audio_paths[source]=target
            target, begin, end = audio_paths[source], clip["begin"], clip["end"]
            if excerpt is not None:
                _, target = item("retake-clip", ".mp3", "audio/mpeg")
                files[target] = excerpt.path.read_bytes()
                begin, end = "0s", format(excerpt.duration, "f") + "s"
            if excerpts is not None:
                mode = "copied" if excerpt is None else "isolated"
                exported = dict(audio=target, begin=begin, end=end, mode=mode)
                if excerpt is not None:
                    exported.update(natural_end=True, sample_rate=excerpt.rate,
                                    first_sample=excerpt.first, stop_sample=excerpt.stop)
                elif clip.get("natural_end"):
                    exported["natural_end"] = True
                r["export_clip"] = exported
            audio = E.SubElement(par, S+"audio", src=relative(name, target), clipBegin=begin)
            # Foliate may advance twice if timeupdate and ended both end an isolated file.
            if excerpt is None and not clip.get("natural_end"):
                audio.set("clipEnd", end)
            seconds += clock(end)-clock(begin)
        files[name]=serial(root)
        duration(seconds,key)
        total += seconds
    if total:
        duration(total)
    files[new.opf]=serial(new.root)
    pack(files,output)
    return str(total)

