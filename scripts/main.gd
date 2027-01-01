extends Node3D
## THE LAST TESTAMENT — a native Windows Souls-like (Godot 4).
## Glue: environment, camera, world, player, enemies & bosses, NPC dialogue,
## fog gates, bonfires, souls-drop death loop, quests and save/load.

const WorldBuilder = preload("res://scripts/world_builder.gd")
const PlayerScript = preload("res://scripts/player.gd")
const EnemyScript = preload("res://scripts/enemy.gd")
const NpcScript = preload("res://scripts/npc.gd")
const HudScript = preload("res://scripts/hud.gd")
const SfxScript = preload("res://scripts/sfx.gd")

const SAVE_PATH := "user://the_last_testament.cfg"
const CASTLE_CENTER := Vector2(-62, -88)

var mode := "title"  # title | playing | dialogue | bonfire | paused | dead
var player: Node3D = null
var hud: CanvasLayer = null
var sfx: Node = null
var camera: Camera3D = null

var cam_yaw := 0.0
var cam_pitch := 0.32
var cam_dist := 7.2
var shake := 0.0
var title_t := 0.0
var cam_snapped := false

var enemies: Array = []
var bosses := {}
var npcs: Array = []
var bonfires: Array = []
var fog_gates: Array = []
var fog_nodes := {}
var current_boss: Node3D = null
var active_gate: Dictionary = {}

var flags := {}
var bonfire_zone := "village"
var current_bonfire: Dictionary = {}
var dropped := {"amount": 0, "pos": Vector3.ZERO}
var souls_orb: MeshInstance3D = null
var souls_orb_light: OmniLight3D = null

var ward_node: Node3D = null
var portcullis: Node3D = null
var portcullis_home := Vector3.ZERO
var castle_open := false

var interact_npc: Node3D = null
var interact_bonfire: Dictionary = {}
var interact_gate: Dictionary = {}

var dlg_npc: Node3D = null
var dlg_pages: Array = []
var dlg_idx := 0
var dlg_end := ""
var dlg_choices: Array = []
var dlg_choice_action := ""

var respawn_t := -1.0
var arena_exit_t := -1.0
var dio_t := 6.0
var dio_line := 0
var last_objective := ""
var estus_shard_price := 500

var _jester_spawned := false

# --------------------------------------------------------------------- setup
func _ready() -> void:
	randomize()
	_default_flags()
	_build_environment()
	var world: Dictionary = WorldBuilder.build_world(self)
	bonfires = world.get("bonfires", [])
	ward_node = world.get("ward", null)
	portcullis = world.get("castle_gate", null)
	if portcullis != null:
		portcullis_home = portcullis.position
	_find_fog_nodes()
	sfx = SfxScript.new()
	add_child(sfx)
	hud = HudScript.new()
	add_child(hud)
	hud.new_game_pressed.connect(_on_new_game)
	hud.continue_pressed.connect(_on_continue)
	hud.bonfire_rest.connect(_on_bonfire_rest)
	hud.bonfire_level_up.connect(_on_level_up)
	hud.bonfire_leave.connect(_leave_bonfire)
	hud.dialogue_choice.connect(_on_dialogue_choice)
	hud.pause_resume.connect(_resume_game)
	hud.pause_quit_title.connect(_quit_to_title)
	# player
	player = PlayerScript.new()
	player.add_to_group("player")
	add_child(player)
	player.died.connect(_on_player_died)
	player.swing_started.connect(_on_player_swing)
	player.hit_landed.connect(_on_player_hit_landed)
	player.blocked_hit.connect(_on_player_blocked)
	player.dodged_hit.connect(_on_player_dodged)
	# camera
	camera = Camera3D.new()
	camera.fov = 62.0
	camera.far = 800.0
	camera.current = true
	add_child(camera)
	_spawn_all_enemies()
	_spawn_all_npcs()
	_register_fog_gates()
	_build_souls_orb()
	player.enemies = enemies
	_place_at_bonfire("village")
	player.active = false
	hud.show_title(_has_save())
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_update_objective(false)

func _default_flags() -> void:
	flags = {
		"intro_done": false,
		"ward_open": false,
		"dio_help": false,
		"estus_shard_bought": false,
		"jesus_dead": false,
		"bach_dead": false,
		"omid_dead": false,
		"prince_freed": false,
		"game_won": false,
	}

func _build_environment() -> void:
	var we := WorldEnvironment.new()
	add_child(we)
	var env := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.13, 0.12, 0.28)
	sm.sky_horizon_color = Color(0.54, 0.30, 0.25)
	sm.sky_curve = 0.12
	sm.sky_energy_multiplier = 1.0
	sm.ground_bottom_color = Color(0.05, 0.04, 0.06)
	sm.ground_horizon_color = Color(0.42, 0.27, 0.22)
	sm.ground_curve = 0.08
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.36, 0.31, 0.40)
	env.ambient_light_energy = 0.85
	env.fog_enabled = true
	env.fog_light_color = Color(0.47, 0.38, 0.42)
	env.fog_light_energy = 0.9
	env.fog_density = 0.0055
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.05
	env.glow_enabled = true
	env.glow_intensity = 0.3
	env.glow_strength = 0.7
	env.glow_bloom = 0.08
	we.environment = env
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -38, 0)
	sun.light_color = Color(1.0, 0.74, 0.52)
	sun.light_energy = 1.15
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 260.0
	add_child(sun)

func _find_fog_nodes() -> void:
	var known := {
		"church": Vector2(-37, -2),
		"cathedral": Vector2(49, -62),
		"castle": Vector2(-52, -76),
	}
	for child in get_children():
		if child is Node3D:
			var n := child as Node3D
			for id in known.keys():
				var kp: Vector2 = known[id]
				if Vector2(n.position.x, n.position.z).distance_to(kp) < 1.2:
					fog_nodes[id] = n

# ------------------------------------------------------------------ spawning
func _spawn_enemy(cfg: Dictionary, pos: Vector2, yaw: float) -> Node3D:
	var e: Node3D = EnemyScript.new()
	e.setup(cfg)
	e.position = Vector3(pos.x, WorldBuilder.terrain_height(pos.x, pos.z), pos.z)
	e.rotation.y = yaw
	add_child(e)
	e.player_ref = player
	e.died.connect(_on_enemy_died)
	e.sound.connect(_on_enemy_sound.bind(e))
	e.phase_event.connect(_on_phase_event)
	e.ability_used.connect(_on_ability_used)
	enemies.append(e)
	if bool(cfg.get("boss", false)):
		bosses[str(cfg.get("id", ""))] = e
	return e

