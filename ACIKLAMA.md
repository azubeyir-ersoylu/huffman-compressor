# Huffman Sıkıştırıcı — Kod Açıklaması

Bu belge `huffman.py` dosyasını adım adım anlatır. Kodu yanında açık tutarak okumanı öneririm.

---

## 1. Genel akış

```
SIKIŞTIRMA
dosya (byte'lar)
   │  count_frequencies   → her byte kaç kez geçiyor?      {97: 5, 98: 2, ...}
   ▼
frekans tablosu
   │  build_tree          → heap ile Huffman ağacı kur
   ▼
ağaç
   │  make_codes          → her byte için bit dizisi        {97: "0", 98: "101", ...}
   ▼
kod tablosu
   │  encode              → byte'ları kodlara çevir, bitleri 8'erli paketle
   ▼
sıkıştırılmış byte'lar + padding
   │  write_huff_file     → başlık (imza, padding, frekans tablosu) + veri
   ▼
dosya.txt.huff

AÇMA
dosya.txt.huff
   │  read_huff_file      → frekans tablosu, padding, veri
   │  build_tree          → AYNI ağacı yeniden kur
   │  decode              → bitleri oku, ağaçta yürü, yaprakta byte'ı yaz
   ▼
dosya.txt.out
```

Önemli nokta: **ağacın kendisini değil, frekans tablosunu** dosyaya kaydediyoruz.
Açarken aynı tabloyla aynı ağacı yeniden kurabiliyoruz, çünkü `build_tree` her seferinde aynı sırayla çalışır.

---

## 2. Fonksiyonlar (dosyadaki sırayla)

| Fonksiyon / Sınıf | Ne yapar |
|---|---|
| `Node` (sınıf) | Ağacın bir düğümü: `freq` (frekans), `symbol` (yapraksa byte değeri), `left`, `right` (çocuklar). |
| `Node.is_leaf()` | Çocuğu yoksa `True` döner — yani düğüm bir yapraktır. |
| `count_frequencies(data)` | `Counter` ile her byte'ın kaç kez geçtiğini sayar, sözlük döndürür. |
| `build_tree(frequencies)` | Her byte için bir yaprak oluşturup heap'e koyar. En küçük iki düğümü çıkarıp birleştirir, tek düğüm kalana kadar tekrarlar. Kalan düğüm köktür. |
| `make_codes(node, prefix, codes)` | Ağaçta kendini çağırarak (özyineleme / recursion) dolaşır. Sola giderken `"0"`, sağa giderken `"1"` ekler. Yaprağa varınca biriken diziyi o byte'ın kodu olarak kaydeder. |
| `encode(data, codes)` | Her byte'ın kodunu bit bit bir tamsayıya ekler. 8 bit dolunca bir byte olarak çıktıya yazar. Sonda eksik kalan bitleri 0 ile tamamlar ve kaç bit eklediğini (`padding`) döndürür. |
| `decode(encoded, padding, root)` | Sıkıştırılmış veriyi bit bit okur. Kökten başlar, `0` gelirse sola, `1` gelirse sağa gider. Yaprağa varınca byte'ı yazar ve köke döner. Sondaki `padding` kadar biti okumaz. |
| `write_huff_file(...)` | Başlığı ve veriyi `.huff` dosyasına yazar. |
| `read_huff_file(path)` | Başlığı okur, imzayı (`HUF1`) kontrol eder; bozuk dosyada `ValueError` fırlatır. |
| `compress_file(girdi, çıktı)` | Yukarıdaki sıkıştırma adımlarını sırayla çağırır, boyutları döndürür. |
| `decompress_file(girdi, çıktı)` | Açma adımlarını sırayla çağırır. |
| `default_output(komut, girdi)` | `-o` verilmediyse çıktı adını üretir: `x.txt → x.txt.huff`, `x.txt.huff → x.txt.out`. |
| `print_stats(orijinal, yeni)` | Boyutları ve küçülme yüzdesini yazar. Boş dosyada sıfıra bölmez. |
| `main(argv)` | `argparse` ile komutu okur, işi yapar, hataları yakalayıp anlaşılır mesaj basar. Başarıda `0`, hatada `1` döner. |

### Uç durumlar
- **Boş dosya:** frekans tablosu boş → `build_tree` `None` döner → hiç bit yazılmaz. Açarken `decode` boş veri döndürür.
- **Tek çeşit karakter (`aaaa`):** ağaç tek bir yapraktır, birleştirilecek ikinci düğüm yoktur. Bu yaprağa `"0"` kodu verilir; `aaaa` → `0000` olur. Açarken her bit bir `a` demektir.
- **Olmayan dosya:** `open` bir `FileNotFoundError` fırlatır; `main` bunu yakalar ve `Error: file not found: ...` yazar.

---

## 3. Heap neden kullanıldı?

Huffman algoritmasının her adımında "**en küçük frekanslı iki düğüm**" lazım.

- Düz bir listede bunu bulmak için her seferinde tüm listeyi taramak gerekir (yavaş).
- **Heap** (yığın), en küçük elemanı her zaman en başta tutan bir yapıdır.
  `heapq.heappop` en küçüğü hızlıca çıkarır, `heapq.heappush` yenisini doğru yere koyar.

```python
import heapq
h = []
heapq.heappush(h, 5)
heapq.heappush(h, 1)
heapq.heappush(h, 3)
print(heapq.heappop(h))  # 1  (her zaman en küçüğü)
```

