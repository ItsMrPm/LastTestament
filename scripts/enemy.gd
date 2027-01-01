extends Node3D
## Data-driven Souls-like enemy / boss AI.
## Configured from a Dictionary in main.gd:
##   name, hp, damage, speed, poise, souls, weapon (sword/spear/axe/staff),
##   scale, cloth, armor, helmet, hood, crown, halo, glow_eyes, cape,
##   dormant, boss, aggro, leash, cooldown,
##   attacks: [{name, windup, recover, dmg, reach, lunge, min_phase, weight}]
##   phase_fracs: [0.66, 0.33], phase_events: {"1": "summon_jester", "2": "enrage"}
##   ability: {type: "heal", cooldown, below (hp frac), amount (frac)}

signal died(enemy)
signal sound(sound_name: String)
signal phase_event(enemy, event_name: String)
signal ability_used(enemy, ability_name: String)

const WorldBuilder = preload("res://scripts/world_builder.gd")

var cfg: Dictionary = {}
var alive := true
var dormant := false
var is_boss := false
var display_name := ""
var max_hp := 100.0
var hp := 100.0
var base_damage := 15.0
var move_speed := 3.2
var max_poise := 30.0
var poise := 30.0
var souls_reward := 30
var aggro_range := 15.0
var leash_range := 30.0
var attack_cooldown_base := 1.2
var scale_f := 1.0
var spawn_pos := Vector3.ZERO
var spawn_yaw := 0.0
var state := "idle"  # dormant idle chase windup strike recover hurt staggered cast dead return
var player_ref: Node3D = null
var parts := {}
var phase_index := 0
var phase_fracs: Array = []
var phase_events: Dictionary = {}
var attacks: Array = []
var ability: Dictionary = {}

var _state_t := 0.0
var _cooldown := 0.0
var _walk_phase := 0.0
var _time := 0.0
var _poise_regen_delay := 0.0
var _current_attack: Dictionary = {}
var _ability_timer := 0.0
var _staggered := false
var _flash_mat: StandardMaterial3D = null
var _flash_tween: Tween = null
var _death_tween: Tween = null
var _lock_marker: MeshInstance3D = null
var _lunge_dir := Vector3.ZERO
var _lunge_speed := 0.0
var _chase_time := 0.0

func setup(cfg_in: Dictionary) -> void:
	cfg = cfg_in.duplicate(true)
	display_name = str(cfg.get("name", "Hollow"))
	max_hp = float(cfg.get("hp", 100.0))
	hp = max_hp
	base_damage = float(cfg.get("damage", 15.0))
	move_speed = float(cfg.get("speed", 3.2))
	max_poise = float(cfg.get("poise", 30.0))
	poise = max_poise
	souls_reward = int(cfg.get("souls", 30))
	aggro_range = float(cfg.get("aggro", 15.0))
	leash_range = float(cfg.get("leash", 30.0))
	attack_cooldown_base = float(cfg.get("cooldown", 1.2))
	scale_f = float(cfg.get("scale", 1.0))
	is_boss = bool(cfg.get("boss", false))
	dormant = bool(cfg.get("dormant", false))
	if dormant:
		state = "dormant"
	phase_fracs = cfg.get("phase_fracs", [])
	phase_events = cfg.get("phase_events", {})
	attacks = cfg.get("attacks", [{"name": "swing", "windup": 0.65, "recover": 0.8, "dmg": 1.0, "reach": 2.7, "lunge": 1.6, "min_phase": 0, "weight": 1}])
	ability = cfg.get("ability", {})
	_ability_timer = float(ability.get("cooldown", 18.0)) * 0.6
	var mesh_opts := {
		"cloth": cfg.get("cloth", Color(0.35, 0.3, 0.26)),
		"armor": cfg.get("armor", Color(0.45, 0.47, 0.52)),
		"skin": cfg.get("skin", Color(0.85, 0.68, 0.52)),
		"scale": scale_f,
		"helmet": bool(cfg.get("helmet", false)),
		"hood": bool(cfg.get("hood", false)),
		"crown": bool(cfg.get("crown", false)),
		"halo": bool(cfg.get("halo", false)),
		"glow_eyes": bool(cfg.get("glow_eyes", false)),
		"cape": bool(cfg.get("cape", false)),
	}
	parts = WorldBuilder.make_person(mesh_opts)
	add_child(parts["root"])
	_attach_weapon(str(cfg.get("weapon", "sword")))
	_find_flash_material()
	_build_lock_marker()

