extends RefCounted
## Procedural low-poly souls-like world: heightfield terrain, river + bridge,
## village, ruined church, cathedral, castle, bonfires and scattered props.
## All geometry is generated in code (no external assets), so the project
## stays tiny and opens cleanly in the Godot editor.

# Flat areas: Vector4(x, z, radius, height) — height is filled in by raw_height.
static var _flats_cache: Array = []

static func _flats() -> Array:
	if _flats_cache.size() > 0:
		return _flats_cache
	var spots := [
		Vector3(0.0, 55.0, 18.0),      # Ember Village
		Vector3(-48.0, -2.0, 16.0),    # Church of Dawn arena
		Vector3(24.0, -8.0, 11.0),     # river bridge
		Vector3(40.0, -8.0, 11.0),     # Moses hut
		Vector3(58.0, -72.0, 17.0),    # Cathedral of the Fugue
		Vector3(44.0, -48.0, 9.0),     # cathedral road camp
		Vector3(-62.0, -88.0, 24.0),   # Omid Castle plateau
		Vector3(-14.0, 16.0, 11.0),    # road campfire clearing
	]
	for s in spots:
		var sp: Vector3 = s
		_flats_cache.append(Vector4(sp.x, sp.y, sp.z, _raw_height(sp.x, sp.y)))
	return _flats_cache

static func river_x(z: float) -> float:
	return 24.0 + sin(z * 0.035) * 5.0

static func _raw_height(x: float, z: float) -> float:
	var d := hypot(x, z + 5.0)
	var island := clampf((218.0 - d) / 65.0, 0.0, 1.0)
	island = island * island * (3.0 - 2.0 * island)
	var h := -2.5 + island * 4.4
	h += island * (sin(x * 0.045) * cos(z * 0.05) * 1.7 + sin(x * 0.012 + z * 0.019) * 2.3)
	# northern mountains
	var north := clampf((-z - 92.0) / 55.0, 0.0, 1.0)
	h += north * north * 8.5 * (0.65 + 0.35 * sin(x * 0.07))
	# castle hill
	var cd := hypot(x + 62.0, z + 88.0)
	h += 6.5 * exp(-(cd * cd) / (2.0 * 30.0 * 30.0))
	# cathedral rise
	var td := hypot(x - 58.0, z + 72.0)
	h += 3.0 * exp(-(td * td) / (2.0 * 34.0 * 34.0))
	# river carve (gentler near the bridge)
	var dxr := absf(x - river_x(z))
	var carve := -3.1 * exp(-(dxr * dxr) / (2.0 * 4.6 * 4.6))
	var bridge_d := hypot(x - 24.0, z + 8.0)
	var bridge_factor := clampf((bridge_d - 6.0) / 10.0, 0.15, 1.0)
	h += carve * bridge_factor
	return h

static func terrain_height(x: float, z: float) -> float:
	var h := _raw_height(x, z)
	for f in _flats():
		var fv: Vector4 = f
		var d := hypot(x - fv.x, z - fv.y)
		if d < fv.z:
			var t := clampf((fv.z - d) / (fv.z * 0.5), 0.0, 1.0)
			t = t * t * (3.0 - 2.0 * t)
			h = lerpf(h, fv.w, t)
	return h

static func slope_at(x: float, z: float) -> float:
	var e := 1.2
	var dx := terrain_height(x + e, z) - terrain_height(x - e, z)
	var dz := terrain_height(x, z + e) - terrain_height(x, z - e)
	return sqrt(dx * dx + dz * dz) / (2.0 * e)