Heap'e `(frekans, sıra_no, düğüm)` üçlüsü koyuyoruz. Python demetleri (tuple) soldan sağa karşılaştırır:
önce frekans, eşitse `sıra_no`. `sıra_no` hem `Node` nesnelerinin karşılaştırılmasını önler
(Python iki `Node`'u kıyaslayamaz) hem de ağacın **her çalıştırmada aynı** kurulmasını sağlar —
açarken aynı ağacı elde etmemiz şart.

---

## 4. Prefix-free kod neden geri açmayı mümkün kılıyor?

**Prefix-free (önek içermeyen):** hiçbir kod, başka bir kodun başlangıcı değildir.

Huffman'da byte'lar sadece **yapraklarda** durur. Bir kodun başka bir kodun başı olması için
o byte'ın başka bir byte'a giden yolun *üzerinde* olması gerekirdi — ama yapraklardan devam eden yol yoktur.

Örnek kodlar: `a = 0`, `b = 10`, `c = 11`

```
Bitler:  0 10 11 0 10
         a  b  c a  b
```

Bitleri soldan okurken yaprağa vardığımız an karakter **kesin olarak** bellidir, ayırıcıya gerek yoktur.

Kötü (prefix-free olmayan) örnek: `a = 0`, `b = 01`. `01` gelince "a sonra 1 ile başlayan bir şey mi?"
yoksa "b mi?" bilemeyiz. Huffman ağacı bu belirsizliği yapısı gereği engeller.

---

## 5. Kodda geçen Python temelleri

### `def` — fonksiyon tanımlama
```python
def topla(a, b):
    return a + b

print(topla(2, 3))  # 5
```
Varsayılan değerli parametre: `def make_codes(node, prefix="", codes=None)` — `prefix` verilmezse `""` olur.
(Not: varsayılan olarak `{}` değil `None` verip içeride `{}` oluşturuyoruz; çünkü `{}` varsayılanı
tüm çağrılar arasında *paylaşılır* ve sürpriz hatalara yol açar.)

### `dict` — sözlük (anahtar → değer)
```python
frekans = {97: 5, 98: 2}
frekans[99] = 1          # yeni anahtar ekle
print(frekans[97])       # 5
for anahtar in sorted(frekans):
    print(anahtar, frekans[anahtar])
```

### `list` — liste
```python
heap = []
heap.append(3)
print(len(heap))  # 1
print(heap[0])    # 3
```

### `for` — döngü
```python
for byte in b"ab":
    print(byte)   # 97, sonra 98 (bytes üzerinde dönünce sayılar gelir)

for i in range(3):
    print(i)      # 0, 1, 2
```

### `if` — koşul
```python
if bit == 0:
    node = node.left
else:
    node = node.right
```

### `class` — sınıf (kendi veri tipimiz)
```python
class Node:
    def __init__(self, freq, symbol=None):   # nesne oluşturulurken çalışır
        self.freq = freq                     # self = oluşturulan nesnenin kendisi
        self.symbol = symbol

    def is_leaf(self):
        return True

yaprak = Node(5, 97)
print(yaprak.freq)  # 5
```

### `with open(...)` — dosya açma
```python
with open("ornek.txt", "rb") as f:   # "rb" = read binary (byte olarak oku)
    data = f.read()
# with bloğu bitince dosya otomatik kapanır

with open("cikti.bin", "wb") as f:   # "wb" = write binary
    f.write(b"merhaba")
```
Metin (`"r"`) yerine **binary** (`"rb"`) açıyoruz; böylece Türkçe karakterler ya da resimler
kodlama (encoding) dönüşümüne uğramadan, olduğu gibi işlenir.

### `bytes` ve `bytearray`
```python
b = b"ab"            # bytes: değiştirilemez byte dizisi
print(b[0])          # 97
print(list("ç".encode("utf-8")))  # [195, 167]  → Türkçe 'ç' iki byte'tır

ba = bytearray()     # bytearray: değiştirilebilir, sonuna ekleyebiliriz
ba.append(65)
print(bytes(ba))     # b'A'

print((300).to_bytes(2, "big"))            # b'\x01,'  → sayıyı 2 byte'a çevir
print(int.from_bytes(b"\x01\x2c", "big"))  # 300       → geri çevir
```

### Bit işlemleri
| İşlem | Anlamı | Örnek |
|---|---|---|
| `x << 1` | Bitleri bir sola kaydır (sağa 0 ekle) | `0b101 << 1` → `0b1010` |
| `x >> 2` | Bitleri iki sağa kaydır | `0b1011 >> 2` → `0b10` |
| `x \| 1` | En sağdaki biti 1 yap (OR) | `0b1010 \| 1` → `0b1011` |
| `x & 1` | Sadece en sağdaki biti al (AND) | `0b1011 & 1` → `1` |

`encode` içinde bir byte'ı böyle dolduruyoruz:
```python
current = 0
for bit in "101":
    current = current << 1
    if bit == "1":
        current = current | 1
print(bin(current))  # 0b101
```

`decode` içinde bir byte'ın soldan `j`. bitini böyle okuyoruz:
```python
byte = 0b10110000
j = 2
bit = (byte >> (7 - j)) & 1   # 1
```

**Padding:** 13 bit ürettiysek ilk 8'i bir byte olur, kalan 5 bitin sağına 3 tane `0` ekleyip
ikinci byte'ı tamamlarız. `padding = 3` başlığa yazılır, açarken son 3 bit okunmaz.

---

## 6. Kendin dene

```bash
python huffman.py compress ornek.txt
python huffman.py decompress ornek.txt.huff
fc /b ornek.txt ornek.txt.out        # Windows: dosyalar aynı mı?
python -m unittest -v
```

Deneme fikirleri:
- `print(make_codes(build_tree(count_frequencies(b"abracadabra"))))` ile kodları gör.
- Çok küçük bir dosyayı (ör. `abc`) sıkıştır ve neden büyüdüğünü başlık boyutuyla açıkla.
