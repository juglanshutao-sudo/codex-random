"""Classify the urgency of a service incident."""


def level(errors):
    if errors > 10:
        return "warning"
    return "normal"


def dashboard_label(errors):
    """Format the short label used by the operator dashboard."""
    severity = level(errors)
    return severity.upper()
