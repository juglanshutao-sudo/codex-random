"""Single-feed, two-date aggregation and its origin-level evidence ledger."""
from datetime import date
from semantics import civil_slice, service_on

METRICS = ('service','late','civil','carry_in','carry_out')


def clock(seconds):
    hours, rem = divmod(seconds,3600)
    minutes, secs = divmod(rem,60)
    return f'{hours:02}:{minutes:02}:{secs:02}'


def counters():
    return {k:dict(scheduled=0,headway_min=0,headway_max=0) for k in METRICS}


def interval(count):
    return [count['scheduled']+count['headway_min'],count['scheduled']+count['headway_max']]


def delta(a,b):
    low_a, high_a = interval(a)
    low_b, high_b = interval(b)
    return [low_b-high_a, high_b-low_a]


def known_span(feed, day):
    if feed.publication:
        a,b = feed.publication
        return 'inside declared feed span' if a <= day <= b else 'outside declared feed span'
    if feed.earliest <= day <= feed.latest:
        return 'inside calendar span (no declared span)'
    return 'outside calendar span (no declared span)'


def day_report(feed, day, route_filter):
    day_num = day.toordinal()
    # Elapsed seconds may span multiple dates. UTC offsets at anchor and origin
    # can differ by under 48h; the padding includes backward civil attribution.
    first = max(feed.earliest.toordinal(),day_num - feed.max_time//86400 - 3)
    last = min(feed.latest.toordinal(),day_num + 3)
    routes = {}
    network = counters()
    ledger = []
    for number in range(first,last+1):
        source = date.fromordinal(number)
        same = source == day
        lower,upper = civil_slice(source,day,feed.zone)
        if not same and (upper <= 0 or lower > feed.max_time):
            continue
        for service, reason in sorted(service_on(source,feed.rules,feed.exceptions).items()):
            if reason == 'removed':
                continue
            for route,trip,span in feed.origins.get(service,()):
                if route_filter and route != route_filter:
                    continue
                civil = span.count(lower,upper)
                if not same and not civil[1]:
                    continue
                counts = {'civil':civil}
                if same:
                    before = span.count(upper=lower)
                    after = span.count(lower=upper)
                    counts.update(service=span.count(), late=span.count(lower=86400),
                                  carry_out=(before[0]+after[0],before[1]+after[1]))
                else:
                    counts['carry_in']=civil
                if route not in routes:
                    routes[route] = counters()
                for metric,(low,high) in counts.items():
                    for totals in (network,routes[route]):
                        if span.kind == 'headway':
                            totals[metric]['headway_min'] += low
                            totals[metric]['headway_max'] += high
                        else:
                            totals[metric]['scheduled'] += low
                evidence = dict(report_day=day.isoformat(),service_day=source.isoformat(),route_id=route,
                                service_id=service,calendar_rule=reason,trip_id=trip,kind=span.kind,
                                start=clock(span.start),end_exclusive='' if span.kind=='fixed' else clock(span.end),
                                headway_secs='' if span.kind=='fixed' else span.headway)
                for metric in METRICS:
                    evidence[metric+'_low'],evidence[metric+'_high'] = counts.get(metric,(0,0))
                ledger.append(evidence)
    status = service_on(day,feed.rules,feed.exceptions)
    service_routes = sum(interval(v['service'])[1] > 0 for v in routes.values())
    return dict(date=day.isoformat(),coverage=known_span(feed,day),calendar=dict(sorted(status.items())),
                service_routes=service_routes,network=network,routes=routes),ledger


def compare(feed, a, b, route_filter=None):
    if route_filter and route_filter not in feed.routes:
        raise ValueError(f'unknown route_id {route_filter!r}')
    left,ledger_a = day_report(feed,a,route_filter)
    if a==b:
        right,ledger_b = left,[]
    else:
        right,ledger_b = day_report(feed,b,route_filter)
    changes = lambda x,y: {k:([0,0] if a==b else delta(x[k],y[k])) for k in METRICS}
    route_changes={}
    zero=counters()
    for route in sorted(left['routes'].keys() | right['routes'].keys()):
        before=left['routes'].get(route,zero)
        after=right['routes'].get(route,zero)
        route_changes[route] = dict(name=feed.routes[route],change=changes(before,after))
    data=dict(schema='service-almanac/1',sha256=feed.digest,agency=feed.agencies,timezone=feed.zone.key,
              selected_route=route_filter,days=[left,right],change=changes(left['network'],right['network']),
              routes=route_changes,
              headway_model='Independent integer phase per active headway window; conservative nominal bounds, not observations.')
    return data, ledger_a+ledger_b
