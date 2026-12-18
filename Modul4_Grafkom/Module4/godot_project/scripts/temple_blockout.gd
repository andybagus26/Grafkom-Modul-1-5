@tool
extends Node3D
## Module 4 -- Gapura Wringin Lawang (Trowulan, Majapahit), the same building
## as the Modul 2 floor plan, the Modul 3 mesh and the Modul 5 AR model.
## Built procedurally from res://data/wringin_lawang.json, which is a COPY of
## ../../shared/wringin_lawang.json (res:// cannot reach outside the project;
## tests.py checks the two files are byte-identical). No binary asset.
##
## Scale: the real gate is 15.5 m tall on a 13 x 11.5 m base. At 1:1 it would
## not fit inside the existing layout (camera spline radius 8 m at 3 m height,
## path walker radius 5 m, arm / gimbal cubes / foot-slide walker in front of
## it), so it stands here as a 1:2.5 model: 6.2 m tall, 5.2 x 4.6 m base,
## passage 1.4 m. At 1:2 the camera could not frame the top of the gate and the
## walkers at the same time. Every other number in the scene (and in the
## Lab 2-3 checks) is unchanged.
##
## Orientation: the passage runs along z, so the camera at (0, 3, 8) on the
## spline looks straight through the split gate. Each half is a stack of boxes
## whose inner face stays on x = +-passage/2 (the sheer inner face of a candi
## bentar). Stairs (andesite) at both ends of the passage.
##
## @tool: also runs in the editor. The meshes have no owner, so they are never
## saved into Main.tscn -- they are rebuilt each time the scene opens or plays.

const SPEC_PATH := "res://data/wringin_lawang.json"
@export var model_scale: float = 0.4

var parts := {}   # name -> AABB in world-ish (local) metres, for tools/check.gd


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
	var col: Dictionary = spec["colours_rgb"]
	var brick := [_c(col["bata"]), _c(col["bata_gelap"]), _c(col["bata_terang"])]
	var stone := _c(col["andesit"])
	var s := model_scale
	var g: float = spec["passage_width"] / 2.0

	var b: Dictionary = spec["batur"]
	_box("batur", -b["x_half"], b["x_half"], b["y0"], b["y1"], -b["z_half"], b["z_half"], brick[1])
	var i := 0
	for side in [["timur", 1.0], ["barat", -1.0]]:
		for t in spec["half_tiers"]:
			var xa: float = side[1] * g
			var xb: float = side[1] * float(t["x_out"])
			_box("%s_%s" % [t["name"], side[0]], minf(xa, xb), maxf(xa, xb), t["y0"], t["y1"],
				-float(t["z_half"]), t["z_half"], brick[i % 3])
			i += 1
	var st: Dictionary = spec["stairs"]
	var n: int = int(st["treads"]) + 1
	var d: float = (float(st["z_to"]) - float(st["z_from"])) / n
	for side in [["utara", 1.0], ["selatan", -1.0]]:
		for k in n:   # k = 0 touches the batur and is the tallest step
			var z0: float = side[1] * (float(st["z_from"]) + k * d)
			var z1: float = side[1] * (float(st["z_from"]) + (k + 1) * d)
			_box("tangga_%s_%d" % [side[0], k + 1], -st["x_half"], st["x_half"], 0.0,
				float(st["y1"]) * (n - k) / n, minf(z0, z1), maxf(z0, z1), stone)
	# the scale applies to the whole gate, not to the ground
	for child in get_children():
		if child != ground:
			child.position *= s
			child.scale = Vector3.ONE * s
	for key in parts:
		var a: AABB = parts[key]
		parts[key] = AABB(a.position * s, a.size * s)


static func load_spec() -> Dictionary:
	var f := FileAccess.open(SPEC_PATH, FileAccess.READ)
	if f == null:
		push_error("temple_blockout: cannot open %s" % SPEC_PATH)
		return {}
	var data = JSON.parse_string(f.get_as_text())
	return data if data is Dictionary else {}


func _c(rgb: Array) -> Color:
	return Color8(int(rgb[0]), int(rgb[1]), int(rgb[2]))


func _box(name_: String, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, color: Color) -> void:
	var mi := MeshInstance3D.new()
	mi.name = name_
	var box := BoxMesh.new()
	box.size = Vector3(x1 - x0, y1 - y0, z1 - z0)
	mi.mesh = box
	mi.position = Vector3((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mi.material_override = mat
	add_child(mi)
	parts[name_] = AABB(Vector3(x0, y0, z0), box.size)
