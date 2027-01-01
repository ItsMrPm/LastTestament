extends Node3D
## A non-hostile character standing in the world. main.gd owns the dialogue
## scripts; this node just builds the figure, floats a name label, breathes
## and turns to face the player when approached.

const WorldBuilder = preload("res://scripts/world_builder.gd")

var npc_id := ""
var display_name := ""
var interactable := true
var parts := {}
var _time := 0.0
var _wave_t := 0.0
var _label_anchor: Node3D = null

func setup(cfg: Dictionary) -> void:
	npc_id = str(cfg.get("id", "npc"))
	display_name = str(cfg.get("name", "Stranger"))
	var mesh_opts: Dictionary = cfg.get("mesh", {})
	parts = WorldBuilder.make_person(mesh_opts)
	add_child(parts["root"])
	var weapon := str(cfg.get("weapon", ""))
	if weapon != "":
		_attach_weapon(weapon)
	_build_label(float(mesh_opts.get("scale", 1.0)))

func _attach_weapon(kind: String) -> void:
	var arm_r: Node3D = parts["arm_r"]
	var w: Node3D = null
	match kind:
		"staff":
			w = WorldBuilder.make_staff()
			w.position = Vector3(0, -0.8, 0.12)
			w.rotation.x = -0.25
		"spear":
			w = WorldBuilder.make_spear()
			w.position = Vector3(0, -0.75, 0.1)
			w.rotation.x = -1.2
		"sword":
			w = WorldBuilder.make_sword(1.4)
			w.position = Vector3(0, -0.82, 0.12)
			w.rotation.x = -2.4
		_:
			return
	arm_r.add_child(w)

func _build_label(scale_f: float) -> void:
	_label_anchor = Node3D.new()
	_label_anchor.position = Vector3(0, 3.15 * scale_f, 0)
	add_child(_label_anchor)
	var label := Label3D.new()
	label.text = display_name
	label.font_size = 110
	label.pixel_size = 0.0042
	label.modulate = Color(0.95, 0.88, 0.66)
	label.outline_size = 14
	label.outline_modulate = Color(0, 0, 0, 0.85)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_label_anchor.add_child(label)

func greet() -> void:
	_wave_t = 1.4

func _process(delta: float) -> void:
	_time += delta
	if not parts.has("arm_r"):
		return
	var arm_r: Node3D = parts["arm_r"]
	var arm_l: Node3D = parts["arm_l"]
	var breathe := sin(_time * 1.5) * 0.06
	if _wave_t > 0.0:
		_wave_t -= delta
		arm_r.rotation.x = -2.6
		arm_r.rotation.z = sin(_time * 10.0) * 0.45
	else:
		arm_r.rotation.x = lerpf(arm_r.rotation.x, -breathe, delta * 5.0)
		arm_r.rotation.z = lerpf(arm_r.rotation.z, 0.0, delta * 5.0)
	arm_l.rotation.x = lerpf(arm_l.rotation.x, breathe, delta * 5.0)
	# turn to the player when close
	var player := get_tree().get_first_node_in_group("player") as Node3D
	if player != null and visible:
		var d: Vector3 = player.global_position - global_position
		d.y = 0.0
		if d.length() < 7.0 and d.length() > 0.3:
			var want := atan2(d.x, d.z)
			rotation.y = lerp_angle(rotation.y, want, minf(1.0, delta * 5.0))