func _spawn_all_enemies() -> void:
	var hollow := {"name": "Hollow", "hp": 95.0, "damage": 15.0, "speed": 3.3, "poise": 30.0, "souls": 35, "weapon": "axe", "cloth": Color(0.38, 0.33, 0.28), "armor": Color(0.4, 0.38, 0.36), "cooldown": 1.4}
	var soldier := {"name": "Omid's Soldier", "hp": 135.0, "damage": 18.0, "speed": 3.5, "poise": 42.0, "souls": 55, "weapon": "sword", "helmet": true, "cloth": Color(0.30, 0.30, 0.38), "armor": Color(0.52, 0.54, 0.60), "cooldown": 1.25}
	var ashen := {"name": "Ashen Knight", "hp": 270.0, "damage": 26.0, "speed": 3.7, "poise": 68.0, "souls": 115, "weapon": "sword", "helmet": true, "cape": true, "cloth": Color(0.16, 0.15, 0.21), "armor": Color(0.32, 0.32, 0.42), "cooldown": 1.1}
	var regulars := [
		[hollow, Vector2(-6, 34)], [hollow, Vector2(8, 30)],
		[soldier, Vector2(-20, 18)], [hollow, Vector2(-30, 6)],
		[hollow, Vector2(18, -16)], [soldier, Vector2(-14, -18)],
		[soldier, Vector2(40, -16)], [hollow, Vector2(38, 2)],
		[hollow, Vector2(30, 20)], [soldier, Vector2(52, -44)],
		[ashen, Vector2(60, -58)], [soldier, Vector2(-30, -40)],
		[ashen, Vector2(-48, -55)], [hollow, Vector2(-38, -70)],
	]
	var rng := RandomNumberGenerator.new()
	rng.seed = 777
	for entry in regulars:
		var cfg: Dictionary = (entry[0] as Dictionary).duplicate()
		var p: Vector2 = entry[1]
		_spawn_enemy(cfg, p, rng.randf_range(0.0, TAU))
	# --- bosses ---
	var jesus_cfg := {
		"id": "jesus", "name": "Jesus the Nazarene", "boss": true, "dormant": true,
		"hp": 900.0, "damage": 24.0, "speed": 3.4, "poise": 85.0, "souls": 1200,
		"weapon": "staff", "scale": 1.15, "halo": true,
		"cloth": Color(0.88, 0.85, 0.76), "armor": Color(0.80, 0.68, 0.30),
		"aggro": 60.0, "leash": 80.0, "cooldown": 1.5,
		"attacks": [
			{"name": "gentle_strike", "windup": 0.85, "recover": 1.0, "dmg": 1.0, "reach": 3.0, "lunge": 2.2, "min_phase": 0, "weight": 2},
			{"name": "miracle_smite", "windup": 1.35, "recover": 1.2, "dmg": 1.9, "reach": 7.5, "lunge": 0.0, "min_phase": 0, "weight": 1},
			{"name": "sermon_combo", "windup": 0.6, "recover": 0.7, "dmg": 0.85, "reach": 3.2, "lunge": 3.6, "min_phase": 1, "weight": 2},
		],
		"phase_fracs": [0.6], "phase_events": {"1": "sermon"},
		"ability": {"type": "heal", "cooldown": 20.0, "below": 0.75, "amount": 0.25},
	}
	_spawn_enemy(jesus_cfg, Vector2(-55, -2), PI * 0.5)
	var bach_cfg := {
		"id": "bach", "name": "Johann Sebastian Bach", "boss": true, "dormant": true,
		"hp": 1350.0, "damage": 30.0, "speed": 3.9, "poise": 95.0, "souls": 2500,
		"weapon": "sword", "scale": 1.2,
		"cloth": Color(0.20, 0.16, 0.32), "armor": Color(0.62, 0.62, 0.70), "skin": Color(0.88, 0.72, 0.56),
		"aggro": 60.0, "leash": 80.0, "cooldown": 1.2,
		"attacks": [
			{"name": "quill_slash", "windup": 0.55, "recover": 0.8, "dmg": 1.0, "reach": 3.1, "lunge": 2.6, "min_phase": 0, "weight": 2},
			{"name": "organ_burst", "windup": 1.4, "recover": 1.2, "dmg": 1.7, "reach": 8.0, "lunge": 0.0, "min_phase": 0, "weight": 1},
			{"name": "fugue_decimation", "windup": 0.8, "recover": 1.1, "dmg": 1.5, "reach": 3.4, "lunge": 4.6, "min_phase": 1, "weight": 2},
		],
		"phase_fracs": [0.5], "phase_events": {"1": "fugue"},
	}
	_spawn_enemy(bach_cfg, Vector2(63, -78), -0.73)
	var omid_cfg := {
		"id": "omid", "name": "Omid Dana", "boss": true, "dormant": true,
		"hp": 2300.0, "damage": 38.0, "speed": 4.1, "poise": 130.0, "souls": 6000,
		"weapon": "sword", "scale": 1.35, "crown": true, "cape": true, "glow_eyes": true,
		"cloth": Color(0.36, 0.06, 0.11), "armor": Color(0.17, 0.15, 0.19),
		"aggro": 60.0, "leash": 90.0, "cooldown": 1.15,
		"attacks": [
			{"name": "tyrant_cleave", "windup": 0.9, "recover": 1.0, "dmg": 1.1, "reach": 3.6, "lunge": 3.0, "min_phase": 0, "weight": 2},
			{"name": "testament_strike", "windup": 1.1, "recover": 1.2, "dmg": 1.6, "reach": 4.0, "lunge": 5.0, "min_phase": 1, "weight": 2},
			{"name": "royal_sweep", "windup": 1.0, "recover": 1.3, "dmg": 1.8, "reach": 4.4, "lunge": 2.0, "min_phase": 2, "weight": 2},
		],
		"phase_fracs": [0.66, 0.33], "phase_events": {"1": "summon_jester", "2": "enrage"},
	}
	_spawn_enemy(omid_cfg, Vector2(-66, -94), 0.66)

func _spawn_npc(cfg: Dictionary, pos: Vector2, yaw: float) -> Node3D:
	var n: Node3D = NpcScript.new()
	n.setup(cfg)
	n.position = Vector3(pos.x, WorldBuilder.terrain_height(pos.x, pos.z), pos.z)
	n.rotation.y = yaw
	add_child(n)
	npcs.append(n)
	return n

func _spawn_all_npcs() -> void:
	_spawn_npc({"id": "marigold", "name": "Elder Marigold", "mesh": {"cloth": Color(0.20, 0.40, 0.38), "armor": Color(0.4, 0.38, 0.3), "hood": true}}, Vector2(0, 52), PI)
	_spawn_npc({"id": "ali", "name": "Ali Daei — Merchant", "mesh": {"cloth": Color(0.72, 0.42, 0.18), "armor": Color(0.45, 0.36, 0.26)}}, Vector2(-7.5, 63.5), 0.6)
	_spawn_npc({"id": "moses", "name": "Moses", "weapon": "staff", "mesh": {"cloth": Color(0.45, 0.36, 0.24), "armor": Color(0.5, 0.44, 0.34), "skin": Color(0.62, 0.46, 0.32)}}, Vector2(12.0, -4.5), PI * 0.5)
	_spawn_npc({"id": "dio", "name": "Dio", "mesh": {"cloth": Color(0.45, 0.12, 0.40), "armor": Color(0.3, 0.2, 0.34), "hood": true}}, Vector2(-33.5, 4.5), PI * 0.5)
	_spawn_npc({"id": "navabi", "name": "Navabi", "weapon": "sword", "mesh": {"cloth": Color(0.50, 0.10, 0.14), "armor": Color(0.45, 0.40, 0.38), "cape": true}}, Vector2(-41.5, -59), 0.8)
	var prince := _spawn_npc({"id": "prince", "name": "Prince Reza", "mesh": {"cloth": Color(0.16, 0.22, 0.55), "armor": Color(0.75, 0.7, 0.4), "crown": true}}, Vector2(-57.5, -83), 0.7)
	prince.visible = false

