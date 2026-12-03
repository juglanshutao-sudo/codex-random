"""Piecewise-linear thermal tropopause analysis at discrete candidate heights."""
from bisect import bisect_left
from collections import Counter, defaultdict

FLOOR = 5000
CEILING = 22000
WINDOW = 2000
LIMIT = 2.0
TOL = 1e-9  # floating point tolerance, in °C/km


class Profile:
    def __init__(self, levels, max_gap):
        by_height = defaultdict(list)
        missing = Counter()
        for row in levels:
            if row.height_m is None:
                missing['GPH_'+row.raw[16:21].strip()] += 1
            if row.temp_c is None:
                missing['TEMP_'+row.raw[22:27].strip()] += 1
            if row.height_m is not None and row.temp_c is not None:
                by_height[row.height_m].append(row)
        self.z = sorted(by_height)
        self.groups = [by_height[h] for h in self.z]
        self.t = []
        duplicates = 0
        conflicts = []
        for h, group in zip(self.z, self.groups):
            values = {r.temp_c for r in group}
            if len(values) == 1:
                self.t.append(group[0].temp_c)
                duplicates += len(group)-1
            else:
                self.t.append(None)
                conflicts.append({'height_m':h,'rows':[r.record() for r in group]})
        self.max_gap = max_gap
        self.diagnostics = {'distinct_usable_heights':len(self.z)-len(conflicts),
                            'conflicts':conflicts,'identical_duplicate_rows':duplicates,
                            'missing_values':dict(missing)}

    def records(self, indices):
        return [r.record() for i in indices for r in self.groups[i]]

    def broken_edge(self, left, right):
        for i in (left,right):
            if self.t[i] is None:
                return 'conflicting_height', [i]
        if self.z[right] - self.z[left] > self.max_gap:
            return 'gap', [left,right]
        return None

    def interpolate(self, height, left, right):
        weight = (height-self.z[left])/(self.z[right]-self.z[left])
        return self.t[left] + weight*(self.t[right]-self.t[left])

    def evaluate(self, base):
        """Each secant slope is monotone or constant between native knots."""
        state = {'height_m':base, 'status':'unresolved','reason':None,
                 'base_rows':[],'local_lapse_c_per_km':None,'endpoint_lapse_c_per_km':None,
                 'witness':None}
        def blocked(reason, indices=()):
            state['barrier'] = {'kind':reason,'rows':self.records(indices)}
            if state['status'] != 'rejected':
                state['reason'] = reason
            return state

        n = len(self.z)
        if n == 0:
            return blocked('no_usable_pairs')
        j = bisect_left(self.z,base)
        if j == n:
            return blocked('top_short',[n-1])
        if self.z[j] == base:
            if self.t[j] is None:
                return blocked('conflicting_height',[j])
            temp = self.t[j]
            state['base_rows'] = self.records([j])
            j += 1
        else:
            if j == 0:
                return blocked('below_first_pair',[j])
            stop = self.broken_edge(j-1,j)
            if stop:
                return blocked(*stop)
            temp = self.interpolate(base,j-1,j)
            state['base_rows'] = self.records([j-1,j])

        end = base + WINDOW
        max_lapse = float('-inf')
        witness = None
        first_barrier = None
        first_upper = j
        while j < n:
            stop = self.broken_edge(j-1,j)
            if stop and first_barrier is None:
                first_barrier = stop
            height = min(self.z[j],end)
            is_knot = height == self.z[j]
            if stop and (not is_knot or self.t[j] is None):
                if height == end:
                    break
                j += 1
                continue
            upper_temp = self.t[j] if is_knot else self.interpolate(height,j-1,j)
            lapse = 1000*(temp-upper_temp)/(height-base)
            if j == first_upper and stop is None:
                state['local_lapse_c_per_km'] = lapse
                if lapse > LIMIT + TOL:
                    state.update(status='rejected',reason='local_lapse')
            if lapse > max_lapse + 1e-12:
                max_lapse = lapse
                witness = (height,[j] if is_knot else [j-1,j])
            if lapse > LIMIT + TOL and state['status'] != 'rejected':
                state.update(status='rejected',reason='window_lapse')
            if height == end:
                state['endpoint_lapse_c_per_km'] = lapse
                break
            j += 1
        if witness is not None:
            height, indices = witness
            state['witness'] = {'height_m':height, 'lapse_c_per_km':max_lapse,
                                'rows':self.records(indices)}
        if first_barrier is not None:
            return blocked(*first_barrier)
        if state['endpoint_lapse_c_per_km'] is not None:
            if state['status'] != 'rejected':
                state.update(status='passed',reason='full_window')
            return state
        if j == n:
            return blocked('top_short',[n-1])
        return blocked(*stop)


def analyze(header, rows, step, max_gap, at=None, trace=False, include_knots=False):
    profile = Profile(rows,max_gap)
    report = dict(header)
    reported = [r.record() for r in rows if r.subtype == 2]
    first_mark = min((r['height_m'] for r in reported),default=None) if all(
        r['height_m'] is not None for r in reported) else None
    results = []
    count = Counter()
    first_unknown = None
    passed = None
    last_rejected = None
    candidates = range(FLOOR, CEILING + 1, step)
    if include_knots:
        candidates = sorted(set(candidates).union(h for h in profile.z if FLOOR <= h <= CEILING))
        report['candidate_basis'] = 'regular_grid_and_native_heights'
    for h in candidates:
        candidate = profile.evaluate(h)
        count[candidate['reason']] += 1
        if trace:
            results.append(candidate)
        if candidate['status'] == 'passed':
            passed = candidate
            break
        if candidate['status'] == 'unresolved' and first_unknown is None:
            first_unknown = candidate
        if candidate['status'] == 'rejected':
            last_rejected = candidate

    if passed:
        status = 'earlier_unresolved' if first_unknown else 'first_confirmed'
    else:
        status = 'insufficient_coverage' if first_unknown else 'none_on_grid'
    report.update(status=status, grid_origin_m=FLOOR,search_upper_m=CEILING,step_m=step,
                  max_gap_m=max_gap,lowest_passing_m=passed['height_m'] if passed else None,
                  reported=reported, delta_to_lowest_reported_m=(
                      passed['height_m']-first_mark if passed and first_mark is not None else None),
                  pass_evidence=passed, first_unresolved=first_unknown,last_rejected=last_rejected,
                  tested_reasons=dict(count),diagnostics=profile.diagnostics)
    if at is not None:
        report['probe'] = profile.evaluate(at)
    if trace:
        report['trace'] = results
    return report
