import hashlib
import struct
import unittest

from tools.ion_lab import rename_entry


class IonTest(unittest.TestCase):
    def test_private_copy(self):
        header = bytearray(52 + 3 * 40)
        header[:6] = b"\x7fELF\x01\x01"
        struct.pack_into("<I", header, 32, 52)
        struct.pack_into("<H", header, 40, 52)
        struct.pack_into("<HHH", header, 46, 40, 3, 1)
        names = b"\0.dynstr\0"
        table = b"\0libion.so\0"
        struct.pack_into("<I", header, 52 + 40 + 16, len(header))
        struct.pack_into("<I", header, 52 + 80, 1)
        struct.pack_into("<II", header, 52 + 80 + 16, len(header)+len(names), len(table))
        data = bytes(header) + names + table + table
        digest = hashlib.sha256(data).hexdigest()
        output = rename_entry(data, digest, b"libkir.so")
        self.assertEqual(output, data.replace(b"libion.so", b"libkir.so", 1))
        with self.assertRaises(ValueError):
            rename_entry(data, digest, b"other.so")
        with self.assertRaises(ValueError):
            rename_entry(data + b"x", digest, b"libkir.so")