static func mat(color: Color, roughness: float = 0.95, metallic: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	m.metallic = metallic
	return m

static func mat_emissive(color: Color, energy: float = 1.6) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m

static func _mi(mesh: Mesh, material: Material, pos: Vector3, parent: Node) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	if material != null:
		mi.material_override = material
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(mi)
	return mi

static func box(parent: Node, size: Vector3, pos: Vector3, material: Material) -> MeshInstance3D:
	var bm := BoxMesh.new()
	bm.size = size
	return _mi(bm, material, pos, parent)

static func cyl(parent: Node, r_top: float, r_bottom: float, height: float, pos: Vector3, material: Material, segments: int = 10) -> MeshInstance3D:
	var cm := CylinderMesh.new()
	cm.top_radius = r_top
	cm.bottom_radius = r_bottom
	cm.height = height
	cm.radial_segments = segments
	return _mi(cm, material, pos, parent)

static func cone(parent: Node, radius: float, height: float, pos: Vector3, material: Material, segments: int = 10) -> MeshInstance3D:
	return cyl(parent, 0.02, radius, height, pos, material, segments)

static func sphere(parent: Node, radius: float, pos: Vector3, material: Material, segments: int = 12) -> MeshInstance3D:
	var sm := SphereMesh.new()
	sm.radius = radius
	sm.height = radius * 2.0
	sm.radial_segments = segments
	sm.rings = maxi(6, segments / 2)
	return _mi(sm, material, pos, parent)

# ---------------------------------------------------------------- terrain
static func _terrain_color(x: float, z: float, h: float, slope: float) -> Color:
	var grass := Color(0.16, 0.24, 0.13)
	var dry := Color(0.35, 0.32, 0.18)
	var rock := Color(0.32, 0.31, 0.33)
	var snow := Color(0.85, 0.87, 0.9)
	var sand := Color(0.55, 0.48, 0.32)
	var c := grass.lerp(dry, clampf((sin(x * 0.02) * cos(z * 0.025) + 1.0) * 0.5, 0.0, 1.0) * 0.7)
	if h < 0.7:
		c = c.lerp(sand, clampf((0.7 - h) / 0.7, 0.0, 1.0))
	if slope > 0.55:
		c = c.lerp(rock, clampf((slope - 0.55) * 1.6, 0.0, 1.0))
	if h > 9.5:
		c = c.lerp(snow, clampf((h - 9.5) / 5.0, 0.0, 1.0))
	var jitter := 0.92 + 0.16 * absf(fmod(sin(x * 12.9898 + z * 78.233) * 43758.5453, 1.0))
	return Color(c.r * jitter, c.g * jitter, c.b * jitter)

static func build_terrain(parent: Node) -> MeshInstance3D:
	var size := 280.0
	var seg := 100
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	for iz in range(seg + 1):
		for ix in range(seg + 1):
			var x := -size * 0.5 + size * float(ix) / float(seg)
			var z := -size * 0.5 + size * float(iz) / float(seg)
			var h := terrain_height(x, z)
			verts.append(Vector3(x, h, z))
			var e := 1.4
			var dx := terrain_height(x + e, z) - terrain_height(x - e, z)
			var dz := terrain_height(x, z + e) - terrain_height(x, z - e)
			var n := Vector3(-dx / (2.0 * e), 1.0, -dz / (2.0 * e)).normalized()
			normals.append(n)
			colors.append(_terrain_color(x, z, h, sqrt(dx * dx + dz * dz) / (2.0 * e)))
	for iz in range(seg):
		for ix in range(seg):
			var a := iz * (seg + 1) + ix
			var b := a + 1
			var c := a + seg + 1
			var d := c + 1
			indices.append_array([a, c, b, b, c, d])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 1.0
	var mi := _mi(am, m, Vector3.ZERO, parent)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.name = "Terrain"
	return mi

static func build_river(parent: Node) -> void:
	var water_mat := StandardMaterial3D.new()
	water_mat.albedo_color = Color(0.05, 0.22, 0.32, 0.88)
	water_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water_mat.roughness = 0.25
	water_mat.metallic = 0.1
	for i in range(46):
		var z := -135.0 + float(i) * 6.0
		var x := river_x(z)
		var seg := box(parent, Vector3(10.5, 0.25, 6.4), Vector3(x, 0.18, z), water_mat)
		seg.rotation.y = -cos(z * 0.035) * 0.3
		seg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

# ---------------------------------------------------------------- people
static func make_sword(blade_len: float = 1.5, metal: Color = Color(0.82, 0.86, 0.92)) -> Node3D:
	var g := Node3D.new()
	var steel := mat(metal, 0.28, 0.9)
	box(g, Vector3(0.09, blade_len, 0.2), Vector3(0, blade_len * 0.5 + 0.18, 0), steel)
	var tip := cone(g, 0.1, 0.34, Vector3(0, blade_len + 0.32, 0), steel, 4)
	tip.scale.z = 0.45
	box(g, Vector3(0.46, 0.11, 0.26), Vector3(0, 0.14, 0), mat(Color(0.79, 0.64, 0.15), 0.35, 0.8))
	cyl(g, 0.055, 0.055, 0.3, Vector3(0, -0.05, 0), mat(Color(0.3, 0.2, 0.12), 0.9))
	sphere(g, 0.09, Vector3(0, -0.24, 0), mat(Color(0.79, 0.64, 0.15), 0.35, 0.8), 8)
	return g

static func make_spear() -> Node3D:
	var g := Node3D.new()
	cyl(g, 0.05, 0.05, 2.6, Vector3(0, 1.0, 0), mat(Color(0.35, 0.24, 0.14), 0.9), 6)
	var head := cone(g, 0.13, 0.55, Vector3(0, 2.55, 0), mat(Color(0.8, 0.84, 0.9), 0.3, 0.9), 6)
	head.scale.z = 0.5
	return g

static func make_axe() -> Node3D:
	var g := Node3D.new()
	cyl(g, 0.05, 0.06, 1.5, Vector3(0, 0.55, 0), mat(Color(0.35, 0.24, 0.14), 0.9), 6)
	var blade := box(g, Vector3(0.08, 0.55, 0.7), Vector3(0, 1.15, 0.3), mat(Color(0.7, 0.72, 0.78), 0.35, 0.85))
	blade.rotation.x = 0.25
	return g

static func make_staff() -> Node3D:
	var g := Node3D.new()
	cyl(g, 0.045, 0.06, 2.5, Vector3(0, 1.05, 0), mat(Color(0.4, 0.3, 0.18), 0.9), 6)
	sphere(g, 0.16, Vector3(0, 2.38, 0), mat_emissive(Color(0.55, 0.85, 1.0), 1.8), 10)
	return g

static func make_shield(radius: float = 0.55) -> Node3D:
	var g := Node3D.new()
	var disc := cyl(g, radius, radius, 0.12, Vector3.ZERO, mat(Color(0.45, 0.48, 0.55), 0.4, 0.8), 18)
	disc.rotation.x = PI * 0.5
	sphere(g, 0.17, Vector3(0, 0.02, 0.1), mat(Color(0.79, 0.64, 0.15), 0.35, 0.8), 10)
	return g

static func make_person(opts: Dictionary = {}) -> Dictionary:
	var cloth: Color = opts.get("cloth", Color(0.35, 0.3, 0.26))
	var armor_c: Color = opts.get("armor", Color(0.45, 0.47, 0.52))
	var skin: Color = opts.get("skin", Color(0.85, 0.68, 0.52))
	var scale_f := float(opts.get("scale", 1.0))
	var root := Node3D.new()
	var tilt := Node3D.new()
	tilt.position = Vector3(0, 1.0 * scale_f, 0)
	root.add_child(tilt)
	var body := Node3D.new()
	body.position = Vector3(0, -1.0 * scale_f, 0)
	tilt.add_child(body)
	var cloth_m := mat(cloth, 0.95)
	var armor_m := mat(armor_c, 0.42, 0.75)
	var leg_l := Node3D.new(); leg_l.position = Vector3(-0.22, 0.95, 0); body.add_child(leg_l)
	var leg_r := Node3D.new(); leg_r.position = Vector3(0.22, 0.95, 0); body.add_child(leg_r)
	box(leg_l, Vector3(0.3, 0.95, 0.34), Vector3(0, -0.48, 0), mat(cloth.darkened(0.35), 0.95))
	box(leg_r, Vector3(0.3, 0.95, 0.34), Vector3(0, -0.48, 0), mat(cloth.darkened(0.35), 0.95))
	# torso
	var torso := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.46
	cap.height = 1.45
	cap.radial_segments = 12
	torso.mesh = cap
	torso.material_override = armor_m
	torso.position = Vector3(0, 1.5, 0)
	body.add_child(torso)
	cyl(body, 0.5, 0.53, 0.22, Vector3(0, 1.14, 0), mat(Color(0.3, 0.2, 0.12), 0.9), 12)
	# head
	var head := Node3D.new()
	head.position = Vector3(0, 2.42, 0)
	body.add_child(head)
	sphere(head, 0.34, Vector3.ZERO, mat(skin, 0.8), 14)
	if opts.get("glow_eyes", false):
		var eye_m := mat_emissive(Color(1.0, 0.25, 0.15), 2.4)
		sphere(head, 0.055, Vector3(-0.12, 0.03, 0.3), eye_m, 6)
		sphere(head, 0.055, Vector3(0.12, 0.03, 0.3), eye_m, 6)
	if opts.get("helmet", false):
		cyl(head, 0.37, 0.42, 0.42, Vector3(0, 0.16, 0), armor_m, 12)
		cone(head, 0.3, 0.35, Vector3(0, 0.5, 0), armor_m, 10)
		var plume := box(head, Vector3(0.1, 0.3, 0.75), Vector3(0, 0.42, -0.3), mat(Color(0.65, 0.16, 0.2), 0.9))
		plume.rotation.x = 0.35
	if opts.get("hood", false):
		cone(head, 0.5, 0.95, Vector3(0, 0.18, 0), cloth_m, 10)
	if opts.get("crown", false):
		cyl(head, 0.38, 0.42, 0.26, Vector3(0, 0.34, 0), mat(Color(0.85, 0.7, 0.2), 0.3, 0.85), 10)
		for i in range(6):
			var a := TAU * float(i) / 6.0
			cone(head, 0.09, 0.3, Vector3(cos(a) * 0.36, 0.58, sin(a) * 0.36), mat(Color(0.85, 0.7, 0.2), 0.3, 0.85), 6)
	if opts.get("halo", false):
		var halo := MeshInstance3D.new()
		var tor := TorusMesh.new()
		tor.inner_radius = 0.4
		tor.outer_radius = 0.52
		halo.mesh = tor
		halo.material_override = mat_emissive(Color(1.0, 0.9, 0.55), 2.0)
		halo.position = Vector3(0, 0.55, 0)
		halo.rotation.x = PI * 0.42
		head.add_child(halo)
	# arms
	var arm_l := Node3D.new(); arm_l.position = Vector3(-0.58, 1.95, 0); body.add_child(arm_l)
	var arm_r := Node3D.new(); arm_r.position = Vector3(0.58, 1.95, 0); body.add_child(arm_r)
	box(arm_l, Vector3(0.24, 0.85, 0.26), Vector3(0, -0.4, 0), cloth_m)
	box(arm_r, Vector3(0.24, 0.85, 0.26), Vector3(0, -0.4, 0), cloth_m)
	if opts.get("cape", false):
		var cape := box(body, Vector3(0.85, 1.5, 0.08), Vector3(0, 1.35, -0.48), mat(cloth.darkened(0.25), 0.95))
		cape.rotation.x = 0.12
	root.scale = Vector3.ONE * scale_f
	return {"root": root, "tilt": tilt, "body": body, "leg_l": leg_l, "leg_r": leg_r, "arm_l": arm_l, "arm_r": arm_r, "head": head}

# ---------------------------------------------------------------- buildings
static func _house(parent: Node, pos: Vector3, rot_y: float, wall: Color, roof: Color, big: bool = false) -> Node3D:
	var g := Node3D.new()
	g.position = pos
	g.rotation.y = rot_y
	parent.add_child(g)
	var w := 4.2 if big else 3.2
	var h := 2.8 if big else 2.2
	box(g, Vector3(w, h, w * 0.85), Vector3(0, h * 0.5, 0), mat(wall, 0.95))
	var prism := MeshInstance3D.new()
	var pm := PrismMesh.new()
	pm.size = Vector3(w + 0.9, 1.8, w * 0.85 + 0.9)
	prism.mesh = pm
	prism.material_override = mat(roof, 0.9)
	prism.position = Vector3(0, h + 0.9, 0)
	g.add_child(prism)
	box(g, Vector3(0.95, 1.7, 0.14), Vector3(0, 0.85, w * 0.425 + 0.03), mat(Color(0.22, 0.14, 0.08), 0.9))
	var win := box(g, Vector3(0.6, 0.6, 0.1), Vector3(w * 0.28, h * 0.62, w * 0.425 + 0.03), mat_emissive(Color(1.0, 0.8, 0.4), 1.2))
	win.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return g

static func _dead_tree(parent: Node, pos: Vector3, rng: RandomNumberGenerator) -> void:
	var g := Node3D.new()
	g.position = pos
	g.rotation.y = rng.randf() * TAU
	parent.add_child(g)
	var bark := mat(Color(0.16, 0.13, 0.11), 1.0)
	cyl(g, 0.16, 0.34, 3.4, Vector3(0, 1.7, 0), bark, 7)
	for i in range(4):
		var br := cyl(g, 0.03, 0.1, 1.6, Vector3.ZERO, bark, 5)
		var a := rng.randf() * TAU
		br.position = Vector3(cos(a) * 0.55, 2.9 + rng.randf() * 0.8, sin(a) * 0.55)
		br.rotation = Vector3(rng.randf_range(-0.9, 0.9), 0, rng.randf_range(-0.9, 0.9))

static func _pine(parent: Node, pos: Vector3, rng: RandomNumberGenerator) -> void:
	var g := Node3D.new()
	g.position = pos
	g.rotation.y = rng.randf() * TAU
	var s := rng.randf_range(0.85, 1.5)
	g.scale = Vector3.ONE * s
	parent.add_child(g)
	cyl(g, 0.22, 0.34, 1.8, Vector3(0, 0.9, 0), mat(Color(0.3, 0.2, 0.13), 1.0), 7)
	var green := mat(Color(0.09, 0.2, 0.11), 1.0)
	cone(g, 1.7, 2.6, Vector3(0, 2.8, 0), green, 8)
	cone(g, 1.25, 2.2, Vector3(0, 4.4, 0), green, 8)
	cone(g, 0.8, 1.8, Vector3(0, 5.9, 0), green, 8)

static func make_bonfire(parent: Node, pos: Vector3) -> Dictionary:
	var g := Node3D.new()
	g.position = pos
	parent.add_child(g)
	var stone_m := mat(Color(0.4, 0.4, 0.44), 1.0)
	for i in range(9):
		var a := TAU * float(i) / 9.0
		var st := sphere(g, 0.42, Vector3(cos(a) * 1.8, 0.22, sin(a) * 1.8), stone_m, 7)
		st.scale.y = 0.65
	var log_m := mat(Color(0.28, 0.18, 0.1), 1.0)
	for i in range(4):
		var log := cyl(g, 0.14, 0.16, 2.4, Vector3(0, 0.35, 0), log_m, 6)
		log.rotation.z = PI * 0.5
		log.rotation.y = float(i) * PI * 0.25
	# the coiled sword plunged into the ashes
	var sword := make_sword(1.7)
	sword.position = Vector3(0.15, 0.85, 0)
	sword.rotation = Vector3(0.2, 0.4, 2.85)
	g.add_child(sword)
	# embers + flame light
	var particles := CPUParticles3D.new()
	particles.amount = 26
	particles.lifetime = 1.4
	particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINT
	particles.direction = Vector3(0, 1, 0)
	particles.spread = 28.0
	particles.initial_velocity_min = 1.2
	particles.initial_velocity_max = 2.4
	particles.gravity = Vector3(0, 1.6, 0)
	particles.scale_amount_min = 0.06
	particles.scale_amount_max = 0.2
	particles.color = Color(1.0, 0.55, 0.15)
	particles.position = Vector3(0, 0.6, 0)
	var pmesh := SphereMesh.new()
	pmesh.radius = 0.5
	pmesh.height = 1.0
	pmesh.radial_segments = 6
	pmesh.rings = 4
	pmesh.material = mat_emissive(Color(1.0, 0.55, 0.12), 2.5)
	particles.mesh = pmesh
	g.add_child(particles)
	var light := OmniLight3D.new()
	light.light_color = Color(1.0, 0.55, 0.2)
	light.light_energy = 2.2
	light.omni_range = 11.0
	light.position = Vector3(0, 1.8, 0)
	g.add_child(light)
	return {"group": g, "light": light, "particles": particles, "pos": pos}

static func make_fog_gate(parent: Node, pos: Vector3, rot_y: float, tint: Color) -> Node3D:
	var g := Node3D.new()
	g.position = pos
	g.rotation.y = rot_y
	parent.add_child(g)
	var stone := mat(Color(0.36, 0.34, 0.4), 1.0)
	box(g, Vector3(0.9, 6.2, 0.9), Vector3(-2.4, 3.1, 0), stone)
	box(g, Vector3(0.9, 6.2, 0.9), Vector3(2.4, 3.1, 0), stone)
	box(g, Vector3(5.8, 0.9, 1.0), Vector3(0, 6.4, 0), stone)
	var fog_mat := StandardMaterial3D.new()
	fog_mat.albedo_color = Color(tint.r, tint.g, tint.b, 0.38)
	fog_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fog_mat.emission_enabled = true
	fog_mat.emission = tint
	fog_mat.emission_energy_multiplier = 0.7
	fog_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var quad := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(4.2, 6.0)
	quad.mesh = qm
	quad.material_override = fog_mat
	quad.position = Vector3(0, 3.0, 0)
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.add_child(quad)
	return g

# ---------------------------------------------------------------- world
static func build_world(parent: Node) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20270101
	var result := {"bonfires": [], "flags": [], "ward": null, "castle_gate": null}
	var stone := mat(Color(0.42, 0.4, 0.44), 1.0)
	var stone_dark := mat(Color(0.3, 0.29, 0.33), 1.0)
	var wood := mat(Color(0.38, 0.26, 0.15), 0.95)
	var wood_dark := mat(Color(0.26, 0.17, 0.1), 0.95)

	build_terrain(parent)
	build_river(parent)

	# ---- Ember Village (start / main bonfire)
	var village := Node3D.new()
	parent.add_child(village)
	var house_spots := [Vector3(-9, 0, 48), Vector3(10, 0, 50), Vector3(-13, 0, 62), Vector3(12, 0, 63), Vector3(-4, 0, 68), Vector3(7, 0, 70)]
	var wall_cols := [Color(0.62, 0.55, 0.44), Color(0.55, 0.48, 0.4), Color(0.66, 0.58, 0.47)]
	var roof_cols := [Color(0.32, 0.22, 0.16), Color(0.4, 0.26, 0.17), Color(0.28, 0.2, 0.14)]
	for i in range(house_spots.size()):
		var hp: Vector3 = house_spots[i]
		var p := Vector3(hp.x, terrain_height(hp.x, hp.z), hp.z)
		_house(village, p, rng.randf() * TAU, wall_cols[i % 3], roof_cols[i % 3], i == 0)
	# well
	var well := Node3D.new()
	well.position = Vector3(-7, terrain_height(-7, 56), 56)
	village.add_child(well)
	cyl(well, 1.1, 1.2, 1.0, Vector3(0, 0.5, 0), stone, 10)
	box(well, Vector3(0.18, 2.4, 0.18), Vector3(-0.9, 1.2, 0), wood)
	box(well, Vector3(0.18, 2.4, 0.18), Vector3(0.9, 1.2, 0), wood)
	cone(well, 1.7, 1.0, Vector3(0, 2.8, 0), roof_cols[0], 4)
	# main bonfire
	var bf1 := make_bonfire(parent, Vector3(2.5, terrain_height(2.5, 57), 57))
	bf1["zone"] = "village"
	result.bonfires.append(bf1)
	# road gate arch north of village
	var gate := Node3D.new()
	gate.position = Vector3(0, terrain_height(0, 38), 38)
	gate.rotation.y = 0.3
	parent.add_child(gate)
	cyl(gate, 0.35, 0.45, 5.2, Vector3(-2.8, 2.6, 0), wood_dark, 8)
	cyl(gate, 0.35, 0.45, 5.2, Vector3(2.8, 2.6, 0), wood_dark, 8)
	var beam := cyl(gate, 0.28, 0.28, 7.4, Vector3(0, 5.0, 0), wood_dark, 8)
	beam.rotation.z = PI * 0.5

	# ---- Church of Dawn (west, boss 1)
	var church := Node3D.new()
	church.position = Vector3(-48, terrain_height(-48, -2), -2)
	parent.add_child(church)
	box(church, Vector3(16, 4.5, 0.9), Vector3(0, 2.25, -6), stone)          # north wall
	box(church, Vector3(16, 3.2, 0.9), Vector3(0, 1.6, 6), stone)           # south broken wall
	box(church, Vector3(0.9, 5.5, 12), Vector3(-8, 2.75, 0), stone)         # west wall
	box(church, Vector3(0.9, 2.2, 12), Vector3(8, 1.1, 0), stone)           # east door wall stubs
	box(church, Vector3(5, 11, 5), Vector3(-6, 5.5, -6), stone_dark)        # tower
	var spire := cone(church, 3.8, 7.5, Vector3(-6, 14.7, -6), stone_dark, 4)
	spire.rotation.y = PI * 0.25
	spire.rotation.z = 0.06
	var altar := box(church, Vector3(5, 1.2, 2.2), Vector3(-3, 0.6, 0), stone)
	altar.rotation.y = 0.2
	# stained glass glow
	var glass := box(church, Vector3(0.2, 3.4, 2.2), Vector3(-7.4, 3.4, -6), mat_emissive(Color(0.95, 0.75, 0.3), 1.5))
	glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for i in range(7):
		var px := rng.randf_range(-7.0, 7.0)
		var pz := rng.randf_range(-5.0, 5.0)
		box(church, Vector3(rng.randf_range(0.8, 2.0), rng.randf_range(0.5, 1.6), rng.randf_range(0.8, 2.0)), Vector3(px, 0.5, pz), stone_dark)
	make_fog_gate(parent, Vector3(-37, terrain_height(-37, -2), -2), PI * 0.5, Color(0.95, 0.85, 0.55))

	# ---- River, bridge, east ward, Moses hut
	var bridge := Node3D.new()
	parent.add_child(bridge)
	for i in range(9):
		var bx := 14.0 + float(i) * 2.4
		var bz := -8.0 + sin(float(i) * 0.3) * 0.4
		var by := maxf(terrain_height(bx - 2.0, bz), terrain_height(bx + 2.0, bz)) + 1.1
		var plank := box(bridge, Vector3(2.7, 0.22, 4.2), Vector3(bx, by, bz), wood)
		plank.rotation.z = 0.04
	for sx in [15.5, 24.0, 32.5]:
		for sz in [-10.6, -5.4]:
			var sy := terrain_height(sx, sz)
			cyl(bridge, 0.22, 0.26, 2.6, Vector3(sx, sy + 1.4, sz), wood_dark, 7)
	# ward plane at east end until Moses' letter is earned
	var ward := Node3D.new()
	ward.position = Vector3(35.5, terrain_height(35.5, -8), -8)
	ward.rotation.y = PI * 0.5
	parent.add_child(ward)
	var ward_mat := StandardMaterial3D.new()
	ward_mat.albedo_color = Color(0.3, 0.8, 1.0, 0.32)
	ward_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ward_mat.emission_enabled = true
	ward_mat.emission = Color(0.3, 0.7, 1.0)
	ward_mat.emission_energy_multiplier = 0.9
	ward_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var wq := MeshInstance3D.new()
	var wqm := QuadMesh.new()
	wqm.size = Vector2(6.5, 5.5)
	wq.mesh = wqm
	wq.material_override = ward_mat
	wq.position = Vector3(0, 2.7, 0)
	ward.add_child(wq)
	result.ward = ward
	_house(parent, Vector3(42, terrain_height(42, -3), -3), -0.6, Color(0.6, 0.54, 0.42), Color(0.45, 0.36, 0.26))
	# small pier + boat at river south
	for i in range(4):
		box(parent, Vector3(2.6, 0.18, 1.1), Vector3(19.0, 0.75, 4.0 + float(i) * 1.15), wood)

	# ---- Cathedral of the Fugue (north-east, boss 2: Bach)
	var cath := Node3D.new()
	cath.position = Vector3(58, terrain_height(58, -72), -72)
	cath.rotation.y = -0.5
	parent.add_child(cath)
	box(cath, Vector3(20, 11, 0.9), Vector3(0, 5.5, -8), stone)
	box(cath, Vector3(20, 7, 0.9), Vector3(0, 3.5, 8), stone)
	box(cath, Vector3(0.9, 9, 16), Vector3(-10, 4.5, 0), stone)
	box(cath, Vector3(0.9, 9, 16), Vector3(10, 4.5, 0), stone)
	for sx in [-8.5, 8.5]:
		cyl(cath, 1.7, 2.1, 19, Vector3(sx, 9.5, -8), stone_dark, 10)
		cone(cath, 2.5, 6.5, Vector3(sx, 22.2, -8), mat(Color(0.2, 0.16, 0.3), 0.9), 10)
	var rose := cyl(cath, 2.3, 2.3, 0.25, Vector3(0, 7.5, -7.5), mat_emissive(Color(0.6, 0.35, 0.95), 1.6), 20)
	rose.rotation.x = PI * 0.5
	rose.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# organ pipes inside the arch
	for i in range(7):
		var ph := 5.0 + float(6 - absi(i - 3)) * 0.9
		cyl(cath, 0.32, 0.32, ph, Vector3(-4.5 + float(i) * 1.5, ph * 0.5 + 1.0, -6.8), mat(Color(0.75, 0.7, 0.6), 0.35, 0.7), 8)
	make_fog_gate(parent, Vector3(49, terrain_height(49, -62), -62), -0.6, Color(0.7, 0.55, 1.0))
	# road camp bonfire
	var bf2 := make_bonfire(parent, Vector3(44, terrain_height(44, -48), -48))
	bf2["zone"] = "cathedral_road"
	result.bonfires.append(bf2)

	# ---- Omid Castle (north-west hill, final boss)
	var castle_pos := Vector3(-62, terrain_height(-62, -88), -88)
	var castle := Node3D.new()
	castle.position = castle_pos
	castle.rotation.y = 0.45
	parent.add_child(castle)
	box(castle, Vector3(26, 10, 1.6), Vector3(0, 5, -11), stone_dark)
	box(castle, Vector3(26, 10, 1.6), Vector3(0, 5, 11), stone_dark)
	box(castle, Vector3(1.6, 10, 22), Vector3(-13, 5, 0), stone_dark)
	box(castle, Vector3(1.6, 10, 22), Vector3(13, 5, 0), stone_dark)
	for cx in [-13.0, 13.0]:
		for cz in [-11.0, 11.0]:
			cyl(castle, 2.6, 3.2, 17, Vector3(cx, 8.5, cz), stone_dark, 10)
			cone(castle, 3.8, 6.5, Vector3(cx, 20.2, cz), mat(Color(0.45, 0.12, 0.18), 0.9), 10)
	box(castle, Vector3(13, 15, 10), Vector3(0, 7.5, -3), stone)
	cone(castle, 8.5, 8, Vector3(0, 19, -3), mat(Color(0.2, 0.15, 0.28), 0.9), 4)
	# gate + portcullis (raised by main when the quest allows)
	box(castle, Vector3(6.5, 8, 0.6), Vector3(0, 4, 11.1), mat(Color(0.05, 0.04, 0.08), 1.0))
	var portcullis := Node3D.new()
	portcullis.position = Vector3(0, 0, 11.6)
	castle.add_child(portcullis)
	for i in range(7):
		cyl(portcullis, 0.09, 0.09, 7.6, Vector3(-2.7 + float(i) * 0.9, 3.8, 0), mat(Color(0.25, 0.25, 0.3), 0.4, 0.8), 6)
	box(portcullis, Vector3(6.2, 0.35, 0.2), Vector3(0, 2.2, 0), mat(Color(0.25, 0.25, 0.3), 0.4, 0.8))
	box(portcullis, Vector3(6.2, 0.35, 0.2), Vector3(0, 5.4, 0), mat(Color(0.25, 0.25, 0.3), 0.4, 0.8))
	result.castle_gate = portcullis
	# banners (animated sway in main)
	for bx in [-12.0, 12.0]:
		var pole := cyl(castle, 0.12, 0.12, 9.0, Vector3(bx, 12.0, 12.2), wood_dark, 6)
		pole.cast_shadow = false
		var flag := box(castle, Vector3(2.6, 1.7, 0.08), Vector3(bx + 1.35, 15.4, 12.2), mat(Color(0.55, 0.1, 0.16), 0.9))
		flag.cast_shadow = false
		result.flags.append(flag)
	make_fog_gate(parent, Vector3(-52, terrain_height(-52, -76), -76), 0.7, Color(1.0, 0.45, 0.5))
	# castle approach camp bonfire
	var bf3 := make_bonfire(parent, Vector3(-44, terrain_height(-44, -62), -62))
	bf3["zone"] = "castle_road"
	result.bonfires.append(bf3)

	# ---- scattered nature
	var placed := 0
	var tries := 0
	while placed < 85 and tries < 600:
		tries += 1
		var x := rng.randf_range(-125.0, 125.0)
		var z := rng.randf_range(-125.0, 125.0)
		var h := terrain_height(x, z)
		if h < 0.6:
			continue
		var near_flat := false
		for f in _flats():
			var fv: Vector4 = f
			if hypot(x - fv.x, z - fv.y) < fv.z * 0.75:
				near_flat = true
				break
		if near_flat:
			continue
		if rng.randf() < 0.55:
			_pine(parent, Vector3(x, h, z), rng)
		else:
			_dead_tree(parent, Vector3(x, h, z), rng)
		placed += 1
	for i in range(46):
		var x := rng.randf_range(-125.0, 125.0)
		var z := rng.randf_range(-125.0, 125.0)
		var h := terrain_height(x, z)
		if h < 0.3:
			continue
		var rock := sphere(parent, rng.randf_range(0.7, 2.0), Vector3(x, h + 0.3, z), mat(Color(0.42, 0.42, 0.46), 1.0), 7)
		rock.scale = Vector3(1.0, rng.randf_range(0.5, 0.8), 1.0)
		rock.rotation.y = rng.randf() * TAU
	for i in range(120):
		var x := rng.randf_range(-120.0, 120.0)
		var z := rng.randf_range(-120.0, 120.0)
		var h := terrain_height(x, z)
		if h < 0.5:
			continue
		var tuft := cone(parent, 0.32, rng.randf_range(0.5, 0.9), Vector3(x, h + 0.3, z), mat(Color(0.2, 0.34, 0.16), 1.0), 5)
		tuft.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	return result
