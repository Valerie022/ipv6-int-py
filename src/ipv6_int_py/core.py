"""Core conversion routines for IPv6 address <-> 128-bit integer.

The implementation deliberately avoids :mod:`ipaddress` so that the
representation is fully under our control and so that the same semantics are
trivial to port to other languages.  We accept only the RFC 4291 textual form
(optionally compressed with ``::``) and reject zone identifiers, IPv4-mapped
addresses, and embedded IPv4 dotted-quad tails.  That is a deliberate scope
choice: supporting dotted-quad tails requires a second parser and would make
``int_to_ip`` ambiguous about which textual form to emit.
"""

from __future__ import annotations

_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_GROUPS = 8
_GROUP_BITS = 16
_TOTAL_BITS = 128
_MAX_INT = (1 << _TOTAL_BITS) - 1

__all__ = ["ip_to_int", "int_to_ip", "InvalidIPv6Address"]


class InvalidIPv6Address(ValueError):
    """Raised when a string cannot be parsed as an IPv6 address.

    Subclassing :class:`ValueError` keeps the failure mode unsurprising for
    callers that already catch ``ValueError`` from ``int()``-style helpers.
    """


class InvalidIPv6Integer(ValueError):
    """Raised when an integer is outside the 128-bit address range."""


def _parse_group(token: str) -> int:
    if not token:
        raise InvalidIPv6Address("empty group in IPv6 address")
    if len(token) > 4:
        raise InvalidIPv6Address(
            "group %r has more than 4 hex digits" % (token,)
        )
    for ch in token:
        if ch not in _HEX_DIGITS:
            raise InvalidIPv6Address(
                "group %r contains non-hex character %r" % (token, ch)
            )
    return int(token, 16)


def ip_to_int(address: str) -> int:
    """Convert an IPv6 address string to a 128-bit integer.

    The accepted syntax is the textual form from RFC 4291 section 2.2: eight
    groups of one to four hexadecimal digits separated by colons, with at most
    one ``::`` run-length compression.  Leading zeros inside a group are
    permitted.  The empty string is rejected, as are zone identifiers
    (``%eth0``), IPv4-mapped literals (``::ffff:1.2.3.4``), and any form that
    would encode fewer or more than 128 bits.

    Args:
        address: The IPv6 address text to parse.

    Returns:
        An integer in ``[0, 2**128)``.

    Raises:
        InvalidIPv6Address: If ``address`` is not a well-formed IPv6 literal.
        TypeError: If ``address`` is not a ``str``.
    """
    if not isinstance(address, str):
        raise TypeError("address must be a str, got %r" % (type(address).__name__,))
    if not address:
        raise InvalidIPv6Address("empty string is not an IPv6 address")

    # A zone identifier is never part of the address proper; reject it rather
    # than silently dropping it, because dropping it would lose information
    # the caller probably cared about.
    if "%" in address:
        raise InvalidIPv6Address("zone identifiers are not supported: %r" % (address,))

    # Reject IPv4-mapped / IPv4-embedded forms explicitly.  The dotted quad
    # contains a dot, which is not a hex digit, so the group parser would
    # reject it anyway, but a dedicated message is more useful.
    if "." in address:
        raise InvalidIPv6Address("IPv4-embedded addresses are not supported: %r" % (address,))

    if address.count("::") > 1:
        raise InvalidIPv6Address("at most one '::' is allowed: %r" % (address,))

    if "::" in address:
        head_text, tail_text = address.split("::", 1)
        head = [g for g in head_text.split(":") if g != ""]
        tail = [g for g in tail_text.split(":") if g != ""]
        # ``::`` must stand for at least one zero group; otherwise the writer
        # should have written the eight groups literally.
        missing = _GROUPS - len(head) - len(tail)
        if missing < 1:
            raise InvalidIPv6Address(
                "'::' must compress at least one group: %r" % (address,)
            )
        groups = head + ["0"] * missing + tail
    else:
        parts = address.split(":")
        if len(parts) != _GROUPS:
            raise InvalidIPv6Address(
                "expected %d groups, got %d in %r" % (_GROUPS, len(parts), address)
            )
        groups = parts

    value = 0
    for token in groups:
        value = (value << _GROUP_BITS) | _parse_group(token)
    return value


def int_to_ip(value: int) -> str:
    """Convert a 128-bit integer to a canonical IPv6 address string.

    The output uses RFC 5952 canonical form: lowercase hexadecimal, no leading
    zeros in a group, and the longest run of two or more zero groups replaced
    by ``::`` (leftmost run wins on a tie).  A single zero group is written as
    ``0`` rather than being compressed, matching RFC 5952 section 4.2.2.

    Args:
        value: An integer in ``[0, 2**128)``.

    Returns:
        The canonical IPv6 address string.

    Raises:
        InvalidIPv6Integer: If ``value`` is negative or exceeds 128 bits.
        TypeError: If ``value`` is not an ``int`` (``bool`` is accepted
            because it is an ``int`` subclass, but it can only be 0 or 1).
    """
    if not isinstance(value, int):
        raise TypeError("value must be an int, got %r" % (type(value).__name__,))
    if value < 0 or value > _MAX_INT:
        raise InvalidIPv6Integer(
            "value %d is outside the 128-bit range [0, %d]" % (value, _MAX_INT)
        )

    groups = [
        (value >> (_GROUP_BITS * (7 - i))) & 0xFFFF for i in range(_GROUPS)
    ]

    # Find the longest run of zero groups of length >= 2.  Ties go to the
    # leftmost run, which is what RFC 5952 recommends.
    best_start = -1
    best_len = 0
    run_start = -1
    run_len = 0
    for i, g in enumerate(groups):
        if g == 0:
            if run_start < 0:
                run_start = i
                run_len = 1
            else:
                run_len += 1
        else:
            if run_len >= 2 and run_len > best_len:
                best_start = run_start
                best_len = run_len
            run_start = -1
            run_len = 0
    if run_len >= 2 and run_len > best_len:
        best_start = run_start
        best_len = run_len

    if best_start < 0:
        return ":".join("%x" % g for g in groups)

    head = ":".join("%x" % g for g in groups[:best_start])
    tail = ":".join("%x" % g for g in groups[best_start + best_len:])
    if not head and not tail:
        return "::"
    if not head:
        return "::" + tail
    if not tail:
        return head + "::"
    return head + "::" + tail
