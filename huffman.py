"""Huffman kodlama ile dosya sıkıştırma / açma aracı (sadece standart kütüphane)."""

import argparse
import heapq
import os
import sys
from collections import Counter

# .huff dosyasının ilk 4 byte'ı: dosyanın bizim formatımızda olduğunu gösteren imza.
MAGIC = b"HUF1"


# Ağacın bir düğümü. Yaprak düğümlerde 'symbol' bir byte değeridir (0-255),
# iç düğümlerde symbol None'dır ve left/right çocukları vardır.
class Node:
    def __init__(self, freq, symbol=None, left=None, right=None):
        self.freq = freq
        self.symbol = symbol
        self.left = left
        self.right = right

    # Düğüm bir yaprak mı? (Çocuğu yoksa yapraktır.)
    def is_leaf(self):
        return self.left is None and self.right is None


# Verideki her byte'ın kaç kez geçtiğini sayar. Örnek: b"aab" -> {97: 2, 98: 1}
def count_frequencies(data):
    return dict(Counter(data))


# Frekans tablosundan Huffman ağacını kurar ve kökü döndürür.
# Her adımda en küçük frekanslı iki düğümü heap'ten alıp birleştiririz.
def build_tree(frequencies):
    if not frequencies:
        return None
    heap = []
    order = 0  # Eşit frekanslarda sırayı belirler; böylece ağaç her seferinde aynı kurulur.
    for symbol in sorted(frequencies):
        heapq.heappush(heap, (frequencies[symbol], order, Node(frequencies[symbol], symbol)))
        order += 1
    while len(heap) > 1:
        freq1, _, left = heapq.heappop(heap)
        freq2, _, right = heapq.heappop(heap)
        parent = Node(freq1 + freq2, left=left, right=right)
        heapq.heappush(heap, (parent.freq, order, parent))
        order += 1
    return heap[0][2]


# Ağaçta gezerek her byte için bir bit dizisi (ör. "010") üretir.
# Sola gitmek "0", sağa gitmek "1" demektir.
def make_codes(node, prefix="", codes=None):
    if codes is None:
        codes = {}
    if node is None:  # Boş dosya: ağaç yok, kod da yok
        return codes
    if node.is_leaf():
        # Tek çeşit byte varsa ağaç sadece bir yapraktır; ona "0" kodunu veririz.
        codes[node.symbol] = prefix if prefix else "0"
        return codes
    make_codes(node.left, prefix + "0", codes)
    make_codes(node.right, prefix + "1", codes)
    return codes


# Veriyi kodlara çevirip bitleri 8'erli gruplar halinde byte'lara paketler.
# Son byte eksik kalırsa sağına 0 ekleriz; eklenen bit sayısı = padding.
def encode(data, codes):
    output = bytearray()
    current = 0      # Doldurulmakta olan byte
    bit_count = 0    # current içine kaç bit koyduk
    for byte in data:
        for bit in codes[byte]:
            current = current << 1      # Mevcut bitleri bir sola kaydır
            if bit == "1":
                current = current | 1   # En sağdaki biti 1 yap
            bit_count += 1
            if bit_count == 8:
                output.append(current)
                current = 0
                bit_count = 0
    padding = 0
    if bit_count > 0:
        padding = 8 - bit_count
        output.append(current << padding)
    return bytes(output), padding


