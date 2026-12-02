"""Shared line-level review policy, used for new and saved sessions."""


def required_review(decisions, threshold):
    if not decisions:
        return 'no-observations'
    if not any(d['choice'] for d in decisions):
        return 'empty-consensus'
    if any(d['weight'] < threshold for d in decisions):
        return 'low-support'
    return ''