func _register_fog_gates() -> void:
	fog_gates = [
		{"id": "church", "fog": Vector2(-37, -2), "spawn": Vector2(-43, -2), "outside": Vector2(-34, -2), "center": Vector2(-48, -2), "r": 10.0, "boss": "jesus"},
		{"id": "cathedral", "fog": Vector2(49, -62), "spawn": Vector2(54, -67), "outside": Vector2(45, -58), "center": Vector2(58, -72), "r": 12.0, "boss": "bach"},
		{"id": "castle", "fog": Vector2(-52, -76), "spawn": Vector2(-57, -82), "outside": Vector2(-49, -73), "center": Vector2(-62, -88), "r": 14.0, "boss": "omid"},
	]

func _build_souls_orb() -> void:
	souls_orb = MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.32
	sm.height = 0.7
	sm.radial_segments = 10
	sm.rings = 6
	souls_orb.mesh = sm
	souls_orb.material_override = WorldBuilder.mat_emissive(Color(0.55, 0.95, 1.0), 2.4)
	souls_orb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	souls_orb.visible = false
	add_child(souls_orb)
	souls_orb_light = OmniLight3D.new()
	souls_orb_light.light_color = Color(0.5, 0.9, 1.0)
	souls_orb_light.light_energy = 1.6
	souls_orb_light.omni_range = 6.0
	souls_orb.add_child(souls_orb_light)

func _place_souls_orb() -> void:
	if souls_orb == null:
		return
	if int(dropped.get("amount", 0)) > 0:
		var p: Vector3 = dropped.get("pos", Vector3.ZERO)
		souls_orb.global_position = Vector3(p.x, WorldBuilder.terrain_height(p.x, p.z) + 1.1, p.z)
		souls_orb.visible = true
	else:
		souls_orb.visible = false

# ------------------------------------------------------------------- helpers
func _yaw_toward(from: Vector3, to: Vector3) -> float:
	return atan2(to.x - from.x, to.z - from.z)

func _bf_by_zone(zone: String) -> Dictionary:
	for bf in bonfires:
		if str(bf.get("zone", "")) == zone:
			return bf
	return bonfires[0] if bonfires.size() > 0 else {}

func _place_at_bonfire(zone: String) -> void:
	var bf := _bf_by_zone(zone)
	if bf.is_empty():
		return
	var p: Vector3 = bf.get("pos", Vector3.ZERO)
	var target := Vector3(p.x, 0, p.z + 2.6)
	target.y = WorldBuilder.terrain_height(target.x, target.z)
	player.global_position = target
	player.rotation.y = _yaw_toward(target, Vector3(0, target.y, -5))
	cam_yaw = player.rotation.y + PI
	cam_pitch = 0.32
	cam_snapped = false

func _toast(text: String, dur := 4.0) -> void:
	hud.show_toast(text, dur)

func _level_cost() -> int:
	return int(50.0 * pow(1.30, float(player.get("level", 1) - 1))) + 30

func _capture_mouse() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _show_mouse() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

# --------------------------------------------------------------------- input
func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and mode == "playing" and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var mm := event as InputEventMouseMotion
		cam_yaw -= mm.relative.x * 0.0032
		cam_pitch = clampf(cam_pitch + mm.relative.y * 0.0028, -0.30, 1.15)
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			if mode == "playing" and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				_capture_mouse()
			elif mode == "dialogue" and dlg_choices.is_empty():
				_advance_dialogue()
				get_viewport().set_input_as_handled()
	elif event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		match k.keycode:
			KEY_ESCAPE:
				_on_escape()
				get_viewport().set_input_as_handled()
			KEY_H:
				_toggle_help()
			KEY_E:
				if mode == "dialogue" and dlg_choices.is_empty():
					_advance_dialogue()
				elif mode == "playing":
					_try_interact()
			KEY_TAB, KEY_F:
				if mode == "playing":
					_toggle_lockon()
					get_viewport().set_input_as_handled()
			KEY_M:
				var muted := AudioServer.is_bus_mute(0)
				AudioServer.set_bus_mute(0, not muted)
				if mode == "playing":
					_toast("Sound %s" % ["ON" if muted else "OFF"], 1.2)

func _toggle_help() -> void:
	if mode in ["dialogue", "bonfire"]:
		return
	hud.show_help(not hud.is_help_visible())

func _on_escape() -> void:
	if hud.is_help_visible():
		hud.show_help(false)
		return
	match mode:
		"playing":
			mode = "paused"
			player.active = false
			hud.show_pause(true)
			_show_mouse()
		"paused":
			_resume_game()
		"bonfire":
			_leave_bonfire()
		"dialogue":
			_finish_dialogue()

func _resume_game() -> void:
	if mode != "paused":
		return
	mode = "playing"
	player.active = true
	hud.show_pause(false)
	hud.show_help(false)
	_capture_mouse()

func _quit_to_title() -> void:
	_save_game()
	get_tree().reload_current_scene()

# ---------------------------------------------------------------------- loop
func _process(delta: float) -> void:
	shake = maxf(0.0, shake - delta * 2.4)
	if mode == "title":
		_title_camera(delta)
		return
	if mode == "dead":
		respawn_t -= delta
		if respawn_t <= 0.0:
			_do_respawn()
		return
	if mode == "playing":
		_update_camera(delta)
		_update_interactions()
		_apply_blockers()
		_update_timers(delta)
	# HUD mirrors
	var maxh := float(player.get("max_hp", 1.0))
	var maxs := float(player.get("max_stamina", 1.0))
	hud.set_player_bars(float(player.get("hp", 0.0)) / maxf(maxh, 1.0), float(player.get("stamina", 0.0)) / maxf(maxs, 1.0), int(player.get("estus", 0)), int(player.get("estus_max", 3)))
	hud.set_souls(int(player.get("souls", 0)))
	if current_boss != null and is_instance_valid(current_boss):
		hud.show_boss(str(current_boss.get("display_name")), float(current_boss.call("hp_frac")))
	# souls orb pickup
	if mode == "playing" and int(dropped.get("amount", 0)) > 0 and souls_orb != null and souls_orb.visible:
		if player.global_position.distance_to(souls_orb.global_position) < 2.0:
			var amt := int(dropped.get("amount", 0))
			player.set("souls", int(player.get("souls", 0)) + amt)
			dropped["amount"] = 0
			souls_orb.visible = false
			sfx.play("bonfire", -10.0)
			_toast("Recovered %d souls." % amt, 2.5)
			_save_game()
	if souls_orb != null and souls_orb.visible:
		souls_orb.rotation.y += delta * 1.5

