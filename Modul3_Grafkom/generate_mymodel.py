#!/usr/bin/env python3
"""
generate_mymodel.py
Model 3D sendiri untuk Modul 3: Gapura Wringin Lawang (Trowulan, Majapahit, abad ke-14), candi bentar
atau gapura belah. Ini objek yang sama dengan denah Modul 2, scene Godot Modul 4, dan model AR Modul 5:
semua ukuran dibaca dari ../shared/wringin_lawang.json (metres, ukuran asli), tidak ada angka ukuran
yang ditulis ulang di sini.

Geometri (low-poly, hanya balok):
  - batur (alas) 13 x 11,5 m
  - tiap belahan (timur dan barat) 7 tingkat: kaki, badan, pelipit, atap1-3, puncak. Sisi DALAM semua
    tingkat tetap di x = +-lebar_lorong/2, jadi bidang dalamnya rata dan tegak: ciri candi bentar
    ("satu candi dibelah dua").
  - tangga andesit di kedua ujung lorong, masing-masing (treads + 1) anak tangga, dibuat sebagai satu
    prisma bertingkat tertutup per tangga.
  Balok: 15 x 12 = 180 segitiga; tangga: 2 x (2 x 8 sisi samping + 2 alas + 2 belakang
  + 4 anak tangga x (2 pijakan + 2 tegakan)) = 2 x 36 = 72; total 252 segitiga.

Ruang model: ukuran asli dikali SCALE = 2,4 / 15,5 supaya tinggi model 2,4 satuan dan alasnya di
y = -1,2 (sama dengan lantai di lab3_benchmark.py dan kamera scene "mymodel" yang sudah ada).

Winding: CCW dilihat dari LUAR untuk setiap sisi (normal (B-A) x (C-A) menunjuk keluar), dicek
validate_obj.py.

UV: texture.ppm adalah atlas (generate_texture.py): 1/8 bawah citra = batu andesit, sisanya bata
merah. UV planar dengan skala tetap 1 satuan UV = 16 m, jadi ukuran bata di layar sama di semua sisi
(tidak ada bata yang melar). Bata: v = 0.135 + t/16 (t <= 11,5 m -> v < 0.86); andesit:
v = 0.01 + t/16 (t <= 1 m). Tidak ada sisi yang melewati v = 1, jadi wrap texture tidak pernah
mengambil warna dari bagian atlas yang salah.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "shared", "wringin_lawang.json")
UV_M = 16.0          # meter per satu satuan UV
BRICK_V0 = 0.135     # awal daerah bata di atlas (di atas strip andesit 0..0.125)
STONE_V0 = 0.01


def load_spec(path=SHARED):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def model_scale(spec):
    return 2.4 / max(t["y1"] for t in spec["half_tiers"])


def boxes_from_spec(spec):
    """Balok (nama, x0, x1, y0, y1, z0, z1) dalam METER ukuran asli: batur + 7 tingkat x 2 belahan."""
    g = spec["passage_width"] / 2
    B = spec["batur"]
    out = [("batur", -B["x_half"], B["x_half"], B["y0"], B["y1"], -B["z_half"], B["z_half"])]
    for side, s in (("timur", 1), ("barat", -1)):
        for t in spec["half_tiers"]:
            xa, xb = sorted((s * g, s * t["x_out"]))
            out.append((f"{t['name']}_{side}", xa, xb, t["y0"], t["y1"], -t["z_half"], t["z_half"]))
    return out


def box_faces(x0, x1, y0, y1, z0, z1):
    """6 sisi balok: (4 sudut CCW dari luar, normal keluar, (sumbu_u, sumbu_t) untuk UV).
    Sumbu: 0 = x, 1 = y, 2 = z."""
    return [
        ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0), (2, 1)),
        ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0), (2, 1)),
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), (0, 1)),
        ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1), (0, 1)),
        ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0), (0, 2)),
        ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), (0, 2)),
    ]


def stair_faces(spec):
    """Satu tangga = SATU prisma bertingkat tertutup (bukan balok per anak tangga: balok yang saling
    menempel membuat edge berarah ganda di validate_obj.py). Profil di bidang (z, y) diekstrusi
    sepanjang x. Dibangun untuk tangga utara (z > 0); tangga selatan = cermin z, urutan sudut dibalik
    supaya tetap CCW dari luar. Mengembalikan daftar (poligon, normal, sumbu_uv)."""
    S = spec["stairs"]
    n = S["treads"] + 1
    zs = [S["z_from"] + k * (S["z_to"] - S["z_from"]) / n for k in range(n + 1)]   # batas anak tangga
    hs = [S["y1"] * (n - k) / n for k in range(n)]                                 # tinggi, dekat batur dulu
    xa, xb = -S["x_half"], S["x_half"]
    # profil berurutan (z naik di alas, lalu menuruni anak tangga kembali ke batur); dilihat dari +x
    # urutan ini searah jarum jam, jadi sisi +x memakai (a, c, b) dan sisi -x (a, b, c)
    prof = [(zs[0], 0.0), (zs[n], 0.0)]
    for k in range(n - 1, -1, -1):
        prof += [(zs[k + 1], hs[k]), (zs[k], hs[k])]
    north = []
    # sisi +x / -x: fan dari sudut (z_from, 0); profil tangga turun menjauhi batur, jadi semua sudut
    # terlihat dari titik itu (poligon star-shaped) dan fan tidak keluar dari poligon
    for i in range(1, len(prof) - 1):
        a, b, c = prof[0], prof[i], prof[i + 1]
        north.append(([(xb, a[1], a[0]), (xb, c[1], c[0]), (xb, b[1], b[0])], (1, 0, 0), (2, 1)))
        north.append(([(xa, a[1], a[0]), (xa, b[1], b[0]), (xa, c[1], c[0])], (-1, 0, 0), (2, 1)))
    north.append(([(xa, 0, zs[0]), (xb, 0, zs[0]), (xb, 0, zs[n]), (xa, 0, zs[n])], (0, -1, 0), (0, 2)))
    north.append(([(xb, 0, zs[0]), (xa, 0, zs[0]), (xa, hs[0], zs[0]), (xb, hs[0], zs[0])], (0, 0, -1), (0, 1)))
    for k in range(n):
        y, lo = hs[k], (hs[k + 1] if k + 1 < n else 0.0)
        north.append(([(xa, y, zs[k + 1]), (xb, y, zs[k + 1]), (xb, y, zs[k]), (xa, y, zs[k])], (0, 1, 0), (0, 2)))
        north.append(([(xa, lo, zs[k + 1]), (xb, lo, zs[k + 1]), (xb, y, zs[k + 1]), (xa, y, zs[k + 1])], (0, 0, 1), (0, 1)))
    south = [([(p[0], p[1], -p[2]) for p in reversed(poly)], (nx, ny, -nz), ax) for poly, (nx, ny, nz), ax in north]
    return north + south


def _normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def build_mesh(spec):
    s = model_scale(spec)
    verts, uvs, faces = [], [], []
    polys = [(p, nrm, ax, BRICK_V0) for b in boxes_from_spec(spec) for p, nrm, ax in box_faces(*b[1:])]
    polys += [(p, nrm, ax, STONE_V0) for p, nrm, ax in stair_faces(spec)]
    for poly, nrm, (au, at), v0 in polys:
        # cek sendiri: normal geometri harus searah normal keluar yang dimaksud
        gn = _normal(*poly[:3])
        assert sum(gn[i] * nrm[i] for i in range(3)) > 0, f"winding salah: {poly}"
        # UV planar: titik nol di sudut minimum sisi (untuk sisi tangga: minimum seluruh profil)
        ref = [min(p[i] for p in poly) for i in range(3)]
        if au == 2 and at == 1 and v0 == STONE_V0:
            ref = [0.0, 0.0, spec["stairs"]["z_from"] if poly[0][2] > 0 else -spec["stairs"]["z_to"]]
        base = len(verts) + 1
        for p in poly:
            verts.append((p[0] * s, p[1] * s - 1.2, p[2] * s))
            uvs.append((0.01 + (p[au] - ref[au]) / UV_M, v0 + (p[at] - ref[at]) / UV_M))
        for k in range(1, len(poly) - 1):
            faces.append((base, base + k, base + k + 1))
    return verts, uvs, faces


def generate_obj(filename="mymodel.obj", spec_path=SHARED):
    spec = load_spec(spec_path)
    verts, uvs, faces = build_mesh(spec)
    with open(filename, "w") as f:
        f.write("# Gapura Wringin Lawang (Trowulan) -- model sendiri Andy Bagus, Modul 3, CC0\n")
        f.write("# Dibuat generate_mymodel.py dari ../shared/wringin_lawang.json "
                f"(skala {model_scale(spec):.6f} satuan per meter, alas di y = -1.2)\n")
        f.write(f"# Segitiga: {len(faces)}\n\n")
        for x, y, z in verts:
            f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
        f.write("\n")
        for u, v in uvs:
            f.write(f"vt {u:.6f} {v:.6f}\n")
        f.write("\n")
        for a, b, c in faces:
            f.write(f"f {a}/{a} {b}/{b} {c}/{c}\n")
    print(f"Model Gapura Wringin Lawang ditulis ke '{filename}'")
    print(f"- Jumlah vertex: {len(verts)}")
    print(f"- Jumlah UV: {len(uvs)}")
    print(f"- Jumlah segitiga: {len(faces)}")
    return len(faces)


if __name__ == "__main__":
    generate_obj()
