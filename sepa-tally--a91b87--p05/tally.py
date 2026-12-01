"""Audit control fields in a pain.001.001.09 EUR instructed-amount file."""
import argparse
import contextlib
import json
import re
import sys
from xml.etree import ElementTree as ET

from money import cents, euros


NS = '{urn:iso:std:iso:20022:tech:xsd:pain.001.001.09}'
MAX_BYTES = 16 * 1024 * 1024


class InputError(ValueError):
    """The document structure is insufficient for a reliable audit."""


class PlainXML(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise InputError('DTD declarations are outside the supported XML profile')


def nodes(parent, name):
    result = []
    for child in parent:
        if child.tag == NS + name:
            result.append(child)
        elif child.tag.rsplit('}', 1)[-1] == name:
            raise InputError(f'{name} has an unexpected namespace')
    return result


def required(parent, name):
    items = nodes(parent, name)
    if len(items) != 1:
        raise InputError(f'expected exactly one {name} element')
    return items[0]


def scalar(node):
    if len(node):
        raise ValueError('expected a scalar value without child elements')
    return (node.text or '').strip(' \t\n\r')


def parse_count(value):
    if not re.fullmatch(r'[0-9]{1,15}', value):
        raise ValueError('expected 1 to 15 ASCII digits')
    return int(value)


def read_control(node, field, path, parse, findings):
    children = nodes(node, field)
    try:
        if len(children) != 1:
            raise ValueError(f'expected exactly one {field}, found {len(children)}')
        return parse(scalar(children[0]))
    except ValueError as exc:
        findings.append({'path': f'{path}/{field}', 'reason': str(exc)})
        return None


def audit_transfer(tx, path, findings):
    item_path = path + '/Amt'
    try:
        groups = nodes(tx, 'Amt')
        if len(groups) != 1:
            raise ValueError('expected one amount container')
        amounts = nodes(groups[0], 'InstdAmt')
        item_path += '/InstdAmt'
        if len(amounts) != 1 or len(groups[0]) != 1:
            raise ValueError('expected one instructed amount; equivalent or multiple amounts are outside this profile')
        amount = amounts[0]
        if amount.get('Ccy') != 'EUR':
            item_path += '/@Ccy'
            raise ValueError('expected EUR currency')
        return cents(scalar(amount), transfer=True)
    except ValueError as exc:
        findings.append({'path': item_path, 'reason': str(exc)})
        return None


def controls(node, path, observed_count, measurable_count, known_cents, findings):
    measured = known_cents if measurable_count == observed_count else None
    declared_count = read_control(node, 'NbOfTxs', path, parse_count, findings)
    declared_sum = read_control(node, 'CtrlSum', path, cents, findings)
    count_delta = None if declared_count is None else declared_count - observed_count
    sum_delta = None if declared_sum is None or measured is None else declared_sum - measured
    if count_delta:
        findings.append({'path': path + '/NbOfTxs', 'reason': f'declared minus observed = {count_delta}'})
    if sum_delta:
        findings.append({'path': path + '/CtrlSum', 'reason': f'declared minus measured = EUR {euros(sum_delta)}'})
    return {
        'path': path,
        'measurable_count': measurable_count, 'known_eur': euros(known_cents),
        'declared_count': declared_count, 'observed_count': observed_count, 'count_delta': count_delta,
        'declared_eur': None if declared_sum is None else euros(declared_sum),
        'measured_eur': None if measured is None else euros(measured),
        'sum_delta_eur': None if sum_delta is None else euros(sum_delta),
    }


def reconcile(raw):
    root = ET.fromstring(raw, parser=ET.XMLParser(target=PlainXML()))
    if root.tag != NS + 'Document':
        raise InputError('expected Document in the pain.001.001.09 namespace')
    message = required(root, 'CstmrCdtTrfInitn')
    header = required(message, 'GrpHdr')
    payment_blocks = nodes(message, 'PmtInf')
    if not payment_blocks:
        raise InputError('expected at least one PmtInf')
    batches, findings = [], []
    count = 0
    measurable_count = 0
    grand_total = 0
    for index, block in enumerate(payment_blocks, 1):
        path = f'PmtInf[{index}]'
        transfers = []
        measurable_in_batch = 0
        subtotal = 0
        transactions = nodes(block, 'CdtTrfTxInf')
        if not transactions:
            findings.append({'path': path + '/CdtTrfTxInf', 'reason': 'expected at least one transfer'})
        for position, tx in enumerate(transactions, 1):
            tx_path = f'{path}/CdtTrfTxInf[{position}]'
            amount = audit_transfer(tx, tx_path, findings)
            if amount is not None:
                measurable_in_batch += 1
                subtotal += amount
            transfers.append({'path': tx_path, 'amount_eur': None if amount is None else euros(amount)})
        batch = controls(block, path, len(transfers), measurable_in_batch, subtotal, findings)
        batch['transfers'] = transfers
        batches.append(batch)
        count += len(transfers)
        measurable_count += measurable_in_batch
        grand_total += subtotal
    group = controls(header, 'GrpHdr', count, measurable_count, grand_total, findings)
    return {'report_version': 1, 'profile': 'pain.001.001.09/EUR-InstdAmt',
            'status': 'differences' if findings else 'reconciled_controls',
            'group': group, 'batches': batches, 'findings': findings}


def text_report(data):
    if data['status'] == 'input_error':
        return f"INPUT ERROR  {data['error']}"
    lines = [f"SEPA tally  |  {data['status']}  |  EUR instructed amounts",
             'Scope       Count declared / observed     EUR declared / measured      EUR delta']
    def fmt(value):
        return 'unknown' if value is None else str(value)
    for row in [data['group'], *data['batches']]:
        count = f"{fmt(row['declared_count'])} / {row['observed_count']}"
        amounts = f"{fmt(row['declared_eur'])} / {fmt(row['measured_eur'])}"
        lines.append(f"{row['path']:<12}{count:<30}{amounts:<29}{fmt(row['sum_delta_eur'])}")
        if row['measured_eur'] is None:
            lines.append(f"  {row['measurable_count']}/{row['observed_count']} measurable; known EUR {row['known_eur']}")
    for problem in data['findings']:
        lines.append(f"  {problem['path']}  {problem['reason']}")
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help='XML input path, or - to read standard input')
    parser.add_argument('--json', action='store_true', help='emit JSON including per-transfer measurements')
    args = parser.parse_args()
    try:
        stream = contextlib.nullcontext(sys.stdin.buffer) if args.file == '-' else open(args.file, 'rb')
        with stream as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise InputError('input exceeds the 16 MiB limit')
        data = reconcile(raw)
        status = int(bool(data['findings']))
    except (ET.ParseError, InputError, LookupError, ValueError, OSError) as exc:
        if isinstance(exc, OSError):
            message = exc.strerror or 'input could not be read'
        elif isinstance(exc, ET.ParseError):
            line, column = exc.position
            message = f'invalid XML at line {line}, column {column}'
        elif isinstance(exc, InputError):
            message = str(exc)
        else:
            message = 'unsupported XML encoding or malformed XML input'
        data = {'report_version': 1, 'status': 'input_error', 'error': message}
        status = 2
    print(json.dumps(data, indent=2, ensure_ascii=False) if args.json else text_report(data))
    return status


if __name__ == '__main__':
    sys.exit(main())
