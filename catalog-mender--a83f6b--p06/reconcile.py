"""Catalog entries and exact-key translation reconciliation."""
from collections import defaultdict
from dataclasses import dataclass, field, replace


@dataclass
class Entry:
    msgid: str
    context: str | None = None
    plural: str | None = None
    translations: dict[int, str] = field(default_factory=dict)
    comments: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    obsolete: bool = False
    line: int = 0

    @property
    def key(self):
        return self.context, self.msgid, self.plural

    @property
    def is_header(self):
        return self.key == (None, "", None)


def reconcile(template, locale, nplurals, suggest_archived=False):
    """Merge active message bodies. The caller handles the locale header."""
    by_key = {entry.key: entry for entry in locale if not entry.obsolete}
    candidates = defaultdict(list)
    if suggest_archived:
        for prior in locale:
            if prior.obsolete and any(prior.translations.values()):
                candidates[prior.key].append(prior)
    fresh_keys = set()
    output = []
    matched = suggested = ambiguous = 0
    for source in template:
        if source.obsolete:
            continue
        target = by_key.get(source.key)
        fresh_keys.add(source.key)
        slots = range(nplurals if source.plural is not None else 1)
        translations = dict.fromkeys(slots, "")
        notes = []
        flags = list(source.flags)
        proposed = False
        if target is not None:
            matched += 1
        elif candidates.get(source.key):
            histories = candidates[source.key]
            if len(histories) > 1:
                ambiguous += 1
            elif (set(histories[0].translations) == set(slots)
                  and all(histories[0].translations.values())):
                target = histories[0]
                proposed = True
                suggested += 1
        if target is not None:
            translations.update(target.translations)
            notes = [line for line in target.comments if not line.startswith(("#:", "#."))]
            if (proposed or "fuzzy" in target.flags) and "fuzzy" not in flags:
                flags.append("fuzzy")
        source_notes = [line for line in source.comments if line.startswith(("#:", "#."))]
        output.append(replace(source, translations=translations, flags=flags,
                              comments=notes + source_notes))
    retired = 0
    for entry in locale:
        if entry.obsolete:
            output.append(entry)
        elif entry.key not in fresh_keys:
            output.append(replace(entry, obsolete=True))
            retired += 1
    counts = dict(matched=matched, new=len(fresh_keys) - matched, retired=retired)
    if suggest_archived:
        counts.update(suggested=suggested, ambiguous=ambiguous)
    return output, counts
