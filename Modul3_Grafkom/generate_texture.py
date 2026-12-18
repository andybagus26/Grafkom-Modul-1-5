#!/usr/bin/env python3
"""
generate_texture.py
Texture prosedural PPM (P6, 512x512) untuk Gapura Wringin Lawang, berupa ATLAS dua bahan:
  - baris citra 448..511 (1/8 bawah, v OBJ 0..0.125): batu andesit abu-abu, blok 32x16 piksel
    -> dipakai tangga
  - baris citra 0..447 (v OBJ 0.125..1): bata merah Majapahit, bata 12x6 piksel dengan nat 1 piksel,
    susunan berselang (staggered) -> dipakai batur, kaki, badan, atap
generate_mymodel.py memetakan 1 satuan UV = 16 m, jadi 512 piksel = 16 m dan satu bata
12x6 piksel ~ 0,375 x 0,19 m (bata Majapahit memang besar).

Warna dasar dibaca dari ../shared/wringin_lawang.json (sama dengan model AR Modul 5). Setiap bata
memilih satu dari tiga warna bata lewat hash deterministik dari (baris, kolom), ditambah noise halus,
jadi texture sama persis di setiap run. Murni pustaka standar Python.
Lisensi: CC0 (dibuat sendiri oleh Andy Bagus untuk Praktikum Grafkom Modul 3).
"""

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "shared", "wringin_lawang.json")
STONE_ROWS = 64          # 1/8 bawah citra 512


def _hash(a, b):
    h = (a * 73856093) ^ (b * 19349663)
    h = (h ^ (h >> 13)) * 1274126177
    return (h ^ (h >> 16)) & 0xFFFFFFFF


def _clamp(v):
    return int(max(0, min(255, round(v))))


def generate_brick_texture(filename="texture.ppm", width=512, height=512, spec_path=SHARED):
    with open(spec_path, encoding="utf-8") as f:
        col = json.load(f)["colours_rgb"]
    bricks = [col["bata"], col["bata_gelap"], col["bata_terang"]]
    stone = col["andesit"]
    mortar_brick = [c * 0.62 for c in col["bata_gelap"]]
    mortar_stone = [c * 0.65 for c in stone]

    px = bytearray(width * height * 3)
    i = 0
    for y in range(height):
        in_stone = y >= height - STONE_ROWS
        for x in range(width):
            noise = math.sin(x * 0.37) * math.cos(y * 0.29) * 6.0 + math.sin(x * 0.05 + y * 0.07) * 5.0
            if in_stone:
                yy = y - (height - STONE_ROWS)
                row, bw, bh = yy // 16, 32, 16
                xo = (x + (bw // 2 if row % 2 else 0)) % width
                if yy % bh == 0 or xo % bw == 0:
                    base = mortar_stone
                else:
                    shade = (_hash(row, xo // bw) % 21) - 10
                    base = [c + shade for c in stone]
                rgb = [c + noise * 0.8 for c in base]
            else:
                row, bw, bh = y // 6, 12, 6
                xo = (x + (bw // 2 if row % 2 else 0)) % width
                if y % bh == 0 or xo % bw == 0:
                    rgb = [c + noise * 0.4 for c in mortar_brick]
                else:
                    base = bricks[_hash(row, xo // bw) % 3]
                    rgb = [c + noise for c in base]
            px[i:i + 3] = bytes(_clamp(c) for c in rgb)
            i += 3

    with open(filename, "wb") as f:
        f.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        f.write(px)
    print(f"Texture atlas bata + andesit ditulis ke '{filename}' ({width}x{height}, PPM P6)")


if __name__ == "__main__":
    generate_brick_texture()
