# Huffman File Compressor

A small command-line file compressor written in pure Python (standard library only) using **Huffman coding**.
It works on raw bytes, so any file — UTF-8 text with Turkish characters, images, binaries — is restored exactly.

## How it works

1. **Count** how often each byte (0–255) appears in the file.
2. **Build a Huffman tree** with a min-heap: repeatedly merge the two least frequent nodes.
3. **Derive codes** by walking the tree (left = `0`, right = `1`). Frequent bytes get short codes, rare bytes get long ones.
4. **Encode** the file by replacing each byte with its code and packing the bits into bytes.
5. **Decode** by rebuilding the same tree from the stored frequency table and walking it bit by bit.
   Huffman codes are *prefix-free* (no code is the start of another), so the bit stream needs no separators.

## Usage

Requires Python 3.8+. No installation needed.

```bash
python huffman.py compress file.txt               # -> file.txt.huff
python huffman.py decompress file.txt.huff        # -> file.txt.out (never overwrites file.txt)
python huffman.py decompress file.txt.huff -o restored.txt
python huffman.py compress file.txt -o packed.huff
```

Run the tests:

```bash
python -m unittest -v
```

## Example output

```
> python huffman.py compress ornek.txt
Compressed 'ornek.txt' -> 'ornek.txt.huff'
Original size:   1530 bytes
Compressed size: 1245 bytes
Reduction:       18.6%

> python huffman.py decompress ornek.txt.huff
Decompressed 'ornek.txt.huff' -> 'ornek.txt.out' (1530 bytes)

> python huffman.py compress missing.txt
Error: file not found: 'missing.txt'
```

## File format (`.huff`)

All integers are big-endian.

| Offset | Size      | Field                                                      |
|--------|-----------|------------------------------------------------------------|
| 0      | 4 bytes   | Magic signature `HUF1`                                     |
| 4      | 1 byte    | Padding: number of zero bits added at the end (0–7)        |
| 5      | 2 bytes   | `N` = number of distinct byte values (0–256)               |
| 7      | `N` × 5   | Frequency table: 1 byte symbol + 4 byte count, sorted by symbol |
| 7+5N   | rest      | Huffman-encoded bit stream                                 |

The decoder rebuilds the exact same tree from the frequency table (ties are broken
deterministically by symbol order), then reads `8 × len(data) − padding` bits.

Edge cases:
- **Empty file** → header only (`N = 0`, no data).
- **Only one distinct byte** (e.g. `aaaa`) → the tree is a single leaf; that byte gets the code `0`.

## Notes and limitations

- **Small files can get bigger.** The header costs `7 + 5 × N` bytes, so a tiny file
  (or one with many distinct bytes and few repeats) may be larger after compression.
- Already-compressed data (ZIP, JPEG, MP3…) will barely shrink or will grow slightly.
- The whole file is read into memory, and each byte count is stored in 4 bytes, so
  files larger than ~4 GB are not supported. This is a learning project, not a replacement for `zip`.

## Project files

| File              | Purpose                                         |
|-------------------|-------------------------------------------------|
| `huffman.py`      | The compressor (single file)                    |
| `test_huffman.py` | `unittest` round-trip and error-case tests      |
| `ornek.txt`       | Sample Turkish text to try it on                |
| `ACIKLAMA.md`     | Step-by-step explanation of the code (Turkish)  |
