"""Query declared ONIX 3.x prices for one country and calendar day."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


def value(node, tag):
    return (node.findtext(tag) or '').strip() if node is not None else ''


def membership(territory, country):
    """Resolve explicit countries and WORLD only."""
    included = value(territory, 'CountriesIncluded').split()
    regions = value(territory, 'RegionsIncluded').split()
    excluded = value(territory, 'CountriesExcluded').split()
    exceptions = value(territory, 'RegionsExcluded').split()
    detail = f'countries={included}; regions={regions}; excluded countries={excluded}; excluded regions={exceptions}'
    if not (included or regions) or (excluded and not regions) or (exceptions and not included):
        return 'review', detail + ' (incomplete territory)'
    if country in excluded:
        return 'excluded', detail
    if country in included or 'WORLD' in regions:
        return ('review' if exceptions else 'included'), detail
    return ('review' if regions else 'excluded'), detail


def price_window(price, day):
    bounds = {'14': None, '15': None}
    for entry in price.findall('PriceDate'):
        role, literal = value(entry, 'PriceDateRole'), value(entry, 'Date')
        field = entry.find('Date')
        fmt = field.get('dateformat') if field is not None else ''
        fmt = fmt or value(entry, 'DateFormat') or '00'
        if role == '24' and fmt == '06' and len(literal) == 16:
            parts = [('14', literal[:8]), ('15', literal[8:])]
        elif role in bounds and fmt == '00':
            parts = [(role, literal)]
        else:
            return 'review', f'unsupported price date role={role} format={fmt} value={literal}'
        for key, part in parts:
            try:
                if not re.fullmatch('[0-9]{8}', part):
                    raise ValueError
                parsed = date(int(part[:4]), int(part[4:6]), int(part[6:]))
            except ValueError:
                return 'review', f'invalid calendar date {part}'
            if bounds[key] is not None:
                return 'review', f'duplicate price date role {key}'
            bounds[key] = parsed
    start, end = bounds.values()
    detail = f'{start or "open"} through {end or "open"} (inclusive)'
    if start and end and start > end:
        return 'review', detail + ' (reversed)'
    if (start and day < start) or (end and day > end):
        return 'excluded', detail
    return 'included', detail


COMPOSITES = ('Header Product ProductSupply SupplyDetail Supplier SupplierIdentifier '
              'PublishingDetail SalesRights Market Territory Price PriceDate ProductIdentifier '
              'MarketPublishingDetail SalesRestriction Tax PriceCondition SalesOutlet '
              'NewSupplier PriceCoded').split()
SHORT = dict(zip(
    'a001 x449 x450 x451 x452 j151 j152 x462 j261 x476 b306 j260 b089 x456 '
    'm186 x310 j137 j292 j345 b221 b233 b244 j396 j192 a002'.split(),
    'RecordReference CountriesIncluded RegionsIncluded CountriesExcluded RegionsExcluded PriceAmount '
    'CurrencyCode PriceType PriceQualifier PriceDateRole Date DateFormat SalesRightsType ROWSalesRightsType '
    'DefaultCurrencyCode DefaultPriceType SupplierName SupplierRole SupplierIDType ProductIDType IDTypeName '
    'IDValue ProductAvailability UnpricedItemType NotificationType'.split()
))
SHORT.update({tag.lower(): tag for tag in COMPOSITES})
SHORT.update({'ONIXmessage': 'ONIXMessage', 'j263': 'MinimumOrderQuantity', 'j266': 'PriceStatus',
              'x470': 'TaxType', 'x471': 'TaxRateCode', 'x472': 'TaxRatePercent',
              'x473': 'TaxableAmount', 'x474': 'TaxAmount'})
MAX_SIZE = 16 * 1024 * 1024
RETAIL_TYPES = {'01', '02', '03', '04'}
SUPPORTED_QUALIFIERS = {'', '05', '08'}
BASIC_PRICE_FIELDS = {
    'PriceAmount', 'CurrencyCode', 'PriceType', 'PriceQualifier', 'Territory', 'PriceDate',
    'Tax', 'PriceStatus', 'PrintedOnProduct', 'PositionOnProduct', 'PriceIdentifier',
    'MinimumOrderQuantity', 'x301', 'x313', 'priceidentifier',
}


class SafeBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError('DTD declarations are unsupported')


def parse_message(data):
    if len(data) > MAX_SIZE:
        raise ValueError('input exceeds the 16 MiB limit')
    root = ET.fromstring(data, parser=ET.XMLParser(target=SafeBuilder()))
    namespace, _, original_root = root.tag.rpartition('}')
    version = root.get('release')
    if original_root not in {'ONIXmessage', 'ONIXMessage'} or version not in {'3.0', '3.1'}:
        raise ValueError('expected an ONIXMessage with release 3.0 or 3.1')
    dialect = 'short' if original_root == 'ONIXmessage' else 'reference'
    if namespace and namespace != '{http://ns.editeur.org/onix/' + version + '/' + dialect:
        raise ValueError('root namespace does not match the declared release and tag style')
    paths = {}
    def index(node, path, depth):
        if depth > 96:
            raise ValueError('XML nesting exceeds 96 levels')
        paths[node] = path
        foreign, _, local = node.tag.rpartition('}')
        if foreign == namespace:
            node.tag = SHORT.get(local, local)
        counts = Counter()
        for child in node:
            name = child.tag.rpartition('}')[2]
            counts[name] += 1
            index(child, f'{path}/{name}[{counts[name]}]', depth + 1)
    index(root, '/' + original_root, 0)
    return root, paths


def rule(name, state, detail, source):
    return dict(rule=name, state=state, detail=detail, source=source)


def fields_at(node, paths):
    """Return literal leaves so a partner can locate and inspect an unmodeled declaration."""
    return [dict(source=paths[leaf], value=(leaf.text or '').strip(), attributes=dict(leaf.attrib))
            for leaf in node.iter() if len(leaf) == 0]


def evidenced_rule(name, state, note, node, paths):
    return dict(rule(name, state, note, paths[node]), fields=fields_at(node, paths))


def territory_rule(node, name, country, paths):
    t = node.find('Territory')
    if t is None:
        return rule(name, 'review', 'territory not declared', paths[node])
    state, note = membership(t, country)
    return rule(name, state, note, paths[t])


def market_rules(product, block, country, paths):
    markets = block.findall('Market')
    if markets:
        results = [territory_rule(m, 'market territory', country, paths) for m in markets]
        for m, item in zip(markets, results):
            if m.find('SalesRestriction') is not None and item['state'] == 'included':
                item.update(state='review', detail=item['detail'] + ' (sales restriction)',
                            fields=[field for restriction in m.findall('SalesRestriction')
                                    for field in fields_at(restriction, paths)])
    else:
        # A missing market inherits the sales-rights territory. Complex rights need a partner review.
        rights = product.findall('PublishingDetail/SalesRights')
        publishing = product.find('PublishingDetail')
        if (not rights or publishing.find('ROWSalesRightsType') is not None or
                any(value(r, 'SalesRightsType') not in {'01', '02'} or
                    set(child.tag for child in r) - {'SalesRightsType', 'Territory'} for r in rights)):
            reasons = [] if publishing is None else [
                field for declaration in [*rights, *publishing.findall('ROWSalesRightsType')]
                for field in fields_at(declaration, paths)
            ]
            return [dict(rule('market', 'review', 'implicit market; missing or complex sales-rights territory',
                              paths[block]), fields=reasons)]
        results = [territory_rule(r, 'implicit market from sales rights', country, paths) for r in rights]
    states = {r['state'] for r in results}
    aggregate = 'included' if 'included' in states else ('review' if 'review' in states else 'excluded')
    # Components of a union are evidence; only the union determines applicability.
    return [dict(rule='market', state=aggregate, detail='union of market territories' if markets else
                 'inherited sales-rights territory', source=paths[block], evidence=results)]


def supplier_information(detail):
    supplier = detail.find('Supplier')
    name = value(supplier, 'SupplierName')
    ids = [] if supplier is None else [
        (value(i, 'SupplierIDType'), value(i, 'IDTypeName'), value(i, 'IDValue'))
        for i in supplier.findall('SupplierIdentifier')
    ]
    return name, ids, value(supplier, 'SupplierRole')


def valid_gln(code):
    return bool(re.fullmatch('[0-9]{13}', code)) and sum(
        int(digit) * (1 if pos % 2 == 0 else 3) for pos, digit in enumerate(code)
    ) % 10 == 0


def identify_suppliers(product, paths):
    """Link same-role suppliers via GLN or a named proprietary scheme in this product only."""
    details = product.findall('ProductSupply/SupplyDetail')
    by_alias = defaultdict(list)
    tokens, problems = {}, {}
    for detail in details:
        name, ids, role = supplier_information(detail)
        aliases = set()
        errors = set()
        if len(detail.findall('Supplier')) != 1 or not role or not (name or ids):
            errors.add('missing or ambiguous supplier declaration')
        for scheme, label, code in ids:
            if not (scheme and code):
                errors.add('incomplete supplier identifier')
            elif scheme == '06':
                if valid_gln(code):
                    aliases.add((role, scheme, '', code))
                else:
                    errors.add('invalid GLN length or check digit: ' + code)
            elif scheme == '01' and label:
                aliases.add((role, scheme, label, code))
        for token in aliases:
            by_alias[token].append(detail)
        tokens[detail], problems[detail] = aliases, errors

    results = {}
    for seed in details:
        if seed in results:
            continue
        group, stack, aliases, errors = {seed}, [seed], set(), set()
        while stack:
            detail = stack.pop()
            errors.update(problems[detail])
            for token in tokens[detail] - aliases:
                aliases.add(token)
                for linked in by_alias[token]:
                    if linked not in group:
                        group.add(linked)
                        stack.append(linked)
        schemes = defaultdict(set)
        for role, scheme, label, code in aliases:
            schemes[(scheme, label)].add(code)
        for namespace, values in sorted(schemes.items()):
            if len(values) > 1:
                errors.add(f'contradictory identifiers in {namespace}: {sorted(values)}')
        identity = min(paths[detail] for detail in group)
        basis = 'shared typed identifier' if aliases else 'same SupplyDetail only'
        names, identifiers = set(), set()
        for detail in group:
            name, ids, _ = supplier_information(detail)
            if name:
                names.add(name.casefold())
            identifiers.update(code for _, _, code in ids if code)
        for detail in group:
            results[detail] = identity, basis, sorted(errors), names, identifiers
    return results


def commercial_terms(price, quantity, paths, checks):
    # Only simple, single-basis price declarations can be compared.
    minimum = 1
    field = price.find('MinimumOrderQuantity')
    if field is not None:
        literal = (field.text or '').strip()
        if not re.fullmatch('[1-9][0-9]{0,8}', literal):
            checks.append(evidenced_rule('quantity', 'review', 'invalid or unsupported minimum quantity', field, paths))
        else:
            minimum = int(literal)
            state = 'review' if quantity is None else ('included' if quantity >= minimum else 'excluded')
            checks.append(rule('quantity', state, f'minimum {minimum}, queried {quantity}', paths[field]))
    status = value(price,'PriceStatus') or '00'
    if status not in {'00', '02'}:
        checks.append(evidenced_rule('price status', 'review', 'provisional or unknown status ' + status,
                                     price.find('PriceStatus'), paths))
    tax_basis = None
    taxes = price.findall('Tax')
    for tax in taxes:
        kind, rate, code = (value(tax, tag) for tag in ('TaxType', 'TaxRatePercent', 'TaxRateCode'))
        simple = (len(taxes) == 1 and kind in {'01','02','03'} and
                  re.fullmatch(r'[0-9]+(?:[.][0-9]+)?', rate) and
                  set(n.tag for n in tax) <= {'TaxType','TaxRatePercent','TaxRateCode'} and
                  len({n.tag for n in tax}) == len(tax))
        if simple:
            integer, _, fraction = rate.partition('.')
            fraction = fraction.rstrip('0')
            normalized = (integer.lstrip('0') or '0') + ('.' + fraction if fraction else '')
            tax_basis = (kind, code, normalized)
        checks.append(evidenced_rule('tax basis', 'included' if simple else 'review',
                                     str(tax_basis) if simple else 'complex or incomplete tax breakdown', tax, paths))
    for child in price:
        if child.tag not in BASIC_PRICE_FIELDS:
            checks.append(evidenced_rule('unsupported term', 'review', child.tag, child, paths))
    return minimum, status, tax_basis


def audit_price(price, detail, paths, common, market, header, country, day, currency_filter, supplier_filter,
                resolved_supplier, quantity):
    name, ids, role = supplier_information(detail)
    identity, basis, errors, names, identifiers = resolved_supplier
    checks = market.copy()
    supplier_state = 'included'
    if errors:
        supplier_state = 'review'
    elif supplier_filter and supplier_filter.casefold() not in names and supplier_filter not in identifiers:
        supplier_state = 'excluded'
    supplier_node = detail.find('Supplier')
    supplier_check = rule('supplier', supplier_state, '; '.join(errors) or basis,
                          paths.get(supplier_node, paths[detail]))
    supplier_check['declarations'] = [
        dict(scheme=scheme, namespace=label, identifier=code, source=paths[item])
        for item, (scheme, label, code) in zip(detail.findall('Supplier/SupplierIdentifier'), ids)
    ]
    checks.append(supplier_check)
    if price.find('Territory') is not None:
        checks.append(territory_rule(price, 'price territory', country, paths))
    else:
        checks.append(rule('price territory', 'included', 'inherits market scope above', paths[price]))
    calendar = rule('calendar', *price_window(price, day), paths[price])
    calendar['fields'] = [f for entry in price.findall('PriceDate') for f in fields_at(entry, paths)]
    checks.append(calendar)
    fields = {}
    for key, field, default in [('currency', 'CurrencyCode', 'DefaultCurrencyCode'),
                                ('price_type', 'PriceType', 'DefaultPriceType')]:
        node = price.find(field)
        if node is None and header is not None:
            node = header.find(default)
        fields[key] = (node.text or '').strip() if node is not None else ''
        val = fields[key]
        supported = bool(re.fullmatch('[A-Z]{3}', val)) if key == 'currency' else val in RETAIL_TYPES
        state = 'included' if supported else 'review'
        if key == 'currency' and supported and currency_filter and val != currency_filter:
            state = 'excluded'
        checks.append(rule(key, state, val or 'missing', paths.get(node, paths[price])))
    amount, qualifier = value(price, 'PriceAmount'), value(price, 'PriceQualifier')
    plain = re.fullmatch('[0-9]+(?:[.][0-9]+)?', amount)
    checks.append(rule('amount', 'included' if plain and Decimal(amount) > 0 else 'review',
                       amount or 'no numeric price', paths[price]))
    minimum, status, tax_basis = commercial_terms(price, quantity, paths, checks)
    if qualifier not in SUPPORTED_QUALIFIERS:
        checks.append(evidenced_rule('qualifier', 'review', 'unsupported qualifier ' + qualifier,
                                     price.find('PriceQualifier'), paths))
    for tag in ('Territory', 'PriceAmount', 'CurrencyCode', 'PriceType', 'PriceQualifier',
                'MinimumOrderQuantity', 'PriceStatus'):
        if len(price.findall(tag)) > 1:
            checks.append(rule('structure', 'review', f'repeated singleton {tag}', paths[price]))
    states = {c['state'] for c in checks}
    result = dict(common, **fields, supplier=name, supplier_role=role, supplier_identity_source=identity, supplier_ids=ids, qualifier=qualifier, amount=amount,
                  minimum_order=minimum, price_status=status, tax_basis=tax_basis,
                  availability=value(detail,'ProductAvailability'), path=paths[price], checks=checks,
                  state='excluded' if 'excluded' in states else ('review' if 'review' in states else 'included'))
    return result, identity


def evaluate(data, country, day, currency=None, supplier=None, quantity=None):
    if quantity is not None and (type(quantity) is not int or quantity < 1):
        raise ValueError('quantity must be a positive integer')
    root, paths = parse_message(data)
    offers, notices = [], []
    buckets = defaultdict(list)
    header = root.find('Header')
    products = root.findall('Product')
    if not products:
        raise ValueError('no Product elements found in this message')
    for product in products:
        ref = value(product, 'RecordReference')
        common = dict(record=ref, product_path=paths[product])
        notification = product.find('NotificationType')
        if value(product, 'NotificationType') == '05':
            notices.append(dict(common, source=paths[notification], notification='05',
                                ignored_prices=len(product.findall('ProductSupply/SupplyDetail/Price')),
                                detail='record deleted; residual prices disregarded'))
            continue
        suppliers = identify_suppliers(product, paths)
        issues = {}
        for detail, (identity, _, errors, _, _) in suppliers.items():
            if errors:
                issue = issues.setdefault(identity, dict(common, source=identity,
                                          detail='supplier identity requires review', errors=errors, fields=[]))
                for entity in detail.findall('Supplier'):
                    issue['fields'].extend(fields_at(entity, paths))
        notices.extend(issues.values())
        blocks = product.findall('ProductSupply')
        if not blocks:
            notices.append(dict(common, source=paths[product], detail='no ProductSupply in this snapshot'))
        for block in blocks:
            market = market_rules(product, block, country, paths)
            if not block.findall('SupplyDetail'):
                notices.append(dict(common, source=paths[block], detail='no SupplyDetail'))
            for detail in block.findall('SupplyDetail'):
                prices = detail.findall('Price')
                if not prices:
                    notices.append(dict(common, source=paths[detail], detail='no numeric price composite',
                                        unpriced_type=value(detail, 'UnpricedItemType'),
                                        supplier=value(detail.find('Supplier'), 'SupplierName')))
                for price in prices:
                    row, identity = audit_price(price, detail, paths, common, market, header,
                                                country, day, currency, supplier, suppliers[detail], quantity)
                    offers.append(row)
                    if row['state'] == 'included':
                        key = (paths[product], identity, row['currency'], row['price_type'], row['qualifier'],
                               row['minimum_order'], row['price_status'], row['tax_basis'])
                        buckets[key].append(row)
    conflicts = []
    for rows in buckets.values():
        distinct = sorted({Decimal(row['amount']) for row in rows})
        if len(distinct) > 1:
            first = rows[0]
            conflicts.append(dict(record=first['record'], supplier=first['supplier'], currency=first['currency'],
                                  price_type=first['price_type'], qualifier=first['qualifier'],
                                  minimum_order=first['minimum_order'], price_status=first['price_status'],
                                  tax_basis=first['tax_basis'], amounts=[str(v) for v in distinct], paths=[r['path'] for r in rows]))
    return dict(release=root.get('release'), sha256=hashlib.sha256(data).hexdigest(),
                query=dict(country=country, date=day.isoformat(), currency=currency, supplier=supplier, quantity=quantity),
                counts=dict(products=len(products), **Counter(row['state'] for row in offers)),
                offers=offers, conflicts=conflicts, notices=notices)


def lines(report):
    q = report['query']
    yield f"ONIX {report['release']} | {q['country']} | {q['date']} | {report['counts']}"
    for row in report['offers']:
        yield (f"{row['state'].upper():8} {row['record']} | {row['supplier']} | {row['amount']} "
               f"{row['currency']} | type {row['price_type']} | qualifier {row['qualifier'] or '-'}")
        yield '  ' + row['path']
        for check in row['checks']:
            yield f"    {check['rule']}: {check['state']} | {check['detail']} @ {check['source']}"
            for field in check.get('fields', []):
                yield f"      {field['value']} @ {field['source']}"
            for e in check.get('evidence', []):
                yield f"      {e['state']} {e['detail']} @ {e['source']}"
                for field in e.get('fields', []):
                    yield f"        {field['value']} @ {field['source']}"
    for c in report['conflicts']:
        yield f"POTENTIAL OVERLAP | {c['supplier']} | {', '.join(c['amounts'])} {c['currency']}"
        yield from ('  ' + path for path in c['paths'])
    for n in report['notices']:
        yield f"NOTICE | {n['detail']} @ {n['source']}"
        if 'ignored_prices' in n:
            yield f"  notification {n['notification']}; ignored {n['ignored_prices']} price entries"
        if n.get('unpriced_type'):
            yield f"  unpriced code {n['unpriced_type']}"
        for error in n.get('errors', []):
            yield '  ' + error
        for field in n.get('fields', []):
            yield f"  {field['value']} @ {field['source']}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--country', required=True, help='two-letter country code')
    parser.add_argument('--date', required=True, metavar='YYYY-MM-DD')
    parser.add_argument('--currency', help='exact three-letter currency filter')
    parser.add_argument('--supplier', help='supplier name (case insensitive) or exact identifier')
    parser.add_argument('--quantity', type=int, help='number of copies for minimum-order price checks')
    parser.add_argument('--format', choices=['text', 'json'], default='text')
    args = parser.parse_args(argv)
    try:
        country, currency = args.country.upper(), args.currency.upper() if args.currency else None
        if not re.fullmatch('[A-Z]{2}', country) or (currency and not re.fullmatch('[A-Z]{3}', currency)):
            raise ValueError('expected country and currency codes of 2 and 3 letters respectively')
        if not re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', args.date):
            raise ValueError('date must use YYYY-MM-DD')
        day = date.fromisoformat(args.date)
        with args.file.open('rb') as stream:
            data = stream.read(MAX_SIZE + 1)
        report = evaluate(data, country, day, currency, args.supplier, args.quantity)
    except (OSError, ET.ParseError, ValueError) as exc:
        parser.exit(2, f'input error: {exc}\n')
    if args.format == 'json':
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print('\n'.join(lines(report)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