func _attach_weapon(kind: String) -> void:
	var arm_r: Node3D = parts["arm_r"]
	var w: Node3D = null
	match kind:
		"spear":
			w = WorldBuilder.make_spear()
			w.position = Vector3(0, -0.75, 0.1)
			w.rotation.x = -1.2
		"axe":
			w = WorldBuilder.make_axe()
			w.position = Vector3(0, -0.82, 0.12)
			w.rotation.x = -2.2
		"staff":
			w = WorldBuilder.make_staff()
			w.position = Vector3(0, -0.8, 0.12)
			w.rotation.x = -0.25
		_:
			w = WorldBuilder.make_sword(1.5)
			w.position = Vector3(0, -0.82, 0.12)
			w.rotation.x = -2.4
	arm_r.add_child(w)

func _find_flash_material() -> void:
	var body: Node3D = parts.get("body", null)
	if body == null:
		return
	for child in body.get_children():
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if mi.material_override is StandardMaterial3D:
				_flash_mat = (mi.material_override as StandardMaterial3D).duplicate() as StandardMaterial3D
				_flash_mat.emission_enabled = false
				_flash_mat.emission = Color(1.0, 0.3, 0.2)
				mi.material_override = _flash_mat
				break

func _build_lock_marker() -> void:
	_lock_marker = MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.11
	sm.height = 0.3
	sm.radial_segments = 6
	sm.rings = 4
	_lock_marker.mesh = sm
	_lock_marker.material_override = WorldBuilder.mat_emissive(Color(1.0, 0.85, 0.3), 2.2)
	_lock_marker.position = Vector3(0, 3.25 * scale_f, 0)
	_lock_marker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_lock_marker.visible = false
	add_child(_lock_marker)

func _ready() -> void:
	spawn_pos = global_position
	spawn_yaw = rotation.y

func set_locked(v: bool) -> void:
	if _lock_marker != null:
		_lock_marker.visible = v and alive

func hp_frac() -> float:
	if max_hp <= 0.0:
		return 0.0
	return clampf(hp / max_hp, 0.0, 1.0)

func facing_dir() -> Vector3:
	return Vector3(sin(rotation.y), 0, cos(rotation.y))

func _player() -> Node3D:
	if player_ref != null and is_instance_valid(player_ref):
		return player_ref
	var p := get_tree().get_first_node_in_group("player")
	if p != null:
		player_ref = p
	return p

func activate() -> void:
	if not dormant:
		return
	dormant = false
	state = "chase"
	_cooldown = 0.7
	_ability_timer = float(ability.get("cooldown", 18.0)) * 0.5
	emit_signal("sound", "roar")

func apply_enrage(speed_mult: float) -> void:
	move_speed *= speed_mult
	base_damage *= 1.15
	attack_cooldown_base = maxf(0.45, attack_cooldown_base * 0.78)

func reset_for_respawn() -> void:
	if _death_tween != null and _death_tween.is_valid():
		_death_tween.kill()
	if _flash_tween != null and _flash_tween.is_valid():
		_flash_tween.kill()
	alive = true
	hp = max_hp
	poise = max_poise
	phase_index = 0
	_staggered = false
	_cooldown = 0.0
	_poise_regen_reset()
	_current_attack = {}
	global_position = spawn_pos
	rotation = Vector3(0, spawn_yaw, 0)
	visible = true
	if parts.has("tilt"):
		parts["tilt"].rotation = Vector3.ZERO
		parts["arm_r"].rotation = Vector3.ZERO
		parts["arm_l"].rotation = Vector3.ZERO
		parts["leg_l"].rotation = Vector3.ZERO
		parts["leg_r"].rotation = Vector3.ZERO
	if _flash_mat != null:
		_flash_mat.emission_enabled = false
	if _lock_marker != null:
		_lock_marker.visible = false
	if is_boss:
		dormant = true
		state = "dormant"
	else:
		dormant = false
		state = "idle"
	move_speed = float(cfg.get("speed", 3.2))
	base_damage = float(cfg.get("damage", 15.0))
	attack_cooldown_base = float(cfg.get("cooldown", 1.2))
	_ability_timer = float(ability.get("cooldown", 18.0)) * 0.6

