#!/usr/bin/env python3
"""Compare the identity of repeated contact properties in two vCard 4 exports."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import ipaddress
import json
from pathlib import Path
import re
import sys

# Include these contact methods even when no global PID was supplied.
CONTACT = {"ADR", "EMAIL", "IMPP", "TEL", "URL"}
SINGLE = {"BEGIN", "END", "VERSION", "KIND", "N", "BDAY", "ANNIVERSARY",
          "GENDER", "PRODID", "REV", "UID", "BIRTHPLACE", "DEATHPLACE", "DEATHDATE"}
NAME = re.compile(r"[a-zA-Z0-9-]+")
UNRESERVED = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
URI = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*):(?://([^/?#]*))?([^?#]*)(\?[^#]*)?(#.*)?")
PERCENT = re.compile(r"%([0-9a-fA-F]{2})")


class InputError(ValueError):
    """An export cannot be safely parsed or scoped to a unique contact."""


def percent_key(value):
    def replace(match):
        char = chr(int(match[1], 16))
        return char if char in UNRESERVED else match[0].upper()
    return PERCENT.sub(replace, value)


def remove_dot_segments(path):
    """RFC 3986 §5.2.4, preserving repeated slashes."""
    out = []
    while path:
        if path.startswith(("../", "./")):
            path = path.split("/", 1)[1]
        elif path.startswith("/./") or path == "/.":
            path = "/" + path[3:]
        elif path.startswith("/../") or path == "/..":
            path = "/" + path[4:]
            if out:
                out.pop()
        elif path in (".", ".."):
            path = ""
        else:
            end = path.find("/", 1)
            if end == -1:
                end = len(path)
            out.append(path[:end])
            path = path[end:]
    return "".join(out)


def uri_key(raw):
    """Conservative URI comparison, validating the generic RFC 3986 syntax."""
    m = URI.fullmatch(raw)
    if (not m or re.search(r"[^a-zA-Z0-9:/?#\[\]@!$&'()*+,;=._~%-]", raw)
            or re.search(r"%(?![0-9A-Fa-f]{2})", raw)):
        raise ValueError(f"invalid absolute URI {raw!r}")
    scheme, authority, path, query, fragment = m.groups()
    scheme = scheme.lower()
    if any(c in (path + (query or "") + (fragment or "")) for c in "[]") or "#" in (fragment or "")[1:]:
        raise ValueError(f"invalid URI component in {raw!r}")
    parts = [scheme, ":"]
    if authority is not None:
        user, sep, hostport = authority.rpartition("@")
        if "@" in user or "[" in user or "]" in user:
            raise ValueError(f"invalid userinfo in {raw!r}")
        if hostport.startswith("["):
            match = re.fullmatch(r"\[([^]]+)](?::([0-9]*))?", hostport)
            if not match:
                raise ValueError(f"invalid IP literal in {raw!r}")
            literal, port = match.groups()
            if re.fullmatch(r"v[0-9a-f]+\.[a-zA-Z0-9._~!$&'()*+,;=:-]+",literal,re.I):
                host = "[" + literal.lower() + "]"
            else:
                if "%" in literal:
                    raise ValueError(f"unsupported scoped IP literal in {raw!r}")
                host = "[" + str(ipaddress.IPv6Address(literal)) + "]"
        else:
            match = re.fullmatch(r"([^:\[\]]*)(?::([0-9]*))?", hostport)
            if not match:
                raise ValueError(f"invalid host or port in {raw!r}")
            host, port = match.groups()
            # Preserve canonical upper-case digits in escapes after folding the host.
            host = percent_key(host.lower())
            host = PERCENT.sub(lambda t:t[0].upper(),host.lower())
        if scheme in ("http","https") and not host:
            raise ValueError(f"missing HTTP host in {raw!r}")
        port = (port or "").lstrip("0") or ("0" if port else "")
        if (scheme,port) in (("http","80"),("https","443")):
            port = ""
        parts.extend(("//", percent_key(user), sep, host, ":" + port if port else ""))
    elif scheme in ("http","https"):
        raise ValueError(f"missing HTTP authority in {raw!r}")
    path = percent_key(path)
    if authority is not None or path.startswith("/"):
        path = remove_dot_segments(path)
    if authority is not None and scheme in ("http","https") and not path:
        path = "/"
    if scheme == "urn":
        nid, colon, nss = path.partition(":")
        if colon:
            path = nid.lower() + colon + nss
            if nid.lower()=="uuid" and re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", nss):
                path = path.lower()
    return "".join(parts) + path + percent_key(query or "") + percent_key(fragment or "")


def split_quoted(s, separator, once=False):
    parts = []
    start = 0
    quoted = False
    for i, char in enumerate(s):
        if char == '"':
            quoted = not quoted
        elif char == separator and not quoted:
            parts.append(s[start:i])
            start = i + 1
            if once:
                return parts + [s[start:]]
    if quoted:
        raise ValueError("unclosed quoted parameter")
    return parts + [s[start:]]


@dataclass
class Field:
    line: int
    group: str
    name: str
    params: dict
    value: str


def field(line, number):
    head_value = split_quoted(line, ":", once=True)
    if len(head_value) != 2:
        raise ValueError("content line has no value delimiter")
    head, value = head_value
    identity, *parameters = split_quoted(head, ";")
    group, dot, name = identity.rpartition(".")
    if not NAME.fullmatch(name) or (dot and not NAME.fullmatch(group)):
        raise ValueError("invalid property name or group")
    params = defaultdict(list)
    for item in parameters:
        key, sep, encoded = item.partition("=")
        if not sep or not NAME.fullmatch(key):
            raise ValueError("malformed parameter")
        for elem in split_quoted(encoded, ","):
            if key.upper() == "PID":
                # RFC 6350 section 5.5 defines its own unquoted digits grammar.
                params["PID"].append(elem)
                continue
            if elem.startswith('"') and elem.endswith('"') and len(elem)>=2:
                elem = elem[1:-1]
            if '"' in elem:
                raise ValueError("illegal quote in parameter")
            # RFC 6868. A caret sequence cannot cross a parameter boundary.
            elem = re.sub(r"\^([nN\^'])", lambda m:{"n":"\n","^":"^","'":'"'}[m[1].lower()],elem)
            params[key.upper()].append(elem)
    return Field(number, group.upper(), name.upper(), dict(params), value)


def logical_lines(raw, source):
    # Unfold bytes first, even when a producer broke a UTF-8 code point.
    physical = raw.removeprefix(b"\xef\xbb\xbf").split(b"\n")
    logical = []
    for i, data in enumerate(physical, 1):
        if data.endswith(b"\r"):
            data = data[:-1]
        if any(c<32 and c!=9 for c in data) or 127 in data:
            raise InputError(f"{source}:{i}: invalid control character")
        if data.startswith((b" ", b"\t")):
            if not logical or not logical[-1][1]:
                raise InputError(f"{source}:{i}: orphan line continuation")
            logical[-1][1].extend(data[1:])
        else:
            logical.append((i, bytearray(data)))
    for i, data in logical:
        if data:
            try:
                yield i, data.decode("utf-8")
            except UnicodeDecodeError as e:
                raise InputError(f"{source}:{i}: invalid UTF-8") from e


def number_key(raw):
    if not re.fullmatch("[0-9]+",raw) or not raw.strip("0"):
        raise ValueError("expected positive decimal integer")
    return raw.lstrip("0")


def card_record(fields, source, diagnostics):
    if not fields or fields[0].name!="VERSION" or fields[0].value!="4.0" or sum(f.name=="VERSION" for f in fields)!=1:
        raise InputError(f"{source}: expected one VERSION:4.0 immediately after BEGIN:VCARD")
    uids = [f for f in fields if f.name=="UID"]
    if len(uids)!=1 or not uids[0].value:
        raise InputError(f"{source}:{fields[0].line}: each card needs one nonempty UID")
    u = uids[0]
    uid_type = [v.lower() for v in u.params.get("VALUE",["uri"])]
    try:
        if uid_type == ["uri"]:
            uid=("uri",uri_key(u.value))
        elif uid_type == ["text"]:
            uid=("text",u.value)
        else:
            raise ValueError("unsupported UID value type")
    except ValueError as e:
        raise InputError(f"{source}:{u.line}: {e}") from e

    def warn(f,code,detail):
        diagnostics.append({"side":source,"uid":uid[1],"line":f.line,"code":code,"detail":detail})
    maps = defaultdict(set)
    for f in fields:
        if f.name!="CLIENTPIDMAP":
            continue
        if "PID" in f.params:
            warn(f,"forbidden-pid","CLIENTPIDMAP cannot have a PID")
        index, sep, address = f.value.partition(";")
        try:
            if not sep:
                raise ValueError("expected source number followed by URI")
            index=number_key(index)
            maps[index].add(uri_key(address))
        except ValueError as e:
            warn(f,"invalid-map",str(e))
            # A bad second occurrence can contradict an otherwise valid mapping.
            if re.fullmatch(r"[0-9]+",index) and index.strip("0"):
                maps[number_key(index)].add(None)
    for i, aliases in maps.items():
        if len(aliases)>1:
            first=next(f for f in fields if f.name=="CLIENTPIDMAP" and f.value.split(";",1)[0].lstrip("0")==i)
            warn(first,"conflicting-map",f"source {i} has incompatible mappings")

    properties = []
    for f in fields:
        if f.name in SINGLE:
            if "PID" in f.params:
                warn(f,"forbidden-pid",f"{f.name} cannot have a PID")
            continue
        if f.name=="CLIENTPIDMAP" or (f.name not in CONTACT and "PID" not in f.params):
            continue
        ids=set()
        pids=f.params.get("PID",[])
        if not pids:
            warn(f,"missing-pid",f"{f.name} has no PID")
        for entry in pids:
            local, dot, alias = entry.partition(".")
            try:
                local=number_key(local)
                if dot:
                    alias=number_key(alias)
            except ValueError:
                warn(f,"invalid-pid",entry)
                continue
            if not dot:
                warn(f,"local-pid",f"{entry} has no source component")
            elif alias not in maps or len(maps[alias])!=1 or None in maps[alias]:
                warn(f,"unmapped-source",f"PID {entry} has no unique source URI")
            else:
                ids.add((local,next(iter(maps[alias]))))
        params={}
        for key, vals in f.params.items():
            if key=="PID":
                continue
            if key=="TYPE":
                vals=[part.lower() for val in vals for part in val.split(",")]
            if key in ("VALUE","LANGUAGE"):
                vals=[val.lower() for val in vals]
            params[key]=sorted(vals)
        properties.append({"line":f.line,"name":f.name,"group":f.group,"value":f.value,
                           "parameters":params,"pids":pids,"identities":sorted(ids)})
    return uid, properties


def read_book(raw,source,diagnostics):
    result = {}
    current = None
    for line,s in logical_lines(raw,source):
        try:
            f=field(s,line)
        except ValueError as e:
            raise InputError(f"{source}:{line}: {e}") from e
        marker=(f.name,f.value.upper())
        if marker==("BEGIN","VCARD") and current is None and not f.params and not f.group:
            current=[]
        elif marker==("END","VCARD") and current is not None and not f.params and not f.group:
            uid,props=card_record(current,source,diagnostics)
            if uid in result:
                raise InputError(f"{source}:{line}: duplicate UID {uid[1]!r}")
            result[uid]=props
            current=None
        elif current is None or f.name in ("BEGIN","END"):
            raise InputError(f"{source}:{line}: unexpected content or nested card")
        else:
            current.append(f)
    if current is not None:
        raise InputError(f"{source}: unterminated vCard")
    if not result:
        raise InputError(f"{source}: no vCards")
    return result


def compare_fields(uid, left, right):
    """Group same-name occurrences connected by a global identity, on either side."""
    rows = left + right
    parent=list(range(len(rows)))

    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for local, source in row["identities"]:
            k=(row["name"],local,source)
            if k in seen:
                parent[root(i)]=root(seen[k])
            else:
                seen[k]=i
    components=defaultdict(list)
    for i in range(len(rows)):
        components[root(i)].append(i)
    events=[]
    for indices in components.values():
        lrows=[rows[i] for i in indices if i<len(left)]
        rrows=[rows[i] for i in indices if i>=len(left)]
        a={k for r in lrows for k in r["identities"]}
        b={k for r in rrows for k in r["identities"]}
        if len(lrows)>1 or len(rrows)>1:
            status="ambiguous"
        elif lrows and rrows:
            fields=("group","value","parameters")
            status="unchanged" if all(lrows[0][f]==rrows[0][f] for f in fields) else "modified"
        elif not (a or b):
            status="unresolved"
        else:
            status="left-only" if lrows else "right-only"
        witnesses = defaultdict(lambda: {"left": [], "right": []})
        for side, members in (("left", lrows), ("right", rrows)):
            for member in members:
                for identity in member["identities"]:
                    witnesses[identity][side].append(member["line"])
        provenance = [{"pid": local, "source": source, **sides}
                      for (local, source), sides in sorted(witnesses.items())]
        events.append({"identity_witnesses": provenance, "uid":uid[1],"uid_type":uid[0],"property":rows[indices[0]]["name"],
                       "status":status,"left":lrows,"right":rrows,
                       "shared":[list(k) for k in sorted(a&b)]})
    return events


def audit(left,right):
    diagnostics=[]
    old=read_book(left,"left",diagnostics)
    new=read_book(right,"right",diagnostics)
    cards=[]
    events=[]
    for uid in sorted(set(old)|set(new)):
        cards.append({"uid":uid[1],"uid_type":uid[0],"sides":
                      [s for s,book in (("left",old),("right",new)) if uid in book]})
        events.extend(compare_fields(uid,old.get(uid,[]),new.get(uid,[])))
    return {"cards":cards,"counts":dict(sorted(Counter(e["status"] for e in events).items())),
            "events":events,"diagnostics":diagnostics}


def safe_text(value):
    # Keep field values, including escaped control characters, on one output line.
    return json.dumps(value,ensure_ascii=False)


def render(report):
    out=[]
    by_contact = defaultdict(list)
    for event in report["events"]:
        by_contact[(event["uid"], event["uid_type"])].append(event)
    for c in report["cards"]:
        out.append(f"UID {safe_text(c['uid'])} ({', '.join(c['sides'])})")
        for e in by_contact[(c["uid"], c["uid_type"])]:
            if e["status"] == "ambiguous":
                for witness in e["identity_witnesses"]:
                    out.append(f"  match {witness['pid']}@{witness['source']} "
                               f"left lines {witness['left']} / right lines {witness['right']}")
            out.append(f"  {e['status']:<11} {e['property']}")
            for side in ("left","right"):
                for r in e[side]:
                    ids=", ".join(f"{local}@{uri}" for local,uri in r["identities"]) or "?"
                    out.append(f"    {side}:{r['line']} {safe_text(r['value'])} [{ids}]")
                    if r["group"] or r["parameters"]:
                        out.append(f"      group={safe_text(r['group'])} parameters={safe_text(r['parameters'])}")
        out.append("")
    for d in report["diagnostics"]:
        out.append(f"! {d['side']}:{d['line']} {d['code']} {safe_text(d['detail'])}")
    out.append("Totals  "+", ".join(f"{k}={v}" for k,v in report["counts"].items()))
    return "\n".join(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left",type=Path,help="older UTF-8 vCard 4 export")
    parser.add_argument("right",type=Path,help="newer UTF-8 vCard 4 export")
    parser.add_argument("--json",action="store_true",help="write the full audit as UTF-8 JSON")
    parser.add_argument("--strict",action="store_true",help="exit 1 on diagnostic or ambiguous lineage")
    args=parser.parse_args()
    try:
        report=audit(args.left.read_bytes(),args.right.read_bytes())
    except (InputError,OSError) as e:
        parser.exit(2,f"lineage: {e}\n")
    print(json.dumps(report,ensure_ascii=False,indent=2) if args.json else render(report))
    return int(args.strict and bool(report["diagnostics"] or report["counts"].get("ambiguous")))


if __name__=="__main__":
    sys.exit(main())
