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
SHORT['ONIXmessage'] = 'ONIXMessage'
MAX_SIZE = 16 * 1024 * 1024
RETAIL_TYPES = {'01', '02', '03', '04'}
SUPPORTED_QUALIFIERS = {'', '05', '08'}
BASIC_PRICE_FIELDS = {
    'PriceAmount', 'CurrencyCode', 'PriceType', 'PriceQualifier', 'Territory', 'PriceDate',
    'Tax', 'PriceStatus', 'PrintedOnProduct', 'PositionOnProduct', 'PriceIdentifier',
    'j266', 'x301', 'x313', 'priceidentifier',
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
                item.update(state='review', detail=item['detail'] + ' (sales restriction)')
    else:
        # A missing market inherits the sales-rights territory. Complex rights need a partner review.
        rights = product.findall('PublishingDetail/SalesRights')
        publishing = product.find('PublishingDetail')
        if (not rights or publishing.find('ROWSalesRightsType') is not None or
                any(value(r, 'SalesRightsType') not in {'01', '02'} or
                    set(child.tag for child in r) - {'SalesRightsType', 'Territory'} for r in rights)):
            return [rule('market', 'review', 'implicit market; missing or complex sales-rights territory',
                         paths[block])]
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
        for i in supplier.findall('SupplierIdentifier') if value(i, 'IDValue')
    ]
    identity = tuple(sorted(ids)) if ids else name.casefold()
    return name, ids, (value(supplier, 'SupplierRole'), identity)


def audit_price(price, detail, paths, common, market, header, country, day, currency_filter, supplier_filter):
    name, ids, identity = supplier_information(detail)
    checks = market.copy()
    terms = [name, *(item[2] for item in ids)]
    supplier_state = 'included'
    if not any(terms) or len(detail.findall('Supplier')) != 1:
        supplier_state = 'review'
    elif supplier_filter and supplier_filter.casefold() not in [t.casefold() for t in terms]:
        supplier_state = 'excluded'
    checks.append(rule('supplier', supplier_state, name or str(ids), paths[detail]))
    if price.find('Territory') is not None:
        checks.append(territory_rule(price, 'price territory', country, paths))
    else:
        checks.append(rule('price territory', 'included', 'inherits market scope above', paths[price]))
    checks.append(rule('calendar', *price_window(price, day), paths[price]))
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
    extras = sorted({n.tag for n in price} - BASIC_PRICE_FIELDS)
    if extras or qualifier not in SUPPORTED_QUALIFIERS:
        checks.append(rule('terms', 'review', f'additional terms {extras}; qualifier {qualifier!r}', paths[price]))
    for tag in ('Territory', 'PriceAmount', 'CurrencyCode', 'PriceType', 'PriceQualifier'):
        if len(price.findall(tag)) > 1:
            checks.append(rule('structure', 'review', f'repeated singleton {tag}', paths[price]))
    states = {c['state'] for c in checks}
    result = dict(common, **fields, supplier=name, supplier_ids=ids, qualifier=qualifier, amount=amount,
                  availability=value(detail,'ProductAvailability'), path=paths[price], checks=checks,
                  state='excluded' if 'excluded' in states else ('review' if 'review' in states else 'included'))
    return result, identity


def evaluate(data, country, day, currency=None, supplier=None):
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
                                                country, day, currency, supplier)
                    offers.append(row)
                    if row['state'] == 'included':
                        key = (paths[product], identity, row['currency'], row['price_type'], row['qualifier'])
                        buckets[key].append(row)
    conflicts = []
    for rows in buckets.values():
        distinct = sorted({Decimal(row['amount']) for row in rows})
        if len(distinct) > 1:
            first = rows[0]
            conflicts.append(dict(record=first['record'], supplier=first['supplier'], currency=first['currency'],
                                  price_type=first['price_type'], qualifier=first['qualifier'],
                                  amounts=[str(v) for v in distinct], paths=[r['path'] for r in rows]))
    return dict(release=root.get('release'), sha256=hashlib.sha256(data).hexdigest(),
                query=dict(country=country, date=day.isoformat(), currency=currency, supplier=supplier),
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
            yield f"    {check['rule']}: {check['state']} | {check['detail']}"
            for e in check.get('evidence', []):
                yield f"      {e['state']} {e['detail']} @ {e['source']}"
    for c in report['conflicts']:
        yield f"POTENTIAL OVERLAP | {c['supplier']} | {', '.join(c['amounts'])} {c['currency']}"
        yield from ('  ' + path for path in c['paths'])
    for n in report['notices']:
        yield f"NOTICE | {n['detail']} | unpriced code {n.get('unpriced_type') or '-'} | {n['source']}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--country', required=True, help='two-letter country code')
    parser.add_argument('--date', required=True, metavar='YYYY-MM-DD')
    parser.add_argument('--currency', help='exact three-letter currency filter')
    parser.add_argument('--supplier', help='exact supplier name or identifier, case insensitive')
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
        report = evaluate(data, country, day, currency, args.supplier)
    except (OSError, ET.ParseError, ValueError) as exc:
        parser.exit(2, f'input error: {exc}\n')
    if args.format == 'json':
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print('\n'.join(lines(report)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
