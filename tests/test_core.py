"""Tests for :mod:`ipv6_int_py.core`.

These tests exercise the parser and formatter directly through the public
package namespace so that the exports in ``__init__`` are checked too.
"""

import unittest

from ipv6_int_py import InvalidIPv6Address, int_to_ip, ip_to_int
from ipv6_int_py.core import InvalidIPv6Integer


class IpToIntTests(unittest.TestCase):
    def test_full_form(self):
        self.assertEqual(
            ip_to_int("2001:0db8:0000:0000:0000:ff00:0042:8329"),
            0x20010DB8000000000000FF0000428329,
        )

    def test_compressed_form(self):
        self.assertEqual(ip_to_int("2001:db8::ff00:42:8329"), 0x20010DB8000000000000FF0000428329)

    def test_all_zeros(self):
        self.assertEqual(ip_to_int("::"), 0)

    def test_loopback(self):
        self.assertEqual(ip_to_int("::1"), 1)

    def test_leading_zeros_allowed(self):
        self.assertEqual(ip_to_int("0000:0000:0000:0000:0000:0000:0000:0001"), 1)

    def test_mixed_case_accepted(self):
        self.assertEqual(ip_to_int("2001:DB8::1"), ip_to_int("2001:db8::1"))

    def test_compression_at_start(self):
        self.assertEqual(ip_to_int("::ffff:0:0"), 0xFFFF00000000)

    def test_compression_at_end(self):
        self.assertEqual(ip_to_int("1:2:3:4:5:6:7::"), 0x00010002000300040005000600070000)

    def test_compression_in_middle(self):
        self.assertEqual(ip_to_int("1:2:3:4::7:8"), 0x00010002000300040000000000070008)

    def test_rejects_empty_string(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("")

    def test_rejects_too_few_groups(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("1:2:3:4:5:6:7")

    def test_rejects_too_many_groups(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("1:2:3:4:5:6:7:8:9")

    def test_rejects_double_colon_with_full_eight(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("1:2:3:4:5:6:7:8::")

    def test_rejects_two_double_colons(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("1::2::3")

    def test_rejects_group_too_long(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("12345::1")

    def test_rejects_non_hex_character(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("2001:db8::g")

    def test_rejects_zone_identifier(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("fe80::1%eth0")

    def test_rejects_ipv4_embedded(self):
        with self.assertRaises(InvalidIPv6Address):
            ip_to_int("::ffff:192.0.2.1")

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            ip_to_int(12345)


class IntToIpTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(int_to_ip(0), "::")

    def test_one(self):
        self.assertEqual(int_to_ip(1), "::1")

    def test_max(self):
        self.assertEqual(
            int_to_ip((1 << 128) - 1),
            "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
        )

    def test_no_compression_needed(self):
        self.assertEqual(
            int_to_ip(0x20010DB8000000000000FF0000428329),
            "2001:db8::ff00:42:8329",
        )

    def test_single_zero_group_not_compressed(self):
        # RFC 5952 says a single zero group must not be replaced by ``::``.
        self.assertEqual(
            int_to_ip(0x20010DB8000000010000000000000001),
            "2001:db8:0:1::1",
        )

    def test_leftmost_longest_run_wins(self):
        # Two runs of two zeros; the leftmost is compressed.
        value = 0x00010000000200000000000000000003
        self.assertEqual(int_to_ip(value), "1:0:2::3")

    def test_run_spanning_middle(self):
        self.assertEqual(
            int_to_ip(0x00010002000300040000000000070008),
            "1:2:3:4::7:8",
        )

    def test_rejects_negative(self):
        with self.assertRaises(InvalidIPv6Integer):
            int_to_ip(-1)

    def test_rejects_too_large(self):
        with self.assertRaises(InvalidIPv6Integer):
            int_to_ip(1 << 128)

    def test_rejects_non_int(self):
        with self.assertRaises(TypeError):
            int_to_ip("1")


class RoundTripTests(unittest.TestCase):
    def test_round_trip_known_addresses(self):
        addresses = [
            "::",
            "::1",
            "2001:db8::ff00:42:8329",
            "fe80::1",
            "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
            "1:2:3:4:5:6:7:8",
            "2001:db8:0:1::1",
        ]
        for addr in addresses:
            with self.subTest(addr=addr):
                self.assertEqual(int_to_ip(ip_to_int(addr)), addr)

    def test_round_trip_all_ones(self):
        self.assertEqual(ip_to_int(int_to_ip((1 << 128) - 1)), (1 << 128) - 1)


if __name__ == "__main__":
    unittest.main()
