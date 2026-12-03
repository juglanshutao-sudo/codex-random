"""Rates for delivery contracts.

Dispatch staff quote routes before shipment.
"""


def quote(zone):
    fee = (
        2 if zone == "local"
        else 8
    )
    if zone == "express":
        return (
            fee
            + 3
        )
    if zone == "remote":
        return fee * 2
    return fee
