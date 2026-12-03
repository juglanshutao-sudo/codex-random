"""Review publisher declarations in ONIX 3 reference-tag messages."""
from collections import defaultdict
from dataclasses import dataclass
import re
from xml.etree import ElementTree as ET


ISO = frozenset("""
AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL
BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU
CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA
GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU
ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ
LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ
MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF
PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI
SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR
TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
""".split())
TYPE = {"01": "exclusive", "02": "non_exclusive", **dict.fromkeys(
    ("03", "04", "05", "06"), "not_for_sale")}
TYPE_LABELS = {
    "00": "权利未知或未说明", "01": "排他授权", "02": "非排他授权",
    "03": "声明不可售（原因未说明）", "04": "声明不可售（持排他权）",
    "05": "声明不可售（持非排他权）", "06": "声明不可售（未持权）",
    "07": "排他授权（附销售限制）", "08": "非排他授权（附销售限制）",
}
RIGHTS_ACTIONS = {"conflict": "rights_conflict", "overlap": "rights_overlap",
                  "review": "rights_review", "missing": "rights_missing"}
FIELDS = ("CountriesIncluded", "CountriesExcluded", "RegionsIncluded", "RegionsExcluded")


def markets(value):
    tokens = re.split(r"[\s,]+", value.strip().upper())
    invalid = sorted(set(tokens) - ISO)
    if invalid:
        raise ValueError("Expected ISO 3166-1 alpha-2 markets, got " + repr(invalid))
    return list(dict.fromkeys(tokens))


def region_may_apply(region, country):
    """A subdivision with an ISO country prefix is local to that country."""
    prefix, dash, _ = region.partition("-")
    return not (dash and prefix in ISO and prefix != country)


@dataclass
class Declaration:
    path: str
    code: str
    fields: dict
    restrictions: list
    invalid: list

    @classmethod
    def read(cls, node, number):
        path = f"PublishingDetail/SalesRights[{number}]"
        territories = node.findall("Territory")
        fields = {k: [] for k in FIELDS}
        invalid = []
        if len(territories) != 1:
            invalid.append("expected exactly one Territory")
        for territory in territories:
            for item in territory:
                if item.tag in fields:
                    fields[item.tag].extend((item.text or "").split())
                else:
                    invalid.append(f"unknown territory field {item.tag}")
            for name in FIELDS:
                nodes = territory.findall(name)
                if len(nodes) > 1 or any(not (n.text or "").strip() for n in nodes):
                    invalid.append(f"malformed {name}")
        for name in FIELDS[:2]:
            bad = sorted(set(fields[name]) - ISO)
            if bad:
                invalid.append(f"unknown {name}: {' '.join(bad)}")
        codes = [(x.text or "").strip() for x in node.findall("SalesRightsType")]
        return cls(path, " / ".join(codes), fields, restriction_paths(node, path), invalid)

    def scope(self, country):
        include, exclude, regions, excluded_regions = (self.fields[k] for k in FIELDS)
        if self.invalid:
            return "uncertain", ", ".join(self.invalid)
        if not (include or regions):
            return "uncertain", "no positive territory selector"
        if country in include and country in exclude:
            return "uncertain", f"{country} appears in both country selectors"
        if country in exclude:
            return "outside", f"{country} in CountriesExcluded"
        if country in include:
            basis = f"{country} in CountriesIncluded"
        elif "WORLD" in regions:
            basis = "WORLD in RegionsIncluded"
        elif any(region_may_apply(r, country) for r in regions):
            return "uncertain", "unexpanded RegionsIncluded: " + " ".join(regions)
        else:
            return "outside", f"{country} outside the included territory"
        if any(region_may_apply(r, country) for r in excluded_regions):
            return "uncertain", basis + ", unexpanded RegionsExcluded: " + " ".join(excluded_regions)
        return "match", basis

    def trace(self, country):
        applies, reason = self.scope(country)
        return dict(path=self.path, raw_type=self.code, scope=applies, reason=reason,
                    selectors=self.fields, restrictions=self.restrictions)


def restriction_paths(node, parent):
    return [f"{parent}/SalesRestriction[{n}] type={el.findtext('SalesRestrictionType', '?')}"
            for n, el in enumerate(node.findall("SalesRestriction"), 1)]


def contradictory(codes):
    known = set(codes) & TYPE.keys()
    classes = {TYPE[code] for code in known}
    grounds = known & {"04", "05", "06"}
    return len(classes) > 1 or len(grounds) > 1


