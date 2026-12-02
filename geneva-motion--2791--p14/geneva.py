"""Ideal single-pin external Geneva kinematics, counterclockwise-positive angles."""
import argparse
import csv
import math
from pathlib import Path


def bounded(value, low, high, name):
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite in [{low}, {high}]")


class Geneva:
    def __init__(self, slots, center_mm, rpm):
        if type(slots) is not int or not 3 <= slots <= 1000:
            raise ValueError("slots must be an integer in [3, 1000]")
        bounded(center_mm, 1e-6, 1e6, "center-mm")
        bounded(rpm, 1e-4, 1e5, "rpm")
        self.slots, self.center, self.rpm = slots, center_mm, rpm
        self.half_step = math.pi / slots
        self.step = 2*self.half_step
        self.beta = math.pi/2 - self.half_step
        self.ratio = math.sin(self.half_step)
        self.radius = self.center*self.ratio
        self.moving_fraction = .5 - 1/slots
        self.period = 60/rpm
        self.input_omega = math.tau/self.period

    def at(self, time):
        bounded(time, -1e6*self.period, 1e6*self.period, "time in seconds")
        cycle = math.floor(time/self.period)
        # An exact product k*T can round below k when divided by T again.
        # Compare in the same time coordinate used to generate event timestamps.
        if time < cycle*self.period:
            cycle -= 1
        elif time >= (cycle+1)*self.period:
            cycle += 1
        start = cycle*self.period
        exit_time = (cycle+self.moving_fraction)*self.period
        fraction = (time-start)/self.period
        if time == start:
            fraction, state = 0, 'entry'
        elif time == exit_time:
            fraction, state = self.moving_fraction, 'exit'
        elif time < exit_time:
            state = 'drive'
        else:
            state = 'dwell'
        u = math.tau*fraction - self.beta
        sine, cosine = math.sin(u), math.cos(u)
        k = self.ratio
        den = (1-k*cosine)**2+(k*sine)**2
        wheel = -cycle*self.step
        omega = alpha = left = right = 0.0
        if state == 'drive':
            wheel -= self.half_step+math.atan2(k*sine, 1-k*cosine)
            omega = self.input_omega*k*(k-cosine)/den
            alpha = self.input_omega**2*k*(1-k*k)*sine/den**2
            left = right = alpha
        elif state in ('entry', 'exit'):
            edge = self.input_omega**2*math.tan(self.half_step)
            alpha = None
            if state == 'entry':
                right = -edge
            else:
                wheel -= self.step
                left = edge
        else:
            wheel -= self.step
        pin_x, pin_y = self.radius*cosine, self.radius*sine
        return dict(time_s=time, cycle=cycle, state=state,
                    slot=cycle % self.slots if state != 'dwell' else None,
                    phase_deg=360*fraction, wheel_rad=wheel, omega_rad_s=omega,
                    alpha_rad_s2=alpha, alpha_left_rad_s2=left, alpha_right_rad_s2=right,
                    pin_x_mm=pin_x, pin_y_mm=pin_y,
                    slot_radius_mm=math.hypot(pin_x-self.center, pin_y) if state != 'dwell' else None)


def event_grid(model, start, end):
    for t in (start, end):
        bounded(t, -1e6*model.period, 1e6*model.period, "time in seconds")
    limit = 1000*model.period
    rounding = math.ulp(start)+math.ulp(end)+math.ulp(limit)
    if end <= start or end-start > limit+rounding:
        raise ValueError("window must have positive length and span at most 1000 turns")
    times = {start, end}
    for cycle in range(math.floor(start/model.period)-1, math.ceil(end/model.period)+1):
        for fraction in (0, model.moving_fraction):
            t = (cycle+fraction)*model.period
            if start < t < end:
                times.add(t)
    return sorted(times)


def series(model, start, end, intervals):
    if type(intervals) is not int or not 1 <= intervals <= 100000:
        raise ValueError("intervals must be an integer in [1, 100000]")
    times = set(event_grid(model, start, end))
    times.update(start+(end-start)*i/intervals for i in range(1, intervals))
    for t in sorted(times):
        yield model.at(t)


def window_segments(model, start, end):
    """Clip each physical interval and locate its most negative angular velocity."""
    events = event_grid(model, start, end)
    for left, right in zip(events, events[1:]):
        p, q = model.at(left), model.at(right)
        drive = p['state'] in ('drive', 'entry')
        peak_time = left
        if drive:
            # Acceleration changes sign only at the middle of engagement.
            middle = (p['cycle']+model.moving_fraction/2)*model.period
            peak_time = max(left, min(middle, right))
        yield dict(from_s=left, to_s=right, duration_s=right-left, cycle=p['cycle'],
                   state='drive' if drive else 'dwell', slot=p['slot'] if drive else None,
                   wheel_delta_rad=q['wheel_rad']-p['wheel_rad'],
                   min_omega_rad_s=model.at(peak_time)['omega_rad_s'],
                   min_omega_time_s=peak_time)


def save_csv(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, first.keys())
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def export(model, start, end, intervals, dest):
    rows = list(series(model, start, end, intervals))
    dest.mkdir(parents=True, exist_ok=True)
    save_csv(dest/'motion.csv', rows)
    save_csv(dest/'window.csv', window_segments(model, start, end))
    move_s = model.moving_fraction*model.period
    save_csv(dest/'sectors.csv', [
        dict(state='drive', phase_start_deg=0, phase_end_deg=360*model.moving_fraction,
             duration_s=move_s),
        dict(state='dwell', phase_start_deg=360*model.moving_fraction, phase_end_deg=360,
             duration_s=model.period-move_s)])
    from plate import draw
    draw(model, dest/'plate.png')
    return (f"{model.slots} 槽 | 中心距 {model.center:g} mm | 主动轮 {model.rpm:g} rpm\n"
            f"每转 {model.period:.6g} s | 分度 {360*model.moving_fraction:g}° / {move_s:.6g} s | "
            f"停歇 {360*(1-model.moving_fraction):g}° / {model.period-move_s:.6g} s\n"
            f"从动轮每转推进 {-360/model.slots:g}° | 销半径 {model.radius:.6g} mm\n"
            f"时间窗 [{start:g}, {end:g}] s | {len(rows)} 行 | motion.csv · window.csv · sectors.csv · plate.png")


def main():
    p = argparse.ArgumentParser(description="分度轮手册 · 外槽轮运动学时序和教学图版")
    p.add_argument("--slots", type=int, default=4, help="槽数 3–1000")
    p.add_argument("--center-mm", type=float, default=80, help="两轴中心距，毫米")
    p.add_argument("--rpm", type=float, default=60, help="恒定逆时针输入转速")
    p.add_argument("--start-s", type=float, default=0, help="时间窗起点，秒，可以为负")
    p.add_argument("--end-s", type=float, help="时间窗终点，秒，默认从起点起一周期")
    p.add_argument("--intervals", type=int, default=360, help="时间窗的等分数，另含切换点")
    p.add_argument("--out", type=Path, required=True, help="保存计算结果的目录")
    args = p.parse_args()
    try:
        m = Geneva(args.slots, args.center_mm, args.rpm)
        end = args.start_s+m.period if args.end_s is None else args.end_s
        print(export(m, args.start_s, end, args.intervals, args.out))
    except (ValueError, OSError) as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