# Bitleri tek tek okuyup ağaçta yürür; bir yaprağa varınca o byte'ı çıktıya yazar.
def decode(encoded, padding, root):
    output = bytearray()
    if root is None:
        return bytes(output)
    total_bits = len(encoded) * 8 - padding
    if root.is_leaf():
        return bytes([root.symbol]) * total_bits  # Tek çeşit byte: her bit bir sembol
    node = root
    for i in range(total_bits):
        byte = encoded[i // 8]
        bit = (byte >> (7 - i % 8)) & 1  # Byte içindeki i. biti (soldan) al
        if bit == 0:
            node = node.left
        else:
            node = node.right
        if node.is_leaf():
            output.append(node.symbol)
            node = root
    return bytes(output)


# .huff dosyasını yazar: imza, padding, frekans tablosu, ardından sıkıştırılmış bitler.
def write_huff_file(path, frequencies, padding, encoded):
    with open(path, "wb") as f:
        f.write(MAGIC)
        f.write(padding.to_bytes(1, "big"))
        f.write(len(frequencies).to_bytes(2, "big"))
        for symbol in sorted(frequencies):
            f.write(symbol.to_bytes(1, "big"))
            f.write(frequencies[symbol].to_bytes(4, "big"))
        f.write(encoded)


# .huff dosyasını okur ve (frekans tablosu, padding, sıkıştırılmış bitler) döndürür.
def read_huff_file(path):
    with open(path, "rb") as f:
        content = f.read()
    if len(content) < 7 or content[:4] != MAGIC:
        raise ValueError(f"'{path}' is not a valid .huff file.")
    padding = content[4]
    count = int.from_bytes(content[5:7], "big")
    position = 7
    frequencies = {}
    for _ in range(count):
        if position + 5 > len(content):
            raise ValueError(f"'{path}' is truncated or corrupted.")
        symbol = content[position]
        frequencies[symbol] = int.from_bytes(content[position + 1:position + 5], "big")
        position += 5
    return frequencies, padding, content[position:]


# Bir dosyayı sıkıştırır ve (orijinal boyut, yeni boyut) döndürür.
def compress_file(input_path, output_path):
    with open(input_path, "rb") as f:
        data = f.read()
    frequencies = count_frequencies(data)
    codes = make_codes(build_tree(frequencies))
    encoded, padding = encode(data, codes)
    write_huff_file(output_path, frequencies, padding, encoded)
    return len(data), os.path.getsize(output_path)


# Bir .huff dosyasını açar ve orijinal veriyi output_path'e yazar.
def decompress_file(input_path, output_path):
    frequencies, padding, encoded = read_huff_file(input_path)
    data = decode(encoded, padding, build_tree(frequencies))
    with open(output_path, "wb") as f:
        f.write(data)
    return len(data)


# Çıktı adı verilmediyse varsayılanı üretir: x -> x.huff, x.huff -> x.out
def default_output(command, input_path):
    if command == "compress":
        return input_path + ".huff"
    if input_path.endswith(".huff"):
        return input_path[:-len(".huff")] + ".out"
    return input_path + ".out"


# Sıkıştırma sonucunu ekrana yazar (boyutlar ve küçülme yüzdesi).
def print_stats(original, compressed):
    print(f"Original size:   {original} bytes")
    print(f"Compressed size: {compressed} bytes")
    if original == 0:
        print("Reduction:       n/a (empty file)")
    else:
        percent = (1 - compressed / original) * 100
        print(f"Reduction:       {percent:.1f}%")
        if percent < 0:
            print("Note: the file grew because of the header (common for small files).")


# Programın giriş noktası: komut satırını okur, işi yapar, hataları anlaşılır yazar.
def main(argv=None):
    parser = argparse.ArgumentParser(description="Huffman file compressor")
    parser.add_argument("command", choices=["compress", "decompress"])
    parser.add_argument("input", help="file to read")
    parser.add_argument("-o", "--output", help="output file name")
    args = parser.parse_args(argv)

    output = args.output or default_output(args.command, args.input)
    if os.path.abspath(output) == os.path.abspath(args.input):
        print("Error: output file must be different from the input file.", file=sys.stderr)
        return 1
    try:
        if args.command == "compress":
            original, compressed = compress_file(args.input, output)
            print(f"Compressed '{args.input}' -> '{output}'")
            print_stats(original, compressed)
        else:
            size = decompress_file(args.input, output)
            print(f"Decompressed '{args.input}' -> '{output}' ({size} bytes)")
    except FileNotFoundError as error:
        print(f"Error: file not found: '{error.filename}'", file=sys.stderr)
        return 1
    except (IsADirectoryError, PermissionError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
