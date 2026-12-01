"""huffman.py için testler. Çalıştırmak için: python -m unittest -v"""

import os
import tempfile
import unittest

import huffman


class RoundTripTests(unittest.TestCase):

    # Her testten önce geçici bir klasör açılır; test bitince silinir.
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    # Veriyi dosyaya yazar, sıkıştırır, açar ve açılan veriyi döndürür.
    def round_trip(self, data):
        original = os.path.join(self.folder, "input.bin")
        packed = os.path.join(self.folder, "input.bin.huff")
        restored = os.path.join(self.folder, "input.bin.out")
        with open(original, "wb") as f:
            f.write(data)
        huffman.compress_file(original, packed)
        huffman.decompress_file(packed, restored)
        with open(restored, "rb") as f:
            return f.read()

    def test_normal_text(self):
        data = b"Huffman coding is a lossless data compression algorithm. " * 20
        self.assertEqual(self.round_trip(data), data)

    def test_turkish_text(self):
        data = "Çalışkan öğrenci ığdır'da şeker yedi. ĞÜŞİÖÇ ğüşıöç".encode("utf-8") * 10
        self.assertEqual(self.round_trip(data), data)

    def test_empty_file(self):
        self.assertEqual(self.round_trip(b""), b"")

    def test_single_repeated_character(self):
        self.assertEqual(self.round_trip(b"aaaa"), b"aaaa")

    def test_single_byte(self):
        self.assertEqual(self.round_trip(b"x"), b"x")

    def test_all_byte_values(self):
        data = bytes(range(256)) * 3
        self.assertEqual(self.round_trip(data), data)

    def test_text_actually_shrinks(self):
        data = b"abracadabra " * 500
        packed = os.path.join(self.folder, "a.huff")
        original = os.path.join(self.folder, "a.txt")
        with open(original, "wb") as f:
            f.write(data)
        before, after = huffman.compress_file(original, packed)
        self.assertLess(after, before)


class CommandLineTests(unittest.TestCase):

    def test_missing_file_returns_error(self):
        self.assertEqual(huffman.main(["compress", "no_such_file_123.txt"]), 1)

    def test_invalid_huff_file_returns_error(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = os.path.join(folder, "bad.huff")
            with open(bad, "wb") as f:
                f.write(b"not a huffman file")
            self.assertEqual(huffman.main(["decompress", bad]), 1)

    def test_default_output_names(self):
        self.assertEqual(huffman.default_output("compress", "a.txt"), "a.txt.huff")
        self.assertEqual(huffman.default_output("decompress", "a.txt.huff"), "a.txt.out")


if __name__ == "__main__":
    unittest.main()
