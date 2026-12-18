@tool
extends Node3D
## Module 4 -- Gapura Wringin Lawang (Trowulan, Majapahit), the SAME mesh as
## Modul 3: res://data/mymodel.obj + res://data/texture.png are copies of
## ../../Modul3_Grafkom/mymodel.obj and web/texture.png (brick + andesite
## atlas). res:// cannot reach outside the project, so the project keeps
## copies; python3 tools/check_shared.py checks they are byte-identical.
## Modul 3 builds that mesh from ../../shared/wringin_lawang.json, the file the
## Modul 2 floor plan and the Modul 5 AR model also read, so all four modules
## show one building.
##
## Units: Modul 3 stores the gate at 2.4 / 15.5 model units per metre with its
## base at y = -1.2. Here it is put back into metres and then scaled 1:2.5:
## 6.2 m tall, 5.2 x 4.6 m base, passage 1.4 m. At 1:1 (15.5 m) it would not
## fit inside the existing layout (camera spline radius 8 m at 3 m height, path
## walker radius 5 m, arm / gimbal cubes / foot-slide walker in front of it);
## at 1:2 the camera could not frame the top of the gate and the walkers at the
## same time. Every other number in the scene (and in the Lab 2-3 checks) is
## unchanged.
##
## Orientation: same axes as Modul 3 -- the passage runs along z, so the camera
## at (0, 3, 8) on the spline looks straight through the split gate.
##
## `parts` (one AABB per box of the design, from res://data/wringin_lawang.json)
## is kept only for tools/check.gd: size, passage and walker clearance.
##
## @tool: also runs in the editor. The nodes have no owner, so they are never
## saved into Main.tscn -- they are rebuilt each time the scene opens or plays.

const SPEC_PATH := "res://data/wringin_lawang.json"
const MESH_PATH := "res://data/mymodel.obj"
const TEXTURE_PATH := "res://data/texture.png"
@export var model_scale: float = 0.4

var parts := {}   # name -> AABB in scene metres, for tools/check.gd


func _ready() -> void:
	# ground plane, so walkers and footfall markers stand on something
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(40, 40)
	ground.mesh = plane
	var ground_mat := StandardMaterial3D.new()
	ground_mat.albedo_color = Color(0.22, 0.26, 0.22)
	ground.material_override = ground_mat
	add_child(ground)

	var spec := load_spec()
	if spec.is_empty():
		return
	var top := 0.0
	for t in spec["half_tiers"]:
		top = maxf(top, float(t["y1"]))
	var units_per_m: float = 2.4 / top          # Modul 3 model units per real metre
	var k: float = model_scale / units_per_m    # Modul 3 units -> scene metres

	var gate := MeshInstance3D.new()
	gate.name = "Gapura"
	gate.mesh = _flat_shaded(load(MESH_PATH) as Mesh)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load(TEXTURE_PATH) as Texture2D
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	gate.material_override = mat
	gate.scale = Vector3.ONE * k
	gate.position = Vector3(0, 1.2 * k, 0)      # Modul 3 base y = -1.2 -> ground
	add_child(gate)

	_collect_parts(spec)


## mymodel.obj has no `vn` lines (Modul 3 computes face normals itself), so the
## importer smooths normals across the box edges. Rebuild the surface with one
## normal per triangle: flat shading, like the Modul 3 rasteriser. The normal is
## the triangle's geometric normal, turned to agree with the importer's (smooth)
## normal, so it points outward whatever Godot's winding convention is.
static func _flat_shaded(src: Mesh) -> Mesh:
	var a := src.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var sn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var ov := PackedVector3Array()
	var on := PackedVector3Array()
	var ouv := PackedVector2Array()
	for t in range(0, idx.size(), 3):
		var i0 := idx[t]
		var i1 := idx[t + 1]
		var i2 := idx[t + 2]
		var n := (v[i1] - v[i0]).cross(v[i2] - v[i0]).normalized()
		if n.dot(sn[i0] + sn[i1] + sn[i2]) < 0.0:
			n = -n
		for i in [i0, i1, i2]:
			ov.append(v[i])
			on.append(n)
			ouv.append(uv[i])
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = ov
	out[Mesh.ARRAY_NORMAL] = on
	out[Mesh.ARRAY_TEX_UV] = ouv
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	return m


static func load_spec() -> Dictionary:
	var f := FileAccess.open(SPEC_PATH, FileAccess.READ)
	if f == null:
		push_error("temple_blockout: cannot open %s" % SPEC_PATH)
		return {}
	var data = JSON.parse_string(f.get_as_text())
	return data if data is Dictionary else {}


## Boxes of the design in scene metres (same list Modul 3 meshes).
func _collect_parts(spec: Dictionary) -> void:
	var s := model_scale
	var g: float = spec["passage_width"] / 2.0
	var b: Dictionary = spec["batur"]
	_part("batur", -b["x_half"], b["x_half"], b["y0"], b["y1"], -b["z_half"], b["z_half"], s)
	for side in [["timur", 1.0], ["barat", -1.0]]:
		for t in spec["half_tiers"]:
			var xa: float = side[1] * g
			var xb: float = side[1] * float(t["x_out"])
			_part("%s_%s" % [t["name"], side[0]], minf(xa, xb), maxf(xa, xb), t["y0"], t["y1"],
				-float(t["z_half"]), t["z_half"], s)
	var st: Dictionary = spec["stairs"]
	for side in [["utara", 1.0], ["selatan", -1.0]]:
		var z0: float = side[1] * float(st["z_from"])
		var z1: float = side[1] * float(st["z_to"])
		_part("tangga_%s" % side[0], -st["x_half"], st["x_half"], 0.0, st["y1"], minf(z0, z1), maxf(z0, z1), s)


func _part(name_: String, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, s: float) -> void:
	parts[name_] = AABB(Vector3(x0, y0, z0) * s, Vector3(x1 - x0, y1 - y0, z1 - z0) * s)
