"""Hand-sized V0 experiment. The two queues are permanently backlogged."""
import json


def measure(policy, horizon=22000):
    sizes = (100, 1000)
    credits = [0, 0]
    service = [0, 0]
    remaining = horizon
    flow = 0
    while remaining:
        if policy == "drr":
            credits[flow] += 1000
            count, credits[flow] = divmod(credits[flow], sizes[flow])
        else:
            count = 1
        sent = min(remaining, count * sizes[flow])
        service[flow] += sent
        remaining -= sent
        flow = 1 - flow
    return service


if __name__ == "__main__":
    rr, drr = measure("rr"), measure("drr")
    gain = (abs(rr[0] - 11000) - abs(drr[0] - 11000)) / 22000
    print(json.dumps(dict(rr=rr, drr=drr, gain=gain, criterion=0.25, passed=gain >= 0.25)))
