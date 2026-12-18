#!/usr/bin/env python3
"""
lab3_compare.py
Lab 3: memisahkan SUMBER selisih raster3d.py vs Three.js r128 untuk mymodel.obj, satu faktor per eksperimen:
  A. tanpa texture, tanpa MSAA   -> hanya geometri + lighting (rasterisasi, pembulatan output)
  B. dengan texture, tanpa MSAA  -> + filter texture GPU (pusat texel, mipmap)
  C. frame deliverable           -> texture + MSAA (web/mymodel_three.ppm dari tools/three_export.py)
Frame Three.js diambil lewat tools/three_export.py (Chrome headless, jalur yang sama dengan browser biasa).

    python3 lab3_compare.py            (butuh Google Chrome + koneksi ke CDN Three.js)
"""

import os
import subprocess
import sys
from collections import Counter

import numpy as np

import raster3d as R
from compare import compare, silhouette_mask
from ppm_io import read_ppm, write_ppm

W = H = 512


def three(query, out):
    cmd = [sys.executable, "tools/three_export.py", "--out", out] + (["--query", query] if query else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"three_export.py gagal ({query}): {r.stdout[-500:]} {r.stderr[-500:]}")


def main():
    os.makedirs("out", exist_ok=True)
    mesh, tex = R.load_scene("mymodel")
    kw = R.scene_kwargs("mymodel")
    write_ppm("out/mymodel_raster_notex.ppm", R.render(mesh, W, H, **kw).color)
    if not os.path.exists("out/mymodel_raster.ppm"):
        write_ppm("out/mymodel_raster.ppm", R.render(mesh, W, H, tex_u8=tex, **kw).color)
    three("tex=0&aa=0", "out/mymodel_three_notex_noaa.ppm")
    three("aa=0", "out/mymodel_three_noaa.ppm")
    if not os.path.exists("web/mymodel_three.ppm"):
        three("", "web/mymodel_three.ppm")

    print("# Lab 3: sumber selisih raster3d.py vs Three.js r128 (Chrome headless), mymodel.obj")
    print("== A. tanpa texture, tanpa MSAA (geometri + lighting saja)")
    compare("out/mymodel_raster_notex.ppm", "out/mymodel_three_notex_noaa.ppm", "out/mymodel_diff_notex_noaa.ppm")
    print("== B. dengan texture, tanpa MSAA (+ filter texture GPU)")
    compare("out/mymodel_raster.ppm", "out/mymodel_three_noaa.ppm", "out/mymodel_diff_tex_noaa.ppm")
    print("== C. frame deliverable: texture + MSAA")
    compare("out/mymodel_raster.ppm", "web/mymodel_three.ppm", "out/mymodel_diff_raster_three.ppm")

    a = read_ppm("out/mymodel_raster_notex.ppm").astype(int)
    b = read_ppm("out/mymodel_three_notex_noaa.ppm").astype(int)
    d = np.abs(a - b).max(2)
    edge = silhouette_mask(a.astype(np.uint8)) | silhouette_mask(b.astype(np.uint8))
    inner = (d > 0) & ~edge
    print("\n== Rincian selisih eksperimen A (per piksel, kanal maks)")
    print(f"bagian dalam: |selisih| -> jumlah piksel {dict(sorted(Counter(d[inner].tolist()).items()))}")
    signed = (b - a).mean(2)[inner]
    print(f"arah selisih di dalam (three - raster): rata-rata {signed.mean():+.3f}" if inner.any() else
          "arah selisih di dalam: tidak ada")
    ca, cb = a.sum(2) > 0, b.sum(2) > 0
    print(f"cakupan (piksel objek): raster {int(ca.sum())}, three {int(cb.sum())}, beda status {int((ca ^ cb).sum())}")
    print(f"max |selisih| di tepi siluet: {int(d[edge].max()) if edge.any() else 0}")


if __name__ == "__main__":
    main()
