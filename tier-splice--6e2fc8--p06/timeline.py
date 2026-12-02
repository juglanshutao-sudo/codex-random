"""Clip half-open intervals in integer milliseconds and put them on an edit timeline."""


def project(interval, window, destination):
    begin = max(interval[0], window[0])
    end = min(interval[1], window[1])
    if end <= begin:
        return None
    shift = destination - window[0]
    return begin + shift, end + shift
