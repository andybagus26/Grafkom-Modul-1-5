/* Module 2 -- denah Gapura Wringin Lawang dari ukuran bersama Modul 2-5.
 *
 *   node make_plan.mjs            -> wringin_lawang_plan.json
 *
 * Sumber ukuran: ../../shared/wringin_lawang.json (metres, ukuran asli). File
 * yang sama dipakai Modul 3 (model 3D), Modul 4 (scene Godot) dan Modul 5
 * (model AR 1:50), jadi denah ini adalah tampak atas dari bangunan yang sama.
 *
 * Denah = proyeksi ortografis dari atas: bidang x-z bangunan menjadi x-y denah
 * (x = timur, y = utara, y ke ATAS seperti konvensi survei; plan.mjs yang
 * membalik y ke layar). Skema JSON sama dengan pusaka_plan.json bawaan modul,
 * jadi raster.mjs, plan.mjs, tes dan viewer tidak perlu tahu bangunan apa ini.
 *
 * Kategori legenda tetap 5 kunci bawaan (warna viridis dan legend_check.mjs
 * tidak berubah); artinya untuk gapura ini ditulis di field "legend":
 *   wall   -> batur dan kaki (tapak)      cella -> badan gapura
 *   stair  -> tangga andesit               shrine -> atap bertingkat + puncak
 *   axis   -> sumbu lorong dan sumbu timur-barat
 * Deterministik: angka dibulatkan 3 desimal, urutan polyline tetap. */
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
export const SHARED = join(HERE, "..", "..", "shared", "wringin_lawang.json");

const r3 = (v) => Math.round(v * 1000) / 1000;
const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map((p) => p.map(r3));

export function buildPlan(spec) {
  const g = spec.passage_width / 2;
  const B = spec.batur;
  const tier = Object.fromEntries(spec.half_tiers.map((t) => [t.name, t]));
  const P = [];
  const add = (id, category, points, closed = true) => P.push({ id, category, closed, points });

  add("batur", "wall", rect(-B.x_half, -B.z_half, B.x_half, B.z_half));
  for (const [side, s] of [["timur", 1], ["barat", -1]]) {
    const half = (t) => {
      const xs = [s * g, s * t.x_out].sort((a, b) => a - b);
      return rect(xs[0], -t.z_half, xs[1], t.z_half);
    };
    add(`kaki_${side}`, "wall", half(tier.kaki));
    add(`badan_${side}`, "cella", half(tier.badan));
    for (const n of ["atap1", "atap2", "atap3", "puncak"]) add(`${n}_${side}`, "shrine", half(tier[n]));
  }
  const S = spec.stairs;
  for (const [side, s] of [["utara", 1], ["selatan", -1]]) {
    const z = [s * S.z_from, s * S.z_to].sort((a, b) => a - b);
    add(`tangga_${side}`, "stair", rect(-S.x_half, z[0], S.x_half, z[1]));
    for (let i = 1; i <= S.treads; i++) {
      const zt = r3(s * (S.z_from + (i * (S.z_to - S.z_from)) / (S.treads + 1)));
      add(`anak_tangga_${side}_${i}`, "stair", [[-S.x_half, zt], [S.x_half, zt]], false);
    }
  }
  add("sumbu_lorong", "axis", [[0, -S.z_to], [0, S.z_to]], false);
  add("sumbu_timur_barat", "axis", [[-B.x_half, 0], [B.x_half, 0]], false);

  return {
    name: "Gapura Wringin Lawang (Trowulan) -- denah tampak atas",
    units: "metres",
    note: "y ke ATAS di file ini (konvensi survei); plan.mjs membaliknya ke layar y-ke-bawah. " +
      "Dibuat oleh make_plan.mjs dari ../../shared/wringin_lawang.json; jangan diedit manual.",
    provenance: spec.provenance,
    sources: spec.sources,
    legend: {
      wall: "batur & kaki / base",
      cella: "badan gapura / body",
      stair: "tangga andesit / stair",
      shrine: "atap bertingkat / roof tiers",
      axis: "sumbu / axis",
    },
    scale_px_per_m: 40.0,
    origin_m: [10.0, 7.5],
    polylines: P,
    silhouette: { id: "tapak_batur", category: "wall", points: rect(-B.x_half, -B.z_half, B.x_half, B.z_half) },
  };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const plan = buildPlan(JSON.parse(readFileSync(SHARED, "utf8")));
  const out = join(HERE, "wringin_lawang_plan.json");
  writeFileSync(out, JSON.stringify(plan, null, 2) + "\n");
  console.log(`wrote ${out}: ${plan.polylines.length} polylines`);
}
