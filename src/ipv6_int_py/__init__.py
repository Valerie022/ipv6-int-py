"""IPv6 address to 128-bit integer conversion.

This package exposes :func:`ip_to_int` and :func:`int_to_ip` for translating
between canonical colon-hex IPv6 strings and Python integers in the range
``[0, 2**128)``.  It intentionally does not support IPv4-mapped notation,
zone identifiers, or IPv4 addresses; see the README for the rationale.
"""

from .core import (
    InvalidIPv6Address,
    InvalidIPv6Integer,
    int_to_ip,
    ip_to_int,
)

__all__ = [
    "ip_to_int",
    "int_to_ip",
    "InvalidIPv6Address",
    "InvalidIPv6Integer",
]
