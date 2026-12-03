"""Write repeatable QTI 3 item packages with explicit response processing."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


ITEM = 'http://www.imsglobal.org/xsd/imsqtiasi_v3p0'
CP = 'http://www.imsglobal.org/xsd/qti/qtiv3p0/imscp_v1p1'


def item_id(index):
    return f'ITEM_{index:04d}'


def node(parent, tag, text=None, **attributes):
    child = ET.SubElement(parent, tag, {k.replace('_', '-'): v for k, v in attributes.items()})
    child.text = text
    return child


def rich_text(parent, value):
    first, *remaining = value.split('\n')
    parent.text = first
    for line in remaining:
        node(parent, 'br').tail = line


def outcome(parent, identifier, cardinality, base_type):
    return node(parent, 'qti-outcome-declaration', identifier=identifier,
                cardinality=cardinality, base_type=base_type)


def value_assignment(parent, identifier, base_type, value):
    assign = node(parent, 'qti-set-outcome-value', identifier=identifier)
    node(assign, 'qti-base-value', value, base_type=base_type)


def feedback(parent, identifier, outcome_id, text):
    modal = node(parent, 'qti-modal-feedback', identifier=identifier,
                 outcome_identifier=outcome_id, show_hide='show')
    rich_text(node(modal, 'qti-content-body'), text)


def xml(root):
    # Pretty-printing inside mixed text can change prompts and labels.
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def item(q, identifier):
    root = ET.Element('qti-assessment-item', dict(xmlns=ITEM, identifier=identifier,
                      title=q.title, adaptive='false', **{'time-dependent': 'false'}))
    multi = q.kind == 'multiple'
    card = 'multiple' if multi else 'single'
    decl = node(root, 'qti-response-declaration', identifier='RESPONSE',
                cardinality=card, base_type='identifier')
    correct = node(decl, 'qti-correct-response')
    options = [(f'C{i}', c) for i, c in enumerate(q.choices, 1)]
    for key, c in options:
        if (multi and c.score > 0) or c.score == 1:
            node(correct, 'qti-value', key)
    floor = 0 if multi else min(0, *(c.score for c in q.choices))
    mapping = node(decl, 'qti-mapping', default_value='0', lower_bound=str(floor), upper_bound='1')
    for key, c in options:
        node(mapping, 'qti-map-entry', map_key=key, mapped_value=format(c.score, 'f'))
    score = outcome(root, 'SCORE', 'single', 'float')
    node(node(score, 'qti-default-value'), 'qti-value', '0')
    option_feedback = any(c.feedback for _, c in options)
    if option_feedback:
        outcome(root, 'SELECTED', card, 'identifier')
    if q.feedback:
        outcome(root, 'SUBMITTED', 'single', 'identifier')
    interaction = node(node(root, 'qti-item-body'), 'qti-choice-interaction',
                       response_identifier='RESPONSE', shuffle='false', max_choices='0' if multi else '1')
    rich_text(node(interaction, 'qti-prompt'), q.prompt)
    for key, c in options:
        rich_text(node(interaction, 'qti-simple-choice', identifier=key), c.label)

    process = node(root, 'qti-response-processing')
    cond = node(process, 'qti-response-condition')
    empty = node(cond, 'qti-response-if')
    node(node(empty, 'qti-is-null'), 'qti-variable', identifier='RESPONSE')
    value_assignment(empty, 'SCORE', 'float', '0')
    answered = node(cond, 'qti-response-else')
    node(node(answered, 'qti-set-outcome-value', identifier='SCORE'),
         'qti-map-response', identifier='RESPONSE')
    if option_feedback:
        node(node(answered, 'qti-set-outcome-value', identifier='SELECTED'),
             'qti-variable', identifier='RESPONSE')
    if q.feedback:
        value_assignment(answered, 'SUBMITTED', 'identifier', 'YES')
    for key, c in options:
        if c.feedback:
            feedback(root, key, 'SELECTED', c.feedback)
    if q.feedback:
        feedback(root, 'YES', 'SUBMITTED', q.feedback)
    return xml(root)


def write_member(z, name, data):
    info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    z.writestr(info, data, compress_type=ZIP_DEFLATED)


def write_bank(path: Path, questions):
    manifest = ET.Element('manifest', xmlns=CP, identifier='CHOICE_BANK')
    meta = node(manifest, 'metadata')
    node(meta, 'schema', 'QTI Package')
    node(meta, 'schemaversion', '3.0.0')
    node(manifest, 'organizations')
    resources = node(manifest, 'resources')
    with ZipFile(path, 'w') as z:
        for index, q in enumerate(questions, 1):
            key = item_id(index)
            href = f'items/{key}.xml'
            entry = node(resources, 'resource', identifier=key, type='imsqti_item_xmlv3p0', href=href)
            node(entry, 'file', href=href)
            write_member(z, href, item(q, key))
        write_member(z, 'imsmanifest.xml', xml(manifest))
