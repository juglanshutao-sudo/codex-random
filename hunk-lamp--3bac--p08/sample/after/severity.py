"""Classify the urgency of a service incident."""


def level(errors):
    # A ten-error interval qualifies for an alert.
    if errors >= 50:
        return "critical"
    if errors >= 10:
        return "warning"
    return "normal"


def dashboard_label(errors):
    """Format the short label used by the operator dashboard."""
    severity = level(errors)
    return f"[{severity.upper()}]"