def resolve(traces, fallback, global_restrictions):
    matched = [t for t in traces if t["scope"] == "match"]
    uncertain = [t for t in traces if t["scope"] == "uncertain"]
    codes = [t["raw_type"] for t in matched]
    issues = []
    if len(matched) > 1:
        issues.append("overlapping SalesRights")
    if uncertain:
        issues.append("territory needs manual review")
    if any(code not in TYPE for code in codes):
        issues.append("unsupported SalesRightsType")
    if any(t["restrictions"] for t in matched) or global_restrictions:
        issues.append("sales restriction needs manual review")
    if contradictory(codes):
        return "conflict", issues, False
    if uncertain or any(code not in TYPE for code in codes):
        return "review", issues, False
    if len(matched) > 1:
        return "overlap", issues, False
    if matched:
        return ("review" if issues else TYPE[codes[0]]), issues, False
    if not fallback:
        return "missing", issues + ["no applicable statement or ROW declaration"], False
    if not traces or len(fallback) != 1 or not fallback[0]["after_sales_rights"]:
        return "review", issues + ["ROW requires a preceding SalesRights and one fallback"], False
    code = fallback[0]["raw_type"]
    if code == "00":
        return "missing", issues + ["ROW explicitly unknown"], True
    if code not in TYPE:
        return "review", issues + ["unsupported ROWSalesRightsType"], True
    return ("review" if issues else TYPE[code]), issues, True


def describe_rights(status, statements):
    evidence = [s for s in statements if s["scope"] in {"match", "fallback"}]
    meanings = list(dict.fromkeys(s["raw_type"] + " " + s["type_label"] for s in evidence))
    if status == "conflict":
        return "同一国家同时命中互不相容的类别：" + "、".join(meanings) + "。请核对各条声明的国家范围。"
    if status == "overlap":
        return "同一国家由多条相容声明重复覆盖：" + "、".join(meanings) + "。请核对重复范围。"
    if status == "review":
        return "部分地域、类别或销售限制需要人工核对。"
    if status == "missing":
        return "ROW 明示权利未知。" if evidence else "没有覆盖该国的明确声明，且缺少可用的 ROW 声明。"
    return "出版社声明：" + "、".join(meanings) + "。"


def link_references(rows):
    """Locate every distinct product that shares an identifier in this review batch."""
    products = defaultdict(set)
    for row in rows:
        if row["record_reference"]:
            products[row["record_reference"]].add((row["file"], row["product"]))
    duplicates = {key: [{"file": file, "product": index} for file, index in sorted(locations)]
                  for key, locations in products.items() if len(locations) > 1}
    for row in rows:
        row["reference_occurrences"] = duplicates.get(row["record_reference"], [])
        if row["reference_occurrences"] and "duplicate_reference" not in row["action_reasons"]:
            row["action_reasons"].insert(0, "duplicate_reference")
            row["needs_action"] = True
    return rows


def audit_xml(data, countries, filename):
    if not countries or set(countries) - ISO:
        raise ValueError("A list of ISO 3166-1 alpha-2 markets is required")
    root = ET.fromstring(data)
    ns, _, name = root.tag.rpartition("}")
    if name != "ONIXMessage" or root.get("release") not in {"3.0", "3.1"}:
        raise ValueError("Expected ONIXMessage release 3.0 or 3.1 with reference tags")
    if ns:
        if ns[1:] not in {"http://ns.editeur.org/onix/3.0/reference",
                          "http://ns.editeur.org/onix/3.1/reference"}:
            raise ValueError("Unsupported ONIX namespace: " + ns[1:])
        for el in root.iter():
            if el.tag.startswith(ns + "}"):
                el.tag = el.tag[len(ns) + 1:]
            elif "}" not in el.tag:
                el.tag = "{}" + el.tag
    products = root.findall("Product")
    if not products:
        raise ValueError("No reference-tag Product records found")
    rows = []
    for index, product in enumerate(products, 1):
        reference = (product.findtext("RecordReference") or "").strip()
        details = product.findall("PublishingDetail")
        if len(details) > 1:
            raise ValueError(f"Product[{index}] contains multiple PublishingDetail elements")
        detail = details[0] if details else ET.Element("PublishingDetail")
        rules = [Declaration.read(el, n) for n, el in enumerate(detail.findall("SalesRights"), 1)]
        fallback = []
        seen_rule = False
        for el in detail:
            if el.tag == "SalesRights":
                seen_rule = True
            if el.tag == "ROWSalesRightsType":
                fallback.append(dict(path=f"PublishingDetail/ROWSalesRightsType[{len(fallback) + 1}]",
                                     raw_type=(el.text or "").strip(), after_sales_rights=seen_rule))
        global_restrictions = restriction_paths(detail, "PublishingDetail")
        for country in countries:
            traces = [rule.trace(country) for rule in rules]
            status, issues, used = resolve(traces, fallback, global_restrictions)
            if not reference:
                issues.append("missing RecordReference")
            sources = [dict(**t, scope="fallback" if used else "unused",
                            reason="remaining territory" if used else "fallback not applied")
                       for t in fallback]
            statements = traces + sources
            for statement in statements:
                statement["type_label"] = TYPE_LABELS.get(statement["raw_type"], "类别待核")
            action_reasons = [] if reference else ["missing_reference"]
            if status in RIGHTS_ACTIONS:
                action_reasons.append(RIGHTS_ACTIONS[status])
            rows.append(dict(file=filename, product=index, record_reference=reference, country=country,
                             status=status, issues=issues, statements=statements,
                             needs_action=bool(action_reasons), action_reasons=action_reasons,
                             explanation=describe_rights(status, statements),
                             restrictions=global_restrictions))
    return link_references(rows)
