"""Single-feed, two-date aggregation and its origin-level evidence ledger."""
from datetime import date, timedelta
from semantics import civil_ranges, partition_count, service_anchor, service_on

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


def calendar_drivers(feed, day, route_filter):
    """Counterfactual weekly vs effective origins for each touched route / service."""
    weekly = service_on(day,feed.rules,{})
    effective = service_on(day,feed.rules,feed.exceptions)
    for service,reason in sorted(effective.items()):
        by_route = {}
        for route,_,span in feed.origins.get(service,()):
            if route_filter is not None and route != route_filter:
                continue
            count = by_route.setdefault(route,dict(scheduled=0,headway_min=0,headway_max=0))
            low,high = span.count()
            if span.kind == 'headway':
                count['headway_min'] += low
                count['headway_max'] += high
            else:
                count['scheduled'] += low
        base_on = service in weekly
        active = reason != 'removed'
        for route,count in sorted(by_route.items()):
            row = dict(service_day=day.isoformat(),route_id=route,service_id=service,decision=reason,
                       weekly_active=int(base_on),effective_active=int(active))
            for key,value in count.items():
                row['weekly_'+key] = value if base_on else 0
                row['effective_'+key] = value if active else 0
            low,high = interval(count)
            if base_on == active:
                row['override_delta_low'],row['override_delta_high'] = 0,0
            elif active:
                row['override_delta_low'],row['override_delta_high'] = low,high
            else:
                row['override_delta_low'],row['override_delta_high'] = -high,-low
            yield row


def day_report(feed, day, route_filter, with_ledger):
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
        ranges = civil_ranges(source,day,feed.zone)
        if not same and not any(high > 0 and low <= feed.max_time for low,high in ranges):
            continue
        anchor = service_anchor(source,feed.zone)
        for service, reason in sorted(service_on(source,feed.rules,feed.exceptions).items()):
            if reason == 'removed':
                continue
            for route,trip,span in feed.origins.get(service,()):
                if route_filter is not None and route != route_filter:
                    continue
                civil, outside = partition_count(span,ranges)
                if not same and not civil[1]:
                    continue
                counts = {'civil':civil}
                if same:
                    counts.update(service=span.count(), late=span.count(lower=86400),
                                  carry_out=outside)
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
                if not with_ledger:
                    continue
                end_offset = span.end-1
                if span.kind == 'scheduled':
                    end_offset = span.start + ((end_offset-span.start)//span.headway)*span.headway
                local_first = (anchor + timedelta(seconds=span.start)).astimezone(feed.zone)
                local_last = (anchor + timedelta(seconds=end_offset)).astimezone(feed.zone)
                evidence = dict(local_first=local_first.isoformat(),local_last=local_last.isoformat(),
                                report_day=day.isoformat(),service_day=source.isoformat(),route_id=route,
                                service_id=service,calendar_rule=reason,trip_id=trip,kind=span.kind,
                                start=clock(span.start),end_exclusive='' if span.kind=='fixed' else clock(span.end),
                                headway_secs='' if span.kind=='fixed' else span.headway)
                for metric in METRICS:
                    evidence[metric+'_low'],evidence[metric+'_high'] = counts.get(metric,(0,0))
                ledger.append(evidence)
    status = service_on(day,feed.rules,feed.exceptions)
    route_counts = [interval(v['service']) for v in routes.values()]
    route_range = [sum(bounds[end] > 0 for bounds in route_counts) for end in (0,1)]
    return dict(date=day.isoformat(),coverage=known_span(feed,day),calendar=dict(sorted(status.items())),
                service_routes=route_range[1],service_routes_range=route_range,network=network,routes=routes),ledger


def compare(feed, a, b, route_filter=None, with_ledger=False):
    if route_filter is not None and route_filter not in feed.routes:
        raise ValueError(f'unknown route_id {route_filter!r}')
    left,ledger_a = day_report(feed,a,route_filter,with_ledger)
    if a==b:
        right,ledger_b = left,[]
    else:
        right,ledger_b = day_report(feed,b,route_filter,with_ledger)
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