func _poise_regen_reset() -> void:
	_poise_regen_delay = 0.0

func take_damage(dmg: float, poise_dmg: float, heavy: bool, from_pos: Vector3) -> void:
	if not alive or dormant:
		return
	var mult := 1.3 if _staggered else 1.0
	hp -= dmg * mult
	_flash()
	_ability_timer = minf(_ability_timer + 1.0, float(ability.get("cooldown", 18.0)))
	if not is_boss:
		var away := global_position - from_pos
		away.y = 0.0
		if away.length() > 0.05:
			global_position += away.normalized() * (0.22 if heavy else 0.1)
	# phase progression
	var new_phase := 0
	for f in phase_fracs:
		if hp_frac() <= float(f):
			new_phase += 1
	if new_phase > phase_index:
		var old := phase_index
		phase_index = new_phase
		for i in range(old + 1, new_phase + 1):
			var ev := str(phase_events.get(str(i), ""))
			if ev != "":
				emit_signal("phase_event", self, ev)
			elif ev == "":
				emit_signal("sound", "roar")
	if hp <= 0.0:
		_die()
		return
	# poise
	_poise_regen_delay = 4.0
	var poise_mult := 0.5 if state == "cast" else 1.0
	poise -= poise_dmg * poise_mult
	if poise <= 0.0 and not _staggered:
		_start_stagger()
		return
	# small hits interrupt wind-ups of regular enemies
	if not is_boss and state == "windup" and poise_dmg >= 24.0:
		state = "hurt"
		_state_t = 0.3
		_cooldown = maxf(_cooldown, 0.5)

func _start_stagger() -> void:
	_staggered = true
	poise = max_poise * 0.55
	state = "staggered"
	_state_t = 2.8 if is_boss else 2.2
	emit_signal("sound", "hurt")
	if parts.has("tilt"):
		var tw := create_tween()
		tw.tween_property(parts["tilt"], "rotation:x", 0.55, 0.25)

func _flash() -> void:
	if _flash_mat == null:
		return
	if _flash_tween != null and _flash_tween.is_valid():
		_flash_tween.kill()
	_flash_mat.emission_enabled = true
	_flash_mat.emission_energy_multiplier = 1.8
	_flash_tween = create_tween()
	_flash_tween.tween_property(_flash_mat, "emission_energy_multiplier", 0.0, 0.18)
	_flash_tween.tween_callback(func() -> void: _flash_mat.emission_enabled = false)

func _die() -> void:
	alive = false
	state = "dead"
	if _lock_marker != null:
		_lock_marker.visible = false
	if parts.has("tilt"):
		_death_tween = create_tween()
		_death_tween.tween_property(parts["tilt"], "rotation:x", -PI * 0.5, 0.7).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	emit_signal("died", self)