func _title_camera(delta: float) -> void:
	title_t += delta
	var bf := _bf_by_zone(bonfire_zone)
	var center: Vector3 = bf.get("pos", Vector3(2.5, 0, 57))
	var a := title_t * 0.07
	var target := center + Vector3(sin(a) * 17.0, 6.0, cos(a) * 17.0)
	target.y = maxf(target.y, WorldBuilder.terrain_height(target.x, target.z) + 2.0)
	camera.global_position = camera.global_position.lerp(target, minf(1.0, delta * 2.0))
	camera.look_at(center + Vector3(0, 1.6, 0))

func _update_camera(delta: float) -> void:
	player.set("cam_yaw", cam_yaw)
	var lock: Node3D = player.get("lock_target")
	if lock != null and is_instance_valid(lock) and bool(lock.get("alive")):
		var d: Vector3 = lock.global_position - player.global_position
		d.y = 0.0
		if d.length() > 0.1:
			var want := atan2(-d.x, -d.z)
			cam_yaw = lerp_angle(cam_yaw, want, minf(1.0, delta * 5.0))
			cam_pitch = lerpf(cam_pitch, 0.34, minf(1.0, delta * 2.0))
			player.set("cam_yaw", cam_yaw)
	var cp := cos(cam_pitch)
	var offset := Vector3(sin(cam_yaw) * cp, sin(cam_pitch), cos(cam_yaw) * cp) * cam_dist
	var desired: Vector3 = player.global_position + Vector3(0, 1.8, 0) + offset
	desired.y = maxf(desired.y, WorldBuilder.terrain_height(desired.x, desired.z) + 0.6)
	if not cam_snapped:
		camera.global_position = desired
		cam_snapped = true
	else:
		camera.global_position = camera.global_position.lerp(desired, 1.0 - exp(-16.0 * delta))
	var look: Vector3 = player.global_position + Vector3(0, 1.7, 0)
	if lock != null and is_instance_valid(lock) and bool(lock.get("alive")):
		look = look.lerp(lock.global_position + Vector3(0, 1.8, 0), 0.35)
	if shake > 0.0:
		look += Vector3(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * shake * 0.06
	camera.look_at(look)

func _update_timers(delta: float) -> void:
	# Dio's stones during Jesus
	if current_boss != null and str(current_boss.cfg.get("id", "")) == "jesus" and bool(flags.get("dio_help", false)):
		dio_t -= delta
		if dio_t <= 0.0:
			dio_t = 11.0
			var dio_lines := [
				"Dio hurls a stone! \"Nice sermon, Nazarene!\"",
				"Dio: \"I taught him that trick. Terrible student.\" *bonk*",
				"Dio pelts the Son with gravel. He turns the other cheek. RUDE.",
				"Dio whispers at the boss: \"This is the part where you lose.\" *thunk*",
			]
			_toast(dio_lines[dio_line % dio_lines.size()], 3.0)
			dio_line += 1
			current_boss.take_damage(0.0, 45.0, false, player.global_position)
			sfx.play("hit", -12.0)
			shake = maxf(shake, 0.12)
	# leave arena shortly after boss death
	if arena_exit_t > 0.0:
		arena_exit_t -= delta
		if arena_exit_t <= 0.0 and not active_gate.is_empty():
			var center: Vector2 = active_gate.get("center", Vector2.ZERO)
			var r := float(active_gate.get("r", 10.0))
			var pp := player.global_position
			if Vector2(pp.x, pp.z).distance_to(center) < r + 3.0:
				var out: Vector2 = active_gate.get("outside", center)
				player.global_position = Vector3(out.x, WorldBuilder.terrain_height(out.x, out.y), out.y)
				_toast("The fog lifts behind you. The road goes on.", 3.0)
			active_gate = {}

func _apply_blockers() -> void:
	var p := player.global_position
	# Moses' mist-door seals the whole east until he parts it
	if not bool(flags.get("ward_open", false)) and p.x > 33.0:
		p.x = 33.0
	# Omid's castle is sealed until both Seals break
	if not castle_open:
		var d := Vector2(p.x, p.z).distance_to(CASTLE_CENTER)
		if d < 15.5 and d > 0.01:
			var dir := (Vector2(p.x, p.z) - CASTLE_CENTER) / d
			var np := CASTLE_CENTER + dir * 15.5
			p.x = np.x
			p.z = np.y
	# while a boss lives, the fog keeps you in
	if current_boss != null and not active_gate.is_empty():
		var center: Vector2 = active_gate.get("center", Vector2.ZERO)
		var r := float(active_gate.get("r", 10.0)) - 1.0
		var d2 := Vector2(p.x, p.z).distance_to(center)
		if d2 > r and d2 > 0.01:
			var dir2 := (Vector2(p.x, p.z) - center) / d2
			var np2 := center + dir2 * r
			p.x = np2.x
			p.z = np2.y
	player.global_position = p

func _update_interactions() -> void:
	interact_npc = null
	interact_bonfire = {}
	interact_gate = {}
	var pp := player.global_position
	var best := 1e9
	for n in npcs:
		if not n.visible:
			continue
		var d: float = pp.distance_to(n.global_position)
		if d < 3.4 and d < best:
			best = d
			interact_npc = n
	for bf in bonfires:
		var bp: Vector3 = bf.get("pos", Vector3.ZERO)
		if pp.distance_to(bp) < 3.2:
			interact_bonfire = bf
	if current_boss == null:
		for g in fog_gates:
			var boss_id := str(g.get("boss", ""))
			var boss: Node3D = bosses.get(boss_id, null)
			if boss == null or not bool(boss.get("alive")):
				continue
			var fp: Vector2 = g.get("fog", Vector2.ZERO)
			if Vector2(pp.x, pp.z).distance_to(fp) < 2.6:
				interact_gate = g
	if not interact_gate.is_empty():
		if str(interact_gate.get("id", "")) == "castle" and not castle_open:
			hud.set_prompt("[E] Sealed — break the two Seals first")
		else:
			hud.set_prompt("[E] Traverse the fog gate")
	elif not interact_bonfire.is_empty():
		hud.set_prompt("[E] Rest at bonfire")
	elif interact_npc != null:
		hud.set_prompt("[E] Talk to %s" % str(interact_npc.get("display_name")))
	else:
		hud.set_prompt("")

func _try_interact() -> void:
	if not interact_gate.is_empty():
		if str(interact_gate.get("id", "")) == "castle" and not castle_open:
			_toast("A godless lock hums at the fog. Two Seals required — Jesus, and Bach.", 3.5)
			sfx.play("lockon", -10.0)
			return
		_enter_gate(interact_gate)
		return
	if not interact_bonfire.is_empty():
		_open_bonfire(interact_bonfire)
		return
	if interact_npc != null:
		_start_dialogue(interact_npc)

# ------------------------------------------------------------------ lock-on
func _set_lock(e: Node3D) -> void:
	_clear_lock()
	player.set("lock_target", e)
	if e != null and e.has_method("set_locked"):
		e.set_locked(true)
	sfx.play("lockon", -10.0)

func _clear_lock() -> void:
	var cur: Node3D = player.get("lock_target")
	if cur != null and is_instance_valid(cur) and cur.has_method("set_locked"):
		cur.set_locked(false)
	player.set("lock_target", null)

func _toggle_lockon() -> void:
	var cur: Node3D = player.get("lock_target")
	if cur != null and is_instance_valid(cur) and bool(cur.get("alive")):
		_clear_lock()
		return
	var pp := player.global_position
	var fwd := Vector3(-sin(cam_yaw), 0, -cos(cam_yaw))
	var best: Node3D = null
	var best_d := 21.0
	for e in enemies:
		if e == null or not is_instance_valid(e):
			continue
		if not bool(e.get("alive")) or bool(e.get("dormant")):
			continue
		var d: Vector3 = e.global_position - pp
		d.y = 0.0
		var dist := d.length()
		if dist > 20.0 or dist < 0.5:
			continue
		if fwd.dot(d.normalized()) < 0.3:
			continue
		if dist < best_d:
			best_d = dist
			best = e
	if best != null:
		_set_lock(best)

# ---------------------------------------------------------------- fog gates
func _enter_gate(gate: Dictionary) -> void:
	var boss: Node3D = bosses.get(str(gate.get("boss", "")), null)
	if boss == null:
		return
	var sp: Vector2 = gate.get("spawn", Vector2.ZERO)
	player.global_position = Vector3(sp.x, WorldBuilder.terrain_height(sp.x, sp.y), sp.y)
	player.rotation.y = _yaw_toward(player.global_position, boss.global_position)
	cam_yaw = player.rotation.y + PI
	cam_pitch = 0.34
	cam_snapped = false
	active_gate = gate
	boss.call("activate")
	current_boss = boss
	hud.show_boss(str(boss.get("display_name")), 1.0)
	var sub := ""
	match str(boss.cfg.get("id", "")):
		"jesus":
			sub = "Son of God · Turned the other cheek (twice)"
		"bach":
			sub = "Cantor of the Fugue · He plays. You bleed."
		"omid":
			sub = "Keeper of the Last Testament · The Prince's jailer"
	hud.show_banner(str(boss.get("display_name")).to_upper(), Color(0.99, 0.86, 0.52), sub, 2.6)
	_set_lock(boss)

func _set_fog_visible(gate_id: String, v: bool) -> void:
	var node: Node3D = fog_nodes.get(gate_id, null)
	if node == null:
		return
	if v:
		node.visible = true
		return
	var tw := create_tween()
	tw.tween_property(node, "scale", Vector3(0.01, 1.0, 0.01), 1.0)
	tw.tween_callback(func() -> void: node.visible = false)

# ------------------------------------------------------------------ enemies
func _on_enemy_sound(sound_name: String, e: Node3D) -> void:
	if mode == "title" or player == null:
		return
	var dist := player.global_position.distance_to(e.global_position)
	var vol := clampf(-3.0 - dist * 0.55, -26.0, -3.0)
	if sound_name == "roar":
		vol = clampf(-2.0 - dist * 0.15, -14.0, -2.0)
	sfx.play(sound_name, vol)

func _on_enemy_died(e: Node3D) -> void:
	var reward := int(e.get("souls_reward"))
	if bool(e.get("is_boss")):
		_on_boss_died(e)
		return
	player.set("souls", int(player.get("souls", 0)) + reward)
	_toast("+%d souls" % reward, 1.4)

func _on_boss_died(boss: Node3D) -> void:
	var bid := str(boss.cfg.get("id", ""))
	flags[bid + "_dead"] = true
	player.set("souls", int(player.get("souls", 0)) + int(boss.get("souls_reward")))
	current_boss = null
	hud.hide_boss()
	_clear_lock()
	hud.show_banner("GREAT ENEMY FELLED", Color(0.99, 0.86, 0.52), "", 3.0)
	sfx.play("victory", -4.0)
	shake = maxf(shake, 0.3)
	arena_exit_t = 3.2
	match bid:
		"jesus":
			_toast("The First Seal breaks with a polite little ding. (+%d souls)" % int(boss.get("souls_reward")), 4.5)
			_set_fog_visible("church", false)
		"bach":
			_toast("The Second Seal shatters — somewhere, a fugue resolves. (+%d souls)" % int(boss.get("souls_reward")), 4.5)
			_set_fog_visible("cathedral", false)
		"omid":
			_toast("Omid Dana has fallen. (+%d souls) *somewhere upstairs, a cage door rattles...*" % int(boss.get("souls_reward")), 5.0)
			_set_fog_visible("castle", false)
			for n in npcs:
				if str(n.get("npc_id")) == "prince":
					n.visible = true
	if bool(flags.get("jesus_dead", false)) and bool(flags.get("bach_dead", false)) and not castle_open:
		_open_castle()
	_update_objective(true)
	_save_game()

func _open_castle() -> void:
	castle_open = true
	if portcullis != null:
		var tw := create_tween()
		tw.tween_property(portcullis, "position:y", portcullis_home.y + 7.5, 2.5).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	_toast("The Testament Seal breaks — the castle portcullis rises!", 5.0)
	sfx.play("bonfire", -6.0)

func _on_phase_event(boss: Node3D, ev: String) -> void:
	match ev:
		"summon_jester":
			if not _jester_spawned:
				_jester_spawned = true
				var jp: Vector3 = boss.global_position + Vector3(randf_range(-3.0, 3.0), 0, randf_range(-3.0, 3.0))
				var jester_cfg := {
					"name": "Namjoo the Jester", "hp": 300.0, "damage": 18.0, "speed": 4.6,
					"poise": 25.0, "souls": 200, "weapon": "axe", "hood": true, "summoned": true,
					"cloth": Color(0.40, 0.15, 0.45), "armor": Color(0.55, 0.45, 0.2),
					"aggro": 60.0, "leash": 70.0, "cooldown": 0.9,
				}
				_spawn_enemy(jester_cfg, Vector2(jp.x, jp.z), randf() * TAU)
				player.set("enemies", enemies)
			_toast("Omid claps twice — NAMJOO THE JESTER obliges!", 4.0)
			sfx.play("roar", -8.0)
		"enrage":
			boss.call("apply_enrage", 1.25)
			_toast("Omid's smile cracks. The Testament burns hotter!", 4.0)
			sfx.play("roar", -6.0)
			shake = maxf(shake, 0.5)
		"fugue":
			_toast("The fugue quickens — Bach's fingers blur across the keys of war!", 4.0)
			sfx.play("roar", -8.0)
		"sermon":
			_toast("Jesus clears his throat and begins a sermon. It is worse than expected.", 4.0)
			sfx.play("heal", -6.0)

func _on_ability_used(_boss: Node3D, ability_name: String) -> void:
	if ability_name == "miracle":
		_toast("Jesus turns water into wine, drinks it, and heals! Show-off.", 3.5)
		shake = maxf(shake, 0.1)

# -------------------------------------------------------------------- player
func _on_player_swing(kind: String) -> void:
	match kind:
		"light":
			sfx.play("swing", -9.0)
		"heavy":
			sfx.play("swing", -6.0)
		"roll":
			sfx.play("roll", -13.0)
		"hurt":
			sfx.play("hurt", -7.0)
			hud.flash_damage()
			shake = maxf(shake, 0.3)
		"heal":
			sfx.play("heal", -9.0)

func _on_player_hit_landed() -> void:
	sfx.play("hit", -7.0)
	shake = maxf(shake, 0.08)

func _on_player_blocked() -> void:
	sfx.play("hit", -14.0)
	hud.flash_damage()
	shake = maxf(shake, 0.14)

func _on_player_dodged() -> void:
	pass

func _on_player_died() -> void:
	if mode == "dead":
		return
	mode = "dead"
	player.active = false
	var amt := int(player.get("souls", 0))
	dropped = {"amount": amt, "pos": player.global_position}
	player.set("souls", 0)
	_place_souls_orb()
	if current_boss != null:
		current_boss.call("reset_for_respawn")
		current_boss = null
		active_gate = {}
		arena_exit_t = -1.0
	hud.hide_boss()
	hud.set_prompt("")
	_clear_lock()
	hud.show_you_died()
	sfx.play("death", -5.0)
	_show_mouse()
	respawn_t = 2.6
	_save_game()

func _do_respawn() -> void:
	respawn_t = -1.0
	hud.hide_you_died()
	_place_at_bonfire(bonfire_zone)
	player.call("revive", player.global_position)
	_place_at_bonfire(bonfire_zone)
	_respawn_regulars()
	_update_objective(false)
	mode = "playing"
	player.active = true
	_capture_mouse()

func _respawn_regulars() -> void:
	var to_remove: Array = []
	for e in enemies:
		if e == null or not is_instance_valid(e):
			continue
		if bool(e.cfg.get("summoned", false)):
			to_remove.append(e)
			continue
		if bool(e.get("is_boss")):
			continue
		e.call("reset_for_respawn")
	for e in to_remove:
		enemies.erase(e)
		e.queue_free()
	_jester_spawned = false

# ------------------------------------------------------------------- bonfire
func _bonfire_info(bf: Dictionary) -> Dictionary:
	var titles := {
		"village": "Ember Village Bonfire",
		"cathedral_road": "Roadside Camp — Cathedral Road",
		"castle_road": "Castle Approach Camp",
	}
	var notes := {
		"village": "Rest, and be restored. The dead shall stir anew...",
		"cathedral_road": "A humble campfire against the dark. Rest, traveler.",
		"castle_road": "Ashes and old iron. Rest before the fog, Ashen One.",
	}
	var zone := str(bf.get("zone", "village"))
	var cost := _level_cost()
	return {
		"title": titles.get(zone, "BONFIRE"),
		"note": notes.get(zone, "Rest, and be restored."),
		"level": int(player.get("level", 1)),
		"souls": int(player.get("souls", 0)),
		"vit": int(player.get("vit", 10)),
		"str": int(player.get("str_stat", 10)),
		"end": int(player.get("end_stat", 10)),
		"estus": int(player.get("estus", 3)),
		"estus_max": int(player.get("estus_max", 3)),
		"cost_vit": cost, "cost_str": cost, "cost_end": cost,
	}

func _open_bonfire(bf: Dictionary) -> void:
	current_bonfire = bf
	mode = "bonfire"
	player.active = false
	bonfire_zone = str(bf.get("zone", bonfire_zone))
	hud.set_prompt("")
	hud.show_bonfire(_bonfire_info(bf))
	_show_mouse()
	sfx.play("bonfire", -12.0)

func _on_bonfire_rest() -> void:
	if mode != "bonfire":
		return
	var bf_pos: Vector3 = current_bonfire.get("pos", player.global_position)
	player.global_position = Vector3(bf_pos.x, WorldBuilder.terrain_height(bf_pos.x + 2.0, bf_pos.z + 2.0), bf_pos.z + 2.0)
	player.call("revive", player.global_position)
	_respawn_regulars()
	_jester_spawned = false
	sfx.play("bonfire", -8.0)
	_toast("Rested. The living world stirs anew... (enemies return)", 3.0)
	_save_game()
	hud.refresh_bonfire(_bonfire_info(current_bonfire))

func _on_level_up(stat: String) -> void:
	if mode != "bonfire":
		return
	var cost := _level_cost()
	var souls := int(player.get("souls", 0))
	if souls < cost:
		_toast("Not enough souls. Death is profitable; go earn some.", 2.5)
		return
	player.set("souls", souls - cost)
	player.call("apply_level_up", stat)
	player.set("level", int(player.get("level", 1)) + 1)
	sfx.play("victory", -10.0)
	_toast("Level up! Soul level %d." % int(player.get("level", 1)), 2.5)
	_save_game()
	hud.refresh_bonfire(_bonfire_info(current_bonfire))

func _leave_bonfire() -> void:
	if mode != "bonfire":
		return
	mode = "playing"
	player.active = true
	hud.hide_bonfire()
	_capture_mouse()
	_update_objective(false)

# ---------------------------------------------------------------- substitutes
func _on_new_game() -> void:
	DirAccess.remove_absolute(SAVE_PATH)
	_reset_world()
	_apply_visual_flags(true)
	hud.hide_title()
	hud.show_banner("EMBER VILLAGE", Color(0.99, 0.86, 0.52), "Thou art Ashen", 2.6)
	sfx.play("bonfire", -8.0)
	mode = "playing"
	player.active = true
	_capture_mouse()
	_place_at_bonfire("village")
	_save_game()
	_update_objective(true)

func _on_continue() -> void:
	if not _load_into_player():
		_on_new_game()
		return
	hud.hide_title()
	_apply_visual_flags(false)
	_place_at_bonfire(bonfire_zone)
	mode = "playing"
	player.active = true
	_capture_mouse()
	_toast("Welcome back, Ashen One.", 3.0)
	_update_objective(false)
	sfx.play("bonfire", -10.0)

func _reset_world() -> void:
	_respawn_regulars()
	_default_flags()
	bonfire_zone = "village"
	castle_open = false
	current_boss = null
	active_gate = {}
	arena_exit_t = -1.0
	respawn_t = -1.0
	dropped = {"amount": 0, "pos": Vector3.ZERO}
	for e in enemies:
		if is_instance_valid(e) and not bool(e.cfg.get("summoned", false)):
			e.call("reset_for_respawn")
			e.visible = true
	_clear_lock()
	player.set("level", 1)
	player.set("souls", 0)
	player.set("vit", 10)
	player.set("str_stat", 10)
	player.set("end_stat", 10)
	player.set("estus_max", 3)
	player.set("estus", 3)
	player.call("_recompute_stats")
	player.set("hp", float(player.get("max_hp")))
	player.set("stamina", float(player.get("max_stamina")))
	player.set("state", "move")
	if ward_node != null:
		ward_node.scale = Vector3.ONE
		ward_node.visible = true
	if portcullis != null:
		portcullis.position = portcullis_home
	for id in fog_nodes.keys():
		var n: Node3D = fog_nodes[id]
		n.scale = Vector3.ONE
		n.visible = true
	_place_souls_orb()
	for n in npcs:
		if str(n.get("npc_id")) == "prince":
			n.visible = false

func _apply_visual_flags(instant: bool) -> void:
	# ward
	if ward_node != null:
		if bool(flags.get("ward_open", false)):
			ward_node.visible = false
		else:
			ward_node.scale = Vector3.ONE
			ward_node.visible = true
	# castle
	castle_open = bool(flags.get("jesus_dead", false)) and bool(flags.get("bach_dead", false))
	if portcullis != null:
		portcullis.position = portcullis_home + Vector3(0, 7.5, 0) if castle_open else portcullis_home
	# defeated bosses: gone, fog lifted
	var boss_flags := {"jesus": "jesus_dead", "bach": "bach_dead", "omid": "omid_dead"}
	for bid in boss_flags.keys():
		if bool(flags.get(boss_flags[bid], false)):
			var b: Node3D = bosses.get(bid, null)
			if b != null:
				b.set("alive", false)
				b.set("state", "dead")
				b.visible = false
			var gate_id := {"jesus": "church", "bach": "cathedral", "omid": "castle"}[bid]
			var fn: Node3D = fog_nodes.get(gate_id, null)
			if fn != null:
				fn.visible = false
	# prince
	for n in npcs:
		if str(n.get("npc_id")) == "prince":
			n.visible = bool(flags.get("omid_dead", false))
	if instant:
		pass

# -------------------------------------------------------------------- dialog
func _dialogue_data(npc_id: String) -> Dictionary:
	match npc_id:
		"marigold":
			if not bool(flags.get("intro_done", false)):
				return {"speaker": "Elder Marigold", "pages": [
					"Ah — an Ashen one wakes in Ember Village. Welcome home, whoever you are.",
					"Omid Dana stole the Last Testament and caged Prince Reza in his castle, north-west across the broken hills.",
					"Two Seals guard his gate: Jesus keeps the Church of Dawn in the WEST... and Bach rattles the Cathedral of the Fugue in the EAST. Break both, and the portcullis rises.",
					"Moses waits by the western bridge. His mist-door seals the east road — speak with him first.",
					"Rest at bonfires to spend souls and grow stronger. And mind thy stamina, Ashen one. Death is merely tuition.",
				], "end": "intro"}
			return {"speaker": "Elder Marigold", "pages": [
				"The Seals, Ashen one. West for Jesus, east for Bach — once Moses parts his mist.",
				"And if a jester named Dio offers to throw stones... let him. It helps morale. Mostly his.",
			], "end": ""}
		"moses":
			if not bool(flags.get("ward_open", false)):
				return {"speaker": "Moses", "pages": [
					"Hold, traveler. I am Moses. Yes, THE Moses. The sea-splitting years have mellowed me.",
					"This mist-door? A ward of my own grumbling. The eastward road is closed to the unready — it keeps out tourists and reviewers alike.",
					"You seek Prince Reza? Then you seek the Cathedral of the Fugue, north-east, where Bach guards the second Seal. Very well — I shall part this mist as I once parted a sea.",
					"Go east. Mind the bridge. And if anyone asks: I was never here. (I was here.)",
				], "end": "moses"}
			return {"speaker": "Moses", "pages": [
				"The mist is parted. East is yours, Ashen one. Mind the wind on the bridge; it has opinions.",
			], "end": ""}
		"ali":
			if bool(flags.get("estus_shard_bought", false)):
				return {"speaker": "Ali Daei", "pages": [
					"The shard hums nicely in your flask, yes? One Estus, extra haunted. Come back when you have more souls — I accept them all, no questions asked.",
				], "end": ""}
			return {"speaker": "Ali Daei, Merchant", "pages": [
				"Ali Daei! Finest merchant this side of the rift. Balls, carpets, miracle tonics — and one (1) Estus Shard, slightly haunted.",
				"Five hundred souls, friend. The ghosts are included at no extra charge.",
			], "choices": ["Buy Estus Shard — 500 souls", "Maybe later"], "choice_action": "merchant"}
		"dio":
			if not bool(flags.get("dio_help", false)):
				return {"speaker": "Dio", "pages": [
					"Yo. Dio. No, I will NOT explain the memes. Listen — Jesus? First boss. Literally the FIRST. Comic timing.",
					"He heals, he sermons, he turns cheeks. Terrible boss design, honestly. BUT — stand with me in that arena and I'll pelt him with stones from the cheap seats.",
					"A stone-taking is a proud Dio tradition. You in?",
				], "end": "dio"}
			return {"speaker": "Dio", "pages": [
				"Stone fund is open, delivery pending. Aim for the halo — it adds +1 comedy.",
			], "end": ""}
		"navabi":
			if bool(flags.get("omid_dead", false)):
				return {"speaker": "Navabi", "pages": [
					"You did it. The cage is open and the usurper is... down. Go on — the Prince is waiting inside the castle.",
					"And hey: try not to die on the stairs. I laughed at Omid for years; laughing at you would ruin my streak.",
				], "end": ""}
			return {"speaker": "Navabi", "pages": [
				"Navabi. If you're here for the castle, you're late to my rescue party — Omid keeps the Prince caged beyond that fog.",
				"Break the Seals west and east, take the portcullis road, and do what I couldn't: end Omid. I'll be laughing at his jester from the sidelines either way.",
			], "end": ""}
		"prince":
			return {"speaker": "Prince Reza", "pages": [
				"You... you actually did it? Ashen One, I— thank you. A thousand shabby years in that cage, and you simply walked in.",
				"The Last Testament is yours now, by right of conquest and good manners. The world can mend itself — slowly, crookedly, but mend.",
				"Now go. Live loudly. And if Omid's jester Namjoo bothers you in the afterlife... tell him I said the joke was terrible.",
			], "end": "prince"}
	return {"speaker": "???", "pages": ["..."], "end": ""}

func _start_dialogue(npc: Node3D) -> void:
	var npc_id := str(npc.get("npc_id"))
	var data := _dialogue_data(npc_id)
	dlg_npc = npc
	dlg_pages = data.get("pages", [])
	dlg_idx = 0
	dlg_end = str(data.get("end", ""))
	dlg_choices = data.get("choices", [])
	dlg_choice_action = str(data.get("choice_action", ""))
	mode = "dialogue"
	player.active = false
	hud.set_prompt("")
	_show_mouse()
	if npc.has_method("greet"):
		npc.call("greet")
	_show_dialogue_page()

func _show_dialogue_page() -> void:
	if dlg_idx >= dlg_pages.size():
		_finish_dialogue()
		return
	var is_last := dlg_idx == dlg_pages.size() - 1
	var choices: Array = dlg_choices if is_last else []
	hud.show_dialogue(str(dlg_npc.get("display_name")), str(dlg_pages[dlg_idx]), choices)

func _advance_dialogue() -> void:
	if mode != "dialogue":
		return
	dlg_idx += 1
	_show_dialogue_page()

func _on_dialogue_choice(idx: int) -> void:
	if dlg_choice_action == "merchant":
		if idx == 0:
			if bool(flags.get("estus_shard_bought", false)):
				_toast("You already carry the shard, friend.", 2.5)
			elif int(player.get("souls", 0)) >= estus_shard_price:
				player.set("souls", int(player.get("souls", 0)) - estus_shard_price)
				player.set("estus_max", int(player.get("estus_max", 3)) + 1)
				player.set("estus", int(player.get("estus", 0)) + 1)
				flags["estus_shard_bought"] = true
				sfx.play("victory", -10.0)
				_toast("Estus Shard acquired! Estus ×%d. The ghosts wave hello." % int(player.get("estus_max", 3)), 4.0)
				_save_game()
			else:
				_toast("Not enough souls, friend. Ali accepts no IOUs.", 2.5)
		_finish_dialogue()
		return
	_finish_dialogue()

func _finish_dialogue() -> void:
	if mode != "dialogue":
		return
	hud.hide_dialogue()
	mode = "playing"
	player.active = true
	_capture_mouse()
	var action := dlg_end
	dlg_end = ""
	dlg_choices = []
	dlg_choice_action = ""
	match action:
		"intro":
			flags["intro_done"] = true
			_toast("Objective set: hear Moses at the western bridge.", 4.0)
			_update_objective(true)
			_save_game()
		"moses":
			flags["ward_open"] = true
			if ward_node != null:
				var tw := create_tween()
				tw.tween_property(ward_node, "scale", Vector3(1.0, 0.02, 1.0), 1.4)
				tw.tween_callback(func() -> void: ward_node.visible = false)
			sfx.play("bonfire", -6.0)
			_toast("Moses parts the mist! The east road — and the Cathedral — are open.", 5.0)
			_update_objective(true)
			_save_game()
		"dio":
			flags["dio_help"] = true
			_toast("Dio will lend moral support (stones) from the cheap seats outside the fog!", 4.5)
			_update_objective(true)
			_save_game()
		"prince":
			flags["prince_freed"] = true
			flags["game_won"] = true
			hud.show_banner("TESTAMENT RECLAIMED", Color(0.99, 0.86, 0.52), "Prince Reza is free · The world can mend", 4.5)
			sfx.play("victory", -4.0)
			_update_objective(true)
			_save_game()

# ------------------------------------------------------------------ objective
func _current_objective() -> String:
	if not bool(flags.get("intro_done", false)):
		return "Speak with Elder Marigold in Ember Village"
	if not bool(flags.get("ward_open", false)):
		return "Hear Moses at the western bridge"
	if not bool(flags.get("jesus_dead", false)) and not bool(flags.get("bach_dead", false)):
		return "Break a Seal — Church of Dawn (west) or Cathedral (north-east)"
	if not bool(flags.get("jesus_dead", false)) or not bool(flags.get("bach_dead", false)):
		return "One Seal broken — break the other"
	if not bool(flags.get("omid_dead", false)):
		return "The portcullis is risen — face Omid Dana in the castle"
	if not bool(flags.get("prince_freed", false)):
		return "Free Prince Reza inside the castle"
	return "The Testament is reclaimed · The world is yours"

func _update_objective(announce: bool) -> void:
	var t := _current_objective()
	hud.set_objective(t)
	if announce and t != last_objective and last_objective != "":
		_toast("New objective: " + t, 4.0)
	last_objective = t

# ------------------------------------------------------------------------ save
func _has_save() -> bool:
	return FileAccess.file_exists(SAVE_PATH)

func _save_game() -> void:
	var cf := ConfigFile.new()
	cf.set_value("player", "level", int(player.get("level", 1)))
	cf.set_value("player", "souls", int(player.get("souls", 0)))
	cf.set_value("player", "vit", int(player.get("vit", 10)))
	cf.set_value("player", "str", int(player.get("str_stat", 10)))
	cf.set_value("player", "end", int(player.get("end_stat", 10)))
	cf.set_value("player", "estus_max", int(player.get("estus_max", 3)))
	cf.set_value("player", "bonfire_zone", bonfire_zone)
	for key in flags.keys():
		cf.set_value("flags", key, bool(flags.get(key, false)))
	cf.set_value("world", "dropped_amount", int(dropped.get("amount", 0)))
	cf.set_value("world", "dropped_pos", dropped.get("pos", Vector3.ZERO))
	cf.save(SAVE_PATH)

func _load_into_player() -> bool:
	var cf := ConfigFile.new()
	if cf.load(SAVE_PATH) != OK:
		return false
	_default_flags()
	for key in flags.keys():
		flags[key] = bool(cf.get_value("flags", key, false))
	_reset_world_stats_only()
	player.set("level", int(cf.get_value("player", "level", 1)))
	player.set("souls", int(cf.get_value("player", "souls", 0)))
	player.set("vit", int(cf.get_value("player", "vit", 10)))
	player.set("str_stat", int(cf.get_value("player", "str", 10)))
	player.set("end_stat", int(cf.get_value("player", "end", 10)))
	player.set("estus_max", int(cf.get_value("player", "estus_max", 3)))
	player.set("estus", int(player.get("estus_max", 3)))
	bonfire_zone = str(cf.get_value("player", "bonfire_zone", "village"))
	dropped = {"amount": int(cf.get_value("world", "dropped_amount", 0)), "pos": cf.get_value("world", "dropped_pos", Vector3.ZERO)}
	player.call("_recompute_stats")
	player.set("hp", float(player.get("max_hp")))
	player.set("stamina", float(player.get("max_stamina")))
	player.set("state", "move")
	_place_souls_orb()
	return true

func _reset_world_stats_only() -> void:
	# enemies/bosses visuals get rebuilt by _apply_visual_flags + reset below
	for e in enemies:
		if is_instance_valid(e) and not bool(e.cfg.get("summoned", false)):
			e.call("reset_for_respawn")
			e.visible = true
	_clear_lock()
	current_boss = null
	active_gate = {}
	arena_exit_t = -1.0
	_jester_spawned = false
	if ward_node != null:
		ward_node.scale = Vector3.ONE
		ward_node.visible = true
	if portcullis != null:
		portcullis.position = portcullis_home
	for id in fog_nodes.keys():
		var n: Node3D = fog_nodes[id]
		n.scale = Vector3.ONE
		n.visible = true
	for n in npcs:
		if str(n.get("npc_id")) == "prince":
			n.visible = false
