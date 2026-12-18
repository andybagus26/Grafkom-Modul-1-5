#!/usr/bin/env python3
"""Module 4 -- the Godot project cannot read files outside res://, so it keeps COPIES of four data files.
This script fails if a copy has drifted from its source:

  godot_project/data/camera_path.json    == data/camera_path.json              (same data; "_comment" may differ)
  godot_project/data/wringin_lawang.json == ../../shared/wringin_lawang.json   (byte-identical; gate of Modul 2-5)
  godot_project/data/mymodel.obj         == ../../Modul3_Grafkom/mymodel.obj    (the Modul 3 gate mesh)
  godot_project/data/texture.png         == ../../Modul3_Grafkom/web/texture.png (made by Modul 3 make_model.py)

    python3 tools/check_shared.py        -> exit 0 when both copies are in sync

Kept apart from tests.py on purpose, so the 64 checks of tests.py (quoted in the report) stay the same.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = [  # (source, copy, compare parsed data without "_comment" instead of bytes)
    ("data/camera_path.json", "godot_project/data/camera_path.json", True),
    ("../../shared/wringin_lawang.json", "godot_project/data/wringin_lawang.json", False),
    ("../../Modul3_Grafkom/mymodel.obj", "godot_project/data/mymodel.obj", False),
    ("../../Modul3_Grafkom/web/texture.png", "godot_project/data/texture.png", False),
]


def _data(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    d.pop("_comment", None)
    return d


def main():
    bad = 0
    for src, copy, by_data in PAIRS:
        a, b = os.path.join(HERE, src), os.path.join(HERE, copy)
        if not (os.path.exists(a) and os.path.exists(b)):
            same = False
        elif by_data:
            same = _data(a) == _data(b)
        else:
            same = open(a, "rb").read() == open(b, "rb").read()
        print(f"[{'ok' if same else 'FAIL'}] {copy} == {src}")
        bad += not same
    print("SHARED DATA IN SYNC" if not bad else f"{bad} copy(ies) out of sync -- copy the source over the copy")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