func _physics_process(delta: float) -> void:
	_time += delta
	if not alive:
		return
	if _poise_regen_delay > 0.0:
		_poise_regen_delay -= delta
	elif not _staggered:
		poise = minf(max_poise, poise + max_poise * 0.2 * delta)
	_cooldown -= delta
	_ability_timer -= delta
	var p := _player()
	if dormant:
		_idle_anim(delta)
		return
	if p == null:
		return
	var to_p: Vector3 = p.global_position - global_position
	to_p.y = 0.0
	var dist := to_p.length()
	match state:
		"idle":
			_idle_anim(delta)
			if dist < aggro_range and p.get("state") != "dead":
				state = "chase"
				_chase_time = 0.0
		"chase":
			_chase_time += delta
			_face_toward(p.global_position, delta, 10.0)
			var dist_spawn := Vector2(global_position.x - spawn_pos.x, global_position.z - spawn_pos.z).length()
			if not is_boss and dist_spawn > leash_range:
				state = "return"
			elif dist > 1.7 * scale_f:
				_move_toward(p.global_position, move_speed, delta, true)
			else:
				_walk_anim(delta, false)
			if _try_start_attack(dist) :
				pass
			elif _try_start_ability(dist):
				pass
		"return":
			_move_toward(spawn_pos, move_speed * 0.8, delta, true)
			if Vector2(global_position.x - spawn_pos.x, global_position.z - spawn_pos.z).length() < 0.6:
				state = "idle"
				hp = max_hp
				poise = max_poise
		"windup":
			_state_t -= delta
			_face_toward(p.global_position, delta, 3.0)
			var w := float(_current_attack.get("windup", 0.6))
			var frac := 1.0 - clampf(_state_t / maxf(w, 0.01), 0.0, 1.0)
			if parts.has("arm_r"):
				parts["arm_r"].rotation.x = lerpf(_arm_rest_x(), -2.45, frac)
			if _state_t <= 0.0:
				_do_strike(p, dist)
		"strike":
			_state_t -= delta
			global_position += _lunge_dir * _lunge_speed * delta * maxf(_state_t, 0.0) * 6.0
			if _state_t <= 0.0:
				state = "recover"
				_state_t = float(_current_attack.get("recover", 0.8))
		"recover":
			_state_t -= delta
			if parts.has("arm_r"):
				parts["arm_r"].rotation.x = lerpf(parts["arm_r"].rotation.x, _arm_rest_x(), delta * 6.0)
			if _state_t <= 0.0:
				state = "chase"
				var cd := attack_cooldown_base * randf_range(0.85, 1.3)
				cd /= 1.0 + 0.25 * float(phase_index)
				_cooldown = cd
		"cast":
			_state_t -= delta
			_face_toward(p.global_position, delta, 6.0)
			if parts.has("arm_r"):
				parts["arm_r"].rotation.x = lerpf(parts["arm_r"].rotation.x, -2.7, delta * 8.0)
			if _state_t <= 0.0:
				_finish_cast()
		"hurt":
			_state_t -= delta
			if parts.has("tilt"):
				parts["tilt"].rotation.x = lerpf(parts["tilt"].rotation.x, 0.0, delta * 10.0)
			if _state_t <= 0.0:
				state = "chase"
		"staggered":
			_state_t -= delta
			if parts.has("arm_r"):
				parts["arm_r"].rotation.x = lerpf(parts["arm_r"].rotation.x, 0.5, delta * 5.0)
			if _state_t <= 0.0:
				_staggered = false
				state = "chase"
				if parts.has("tilt"):
					var tw := create_tween()
					tw.tween_property(parts["tilt"], "rotation:x", 0.0, 0.35)
	# keep marker spinning
	if _lock_marker != null and _lock_marker.visible:
		_lock_marker.rotation.y += delta * 3.0
	# terrain snap + bounds
	var gp := global_position
	var d_center := Vector2(gp.x, gp.z + 5.0).length()
	if d_center > 138.0:
		var clamped := Vector2(gp.x, gp.z + 5.0).normalized() * 138.0
		gp.x = clamped.x
		gp.z = clamped.y - 5.0
	gp.y = WorldBuilder.terrain_height(gp.x, gp.z)
	global_position = gp

func _arm_rest_x() -> float:
	return -0.15

func _available_attacks() -> Array:
	var out: Array = []
	for a in attacks:
		if int(a.get("min_phase", 0)) <= phase_index:
			out.append(a)
	return out

func _pick_attack(dist: float) -> Dictionary:
	var cands: Array = []
	for a in _available_attacks():
		var reach := float(a.get("reach", 2.7))
		var lunge := float(a.get("lunge", 1.6))
		if dist <= reach + lunge * 1.4 + 0.8:
			cands.append(a)
	if cands.is_empty():
		return {}
	var total := 0.0
	for a in cands:
		total += float(a.get("weight", 1))
	var roll := randf() * total
	for a in cands:
		roll -= float(a.get("weight", 1))
		if roll <= 0.0:
			return a
	return cands[0]

