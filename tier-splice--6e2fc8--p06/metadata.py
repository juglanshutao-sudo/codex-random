"""Carry forward licenses and the definitions referenced by selected EAF content."""
import xml.etree.ElementTree as ET


class Definitions:
    def __init__(self):
        self.locales = {}
        self.languages = {}
        self.external = {}
        self.licenses = {}

    def add_licenses(self, doc):
        for license_node in doc.findall("LICENSE"):
            signature = tuple(sorted(license_node.attrib.items())), license_node.text
            self.licenses[signature] = license_node

    def remap(self, attrs, source, check):
        result = dict(attrs)
        bindings = [
            ("LANG_REF", "LANGUAGE", self.languages),
            ("DEFAULT_LOCALE", "LOCALE", self.locales),
        ]
        for field, element, saved in bindings:
            if field not in result:
                continue
            key = result[field]
            definition = source[element].get(key)
            check(definition is not None, "metadata-ref", f"Missing {element} definition", id=key)
            check(key not in saved or saved[key] == definition.attrib, "definition-conflict",
                  f"Incompatible {element} definitions", id=key)
            saved[key] = definition.attrib
        if "EXT_REF" in result:
            key = result["EXT_REF"]
            definition = source["EXTERNAL_REF"].get(key)
            check(definition is not None, "metadata-ref", "Missing EXTERNAL_REF definition", id=key)
            signature = tuple(sorted((k, v) for k, v in definition.attrib.items() if k != "EXT_REF_ID"))
            if signature not in self.external:
                self.external[signature] = dict(signature, EXT_REF_ID=f"er{len(self.external) + 1}")
            result["EXT_REF"] = self.external[signature]["EXT_REF_ID"]
        return result

    def append_languages(self, doc):
        for tag, definitions in [("LOCALE", self.locales), ("LANGUAGE", self.languages)]:
            for attrs in definitions.values():
                ET.SubElement(doc, tag, attrs)

    def append_external(self, doc):
        for attrs in self.external.values():
            ET.SubElement(doc, "EXTERNAL_REF", attrs)
