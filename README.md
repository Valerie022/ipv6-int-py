# ipv6-int-py

Convert IPv6 addresses between their colon-hex string form and a packed 128-bit integer.

```python
from ipv6_int_py import ip_to_int, int_to_ip

n = ip_to_int("2001:db8::ff00:42:8329")
assert n == 0x20010DB8000000000000FF0000428329

s = int_to_ip(0x20010DB8000000000000FF0000428329)
assert s == "2001:db8::ff00:42:8329"
```

## Why this exists

Storing an IPv6 address as a `bytes` blob or as a string makes it awkward to use as a
sort key, as a dictionary key, or as an operand in bitwise arithmetic. Python's built-in
`int` is an arbitrary-precision integer, so a 128-bit address fits comfortably and all of
the usual operations work. The trade-off is that we have to define exactly which textual
forms are accepted and exactly which form is emitted.

We accept the RFC 4291 textual form, optionally compressed with at most one `::`. We reject
zone identifiers (`fe80::1%eth0`), IPv4-embedded literals (`::ffff:192.0.2.1`), and
anything that does not encode exactly 128 bits. We emit RFC 5952 canonical form: lowercase
hex, no leading zeros in a group, and the longest run of two or more zero groups replaced
by `::` (leftmost run on a tie). A single zero group is written as `0`, not compressed.

## Awkward edge

The `::` compression rule is where most implementations disagree. `1:0:0:2:0:0:0:3` has a
three-group zero run in the middle and a two-group run earlier; we compress the longer
run, producing `1:0:0:2::3`. If two runs have the same length we compress the leftmost one,
because that is what RFC 5952 recommends and it keeps the output stable across
implementations.

## API

- `ip_to_int(address: str) -> int` — parse an IPv6 literal. Raises `InvalidIPv6Address`
  (a subclass of `ValueError`) on malformed input, and `TypeError` if `address` is not a
  string.
- `int_to_ip(value: int) -> str` — format a 128-bit integer. Raises `InvalidIPv6Integer`
  (also a `ValueError`) if `value` is negative or at least `2**128`, and `TypeError` if
  `value` is not an integer.
- `InvalidIPv6Address` and `InvalidIPv6Integer` are exported from `ipv6_int_py`.