func _try_start_attack(dist: float) -> bool:
	if _cooldown > 0.0 or state != "chase":
		return false
	var atk := _pick_attack(dist)
	if atk.is_empty():
		return false
	_current_attack = atk
	state = "windup"
	_state_t = float(atk.get("windup", 0.65))
	emit_signal("sound", "swing")
	return true

func _try_start_ability(_dist: float) -> bool:
	if ability.is_empty() or state != "chase":
		return false
	if str(ability.get("type", "")) != "heal":
		return false
	if _ability_timer > 0.0:
		return false
	if hp_frac() > float(ability.get("below", 0.75)):
		return false
	state = "cast"
	_state_t = 1.3
	emit_signal("sound", "heal")
	return true

func _finish_cast() -> void:
	if str(ability.get("type", "")) == "heal":
		var amount := float(ability.get("amount", 0.28)) * max_hp
		hp = minf(max_hp, hp + amount)
		emit_signal("ability_used", self, "miracle")
	_ability_timer = float(ability.get("cooldown", 18.0))
	state = "recover"
	_state_t = 0.9

func _do_strike(p: Node3D, dist: float) -> void:
	state = "strike"
	_state_t = 0.22
	_lunge_dir = facing_dir()
	_lunge_speed = float(_current_attack.get("lunge", 1.6))
	if parts.has("arm_r"):
		var tw := create_tween()
		tw.tween_property(parts["arm_r"], "rotation:x", 0.85, 0.12)
	var reach := float(_current_attack.get("reach", 2.7)) * scale_f
	var dmg := base_damage * float(_current_attack.get("dmg", 1.0))
	var to_p: Vector3 = p.global_position - global_position
	to_p.y = 0.0
	var dot := facing_dir().dot(to_p.normalized()) if to_p.length() > 0.01 else 1.0
	if dist <= reach + 0.7 and dot > 0.15:
		if p.has_method("take_damage"):
			p.take_damage(dmg, base_damage * 0.45, global_position)
	emit_signal("sound", "swing")

func _face_toward(target: Vector3, delta: float, rate: float) -> void:
	var d: Vector3 = target - global_position
	d.y = 0.0
	if d.length() < 0.05:
		return
	var want := atan2(d.x, d.z)
	rotation.y = lerp_angle(rotation.y, want, minf(1.0, delta * rate))

func _move_toward(target: Vector3, speed: float, delta: float, animate: bool) -> void:
	var d: Vector3 = target - global_position
	d.y = 0.0
	if d.length() < 0.05:
		_walk_anim(delta, false)
		return
	global_position += d.normalized() * speed * delta
	if animate:
		_walk_anim(delta, true)

func _walk_anim(delta: float, moving: bool) -> void:
	if not parts.has("leg_l"):
		return
	if moving:
		_walk_phase += delta * 9.0
		var swing := sin(_walk_phase) * 0.75
		parts["leg_l"].rotation.x = swing
		parts["leg_r"].rotation.x = -swing
		if state == "chase":
			parts["arm_r"].rotation.x = lerpf(parts["arm_r"].rotation.x, swing * 0.5 - 0.2, delta * 8.0)
			parts["arm_l"].rotation.x = lerpf(parts["arm_l"].rotation.x, -swing * 0.5, delta * 8.0)
	else:
		parts["leg_l"].rotation.x = lerpf(parts["leg_l"].rotation.x, 0.0, delta * 10.0)
		parts["leg_r"].rotation.x = lerpf(parts["leg_r"].rotation.x, 0.0, delta * 10.0)

func _idle_anim(delta: float) -> void:
	if not parts.has("arm_r"):
		return
	var breathe := sin(_time * 1.6) * 0.06
	parts["arm_r"].rotation.x = lerpf(parts["arm_r"].rotation.x, _arm_rest_x() - breathe, delta * 4.0)
	parts["arm_l"].rotation.x = lerpf(parts["arm_l"].rotation.x, breathe, delta * 4.0)
	parts["leg_l"].rotation.x = lerpf(parts["leg_l"].rotation.x, 0.0, delta * 6.0)
	parts["leg_r"].rotation.x = lerpf(parts["leg_r"].rotation.x, 0.0, delta * 6.0)
