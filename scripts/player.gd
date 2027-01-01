extends Node3D
## Souls-like player controller (manual movement over the heightfield):
## sprint / dodge-roll with i-frames / light+heavy combos / block / guard-break /
## Estus flask / lock-on facing.

signal died
signal hit_landed
signal swing_started(kind: String)
signal blocked_hit
signal dodged_hit

const WorldBuilder = preload("res://scripts/world_builder.gd")

var level := 1
var souls := 0
var vit := 10
var str_stat := 10
var end_stat := 10

var hp := 520.0
var max_hp := 520.0
var stamina := 110.0
var max_stamina := 110.0
var estus_max := 3
var estus := 3

var state := "move"  # move | attack | roll | drink | hurt | dead
var cam_yaw := 0.0
var lock_target: Node3D = null
var enemies: Array = []
var active := true

var _stamina_delay := 0.0
var _exhausted := false
var _attack_kind := "light"
var _attack_t := 0.0
var _attack_dur := 0.0
var _attack_hit_done := true
var _combo := 0
var _roll_t := 0.0
var _roll_dir := Vector3.ZERO
var _drink_t := 0.0
var _hurt_t := 0.0
var _walk_phase := 0.0
var _prev_keys := {}
var _time := 0.0

var parts := {}  # root, tilt, leg_l, leg_r, arm_l, arm_r, head

func _ready() -> void:
	_build_mesh()
	_recompute_stats()
	hp = max_hp
	stamina = max_stamina

func _build_mesh() -> void:
	var built: Dictionary = WorldBuilder.make_person({
		"cloth": Color(0.32, 0.13, 0.16),
		"armor": Color(0.55, 0.58, 0.64),
		"helmet": true,
		"cape": true,
		"scale": 1.0,
	})
	parts = built
	add_child(built["root"])
	var sword: Node3D = WorldBuilder.make_sword(1.55)
	sword.position = Vector3(0, -0.82, 0.12)
	sword.rotation.x = -2.4
	built["arm_r"].add_child(sword)
	var shield: Node3D = WorldBuilder.make_shield(0.58)
	shield.position = Vector3(0.05, -0.62, 0.3)
	shield.rotation.x = 0.15
	built["arm_l"].add_child(shield)

func _recompute_stats() -> void:
	max_hp = 420.0 + float(vit) * 42.0
	max_stamina = 80.0 + float(end_stat) * 3.0
	hp = minf(hp, max_hp)
	stamina = minf(stamina, max_stamina)

func apply_level_up(stat: String) -> void:
	match stat:
		"vit":
			vit += 1
		"str":
			str_stat += 1
		"end":
			end_stat += 1
	var old_max := max_hp
	_recompute_stats()
	hp += max_hp - old_max  # heal by the gained amount

func light_damage() -> float:
	return 13.0 + float(str_stat) * 2.3

func heavy_damage() -> float:
	return light_damage() * 1.75

func facing_dir() -> Vector3:
	return Vector3(sin(rotation.y), 0, cos(rotation.y))

func is_invincible() -> bool:
	return state == "roll" and _roll_t > 0.42 - 0.34

func is_blocking() -> bool:
	if state != "move":
		return false
	return Input.is_mouse_button_pressed(MOUSE_BUTTON_MIDDLE) or Input.is_key_pressed(KEY_L)

func _spend_stamina(amount: float) -> bool:
	if stamina < amount:
		return false
	stamina -= amount
	_stamina_delay = 0.5
	if stamina <= 0.0:
		stamina = 0.0
		_exhausted = true
	return true

func _regen_stamina(dt: float) -> void:
	_stamina_delay -= dt
	if _stamina_delay > 0.0:
		return
	var rate := 30.0
	if _exhausted:
		rate = 16.0
		if stamina >= max_stamina * 0.3:
			_exhausted = false
	stamina = minf(max_stamina, stamina + rate * dt)

func _just_pressed(keycode: Key) -> bool:
	var now := Input.is_key_pressed(keycode)
	var was: bool = _prev_keys.get(keycode, false)
	_prev_keys[keycode] = now
	return now and not was

func _just_clicked(btn: MouseButton) -> bool:
	var now := Input.is_mouse_button_pressed(btn)
	var was: bool = _prev_keys.get(btn, false)
	_prev_keys[btn] = now
	return now and not was

func _physics_process(delta: float) -> void:
	_time += delta
	if state == "dead":
		return
	if not active:
		# swallow inputs so clicks on menus do not queue buffered attacks
		_just_pressed(KEY_SPACE)
		_just_pressed(KEY_J)
		_just_pressed(KEY_K)
		_just_pressed(KEY_R)
		_just_clicked(MOUSE_BUTTON_LEFT)
		_just_clicked(MOUSE_BUTTON_RIGHT)
		return
	_regen_stamina(delta)

	var fwd := Vector3(-sin(cam_yaw), 0, -cos(cam_yaw))
	var right := Vector3(cos(cam_yaw), 0, -sin(cam_yaw))
	var ix := 0.0
	var izf := 0.0
	if Input.is_key_pressed(KEY_W):
		izf += 1.0
	if Input.is_key_pressed(KEY_S):
		izf -= 1.0
	if Input.is_key_pressed(KEY_D):
		ix += 1.0
	if Input.is_key_pressed(KEY_A):
		ix -= 1.0
	var move_dir := (right * ix + fwd * izf)
	if move_dir.length() > 1.0:
		move_dir = move_dir.normalized()
	var moving := move_dir.length() > 0.05

	match state:
		"move":
			_state_move(delta, move_dir, moving)
		"attack":
			_state_attack(delta, move_dir)
		"roll":
			_state_roll(delta)
		"drink":
			_state_drink(delta)
		"hurt":
			_hurt_t -= delta
			if _hurt_t <= 0.0:
				state = "move"
	# face move direction or lock target
	if state != "dead":
		var want_face := rotation.y
		if lock_target != null and is_instance_valid(lock_target) and lock_target.get("alive") == true:
			var to_t: Vector3 = lock_target.global_position - global_position
			if to_t.length() > 0.1:
				want_face = atan2(to_t.x, to_t.z)
		elif moving:
			want_face = atan2(move_dir.x, move_dir.z)
		rotation.y = lerp_angle(rotation.y, want_face, minf(1.0, delta * 14.0))
	# snap to terrain + world bounds
	var p := global_position
	var d_center := Vector2(p.x, p.z + 5.0).length()
	if d_center > 135.0:
		var clamped := Vector2(p.x, p.z + 5.0).normalized() * 135.0
		p.x = clamped.x
		p.z = clamped.y - 5.0
	p.y = WorldBuilder.terrain_height(p.x, p.z)
	global_position = p
	_animate_body(delta, moving)

func _state_move(delta: float, move_dir: Vector3, moving: bool) -> void:
	var blocking := is_blocking()
	# --- actions ---
	if _edge_space() and stamina >= 18.0 and not _exhausted:
		_start_roll(move_dir)
		return
	if _edge_mouse(MOUSE_BUTTON_LEFT) and not blocking:
		_start_attack("light")
		return
	if _edge_mouse(MOUSE_BUTTON_RIGHT) and not blocking:
		_start_attack("heavy")
		return
	if Input.is_key_pressed(KEY_J):
		if _edge_key(KEY_J) and not blocking:
			_start_attack("light")
			return
	if Input.is_key_pressed(KEY_K):
		if _edge_key(KEY_K) and not blocking:
			_start_attack("heavy")
			return
	if _edge_key(KEY_R):
		_try_estus()
		return
	var speed := 6.4
	var sprinting := moving and Input.is_key_pressed(KEY_SHIFT) and stamina > 1.0 and not _exhausted and not blocking
	if sprinting:
		speed = 9.8
		if _spend_stamina(16.0 * delta):
			pass
	if blocking:
		speed *= 0.5
	if moving:
		global_position += move_dir * speed * delta

func _edge_space() -> bool:
	return _just_pressed(KEY_SPACE)

func _edge_key(k: Key) -> bool:
	return _just_pressed(k)

func _edge_mouse(b: MouseButton) -> bool:
	return _just_clicked(b)

func _start_roll(move_dir: Vector3) -> void:
	if not _spend_stamina(20.0):
		return
	state = "roll"
	_roll_t = 0.42
	if move_dir.length() > 0.05:
		_roll_dir = move_dir.normalized()
	else:
		_roll_dir = -facing_dir()
	rotation.y = atan2(_roll_dir.x, _roll_dir.z)
	emit_signal("swing_started", "roll")

func _state_roll(delta: float) -> void:
	_roll_t -= delta
	var frac := 1.0 - clampf(_roll_t / 0.42, 0.0, 1.0)
	parts["tilt"].rotation.x = -TAU * frac
	global_position += _roll_dir * 10.5 * delta * sin(PI * clampf(frac, 0.0, 1.0)) * 1.6
	if _roll_t <= 0.0:
		parts["tilt"].rotation.x = 0.0
		state = "move"

func _start_attack(kind: String) -> void:
	var cost := 14.0 if kind == "light" else 26.0
	if stamina < cost or _exhausted:
		return
	if not _spend_stamina(cost):
		return
	state = "attack"
	_attack_kind = kind
	_attack_hit_done = false
	if kind == "light":
		_attack_dur = 0.38
		_combo = (_combo + 1) % 3
	else:
		_attack_dur = 0.66
		_combo = 0
	_attack_t = _attack_dur
	emit_signal("swing_started", kind)

func _state_attack(delta: float, _move_dir: Vector3) -> void:
	_attack_t -= delta
	var elapsed := _attack_dur - _attack_t
	var frac := clampf(elapsed / _attack_dur, 0.0, 1.0)
	# arm animation shapes
	var arm_r: Node3D = parts["arm_r"]
	var arm_l: Node3D = parts["arm_l"]
	if _attack_kind == "light":
		if _combo == 0:  # overhead chop
			arm_r.rotation.x = lerpf(-2.5, 0.9, ease_out(frac))
			arm_r.rotation.z = -0.15
		elif _combo == 1:  # horizontal sweep
			arm_r.rotation.x = -1.5
			arm_r.rotation.z = lerpf(-1.2, 0.9, ease_out(frac))
		else:  # thrust
			arm_r.rotation.x = lerpf(-1.4, -1.65, frac)
			arm_r.rotation.z = 0.0
	else:
		if frac < 0.45:  # wind-up
			arm_r.rotation.x = lerpf(arm_r.rotation.x, -2.9, delta * 10.0)
		else:
			arm_r.rotation.x = lerpf(-2.9, 1.1, ease_out((frac - 0.45) / 0.55))
	arm_l.rotation.x = lerpf(arm_l.rotation.x, -0.5, delta * 8.0)
	# lunge forward during the swing
	var lunge := 3.2 if _attack_kind == "light" else 4.6
	if _combo == 2 and _attack_kind == "light":
		lunge = 6.5
	if frac < 0.45:
		global_position += facing_dir() * lunge * delta
	# hit moment
	var hit_at := 0.16 if _attack_kind == "light" else 0.32
	if not _attack_hit_done and elapsed >= hit_at:
		_attack_hit_done = true
		_apply_attack_hit()
	if _attack_t <= 0.0:
		state = "move"
		arm_r.rotation.z = 0.0

func ease_out(t: float) -> float:
	var c := clampf(t, 0.0, 1.0)
	return 1.0 - pow(1.0 - c, 3.0)

func _apply_attack_hit() -> void:
	var dmg := light_damage() if _attack_kind == "light" else heavy_damage()
	var poise_dmg := 20.0 if _attack_kind == "light" else 38.0
	var reach := 3.0 if _attack_kind == "light" else 3.4
	if _combo == 2 and _attack_kind == "light":
		reach = 3.8
	var fwd := facing_dir()
	var hit_any := false
	if lock_target != null and is_instance_valid(lock_target) and lock_target.get("alive") == true:
		var to_t: Vector3 = lock_target.global_position - global_position
		if to_t.length() <= reach + 0.6:
			if lock_target.has_method("take_damage"):
				lock_target.take_damage(dmg, poise_dmg, _attack_kind == "heavy", global_position)
				hit_any = true
	if not hit_any:
		for e in enemies:
			if e == null or not is_instance_valid(e):
				continue
			if e.get("alive") != true:
				continue
			var to_e: Vector3 = e.global_position - global_position
			to_e.y = 0.0
			var dist := to_e.length()
			if dist > reach:
				continue
			var dot := fwd.dot(to_e.normalized()) if dist > 0.01 else 1.0
			if dot < 0.25:
				continue
			if e.has_method("take_damage"):
				e.take_damage(dmg, poise_dmg, _attack_kind == "heavy", global_position)
				hit_any = true
	if hit_any:
		emit_signal("hit_landed")

func _try_estus() -> void:
	if estus <= 0:
		emit_signal("swing_started", "empty")
		return
	if hp >= max_hp:
		return
	state = "drink"
	_drink_t = 1.15
	estus -= 1

func _state_drink(delta: float) -> void:
	_drink_t -= delta
	var frac := 1.0 - clampf(_drink_t / 1.15, 0.0, 1.0)
	parts["arm_r"].rotation.x = lerpf(-0.4, -1.9, sin(frac * PI))
	if _drink_t <= 0.0:
		state = "move"
		var healed := max_hp * 0.45
		hp = minf(max_hp, hp + healed)
		emit_signal("swing_started", "heal")

func take_damage(amount: float, from_pos: Vector3, _poise_dmg: float = 0.0) -> Dictionary:
	if state == "dead":
		return {"dealt": 0.0}
	if is_invincible():
		emit_signal("dodged_hit")
		return {"dodged": true}
	var to_atk := (from_pos - global_position)
	to_atk.y = 0.0
	var facing_enemy := true
	if to_atk.length() > 0.01:
		facing_enemy = facing_dir().dot(to_atk.normalized()) > 0.0
	if is_blocking() and facing_enemy:
		var cost := amount * 1.35
		if stamina >= cost:
			_spend_stamina(cost)
			var chip := amount * 0.12
			hp -= chip
			emit_signal("blocked_hit")
			if hp <= 0.0:
				_die()
			return {"blocked": true, "dealt": chip}
		# guard break
		_exhausted = true
		stamina = 0.0
		state = "hurt"
		_hurt_t = 1.1
		hp -= amount * 0.7
		emit_signal("blocked_hit")
		if hp <= 0.0:
			_die()
		return {"guard_break": true, "dealt": amount * 0.7}
	hp -= amount
	emit_signal("swing_started", "hurt")
	# interrupt attacks (heavy swings get hyper-armor after wind-up)
	var hyper := state == "attack" and _attack_kind == "heavy" and _attack_t < _attack_dur * 0.55
	if not hyper and state != "roll":
		state = "hurt"
		_hurt_t = 0.45
	if hp <= 0.0:
		_die()
	return {"dealt": amount}

func _die() -> void:
	if state == "dead":
		return
	hp = 0.0
	state = "dead"
	var tw := create_tween()
	tw.tween_property(parts["tilt"], "rotation:x", -PI * 0.5, 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	emit_signal("died")

func revive(at_pos: Vector3) -> void:
	global_position = at_pos
	rotation = Vector3.ZERO
	parts["tilt"].rotation = Vector3.ZERO
	_recompute_stats()
	hp = max_hp
	stamina = max_stamina
	estus = estus_max
	state = "move"
	_exhausted = false

func _animate_body(delta: float, moving: bool) -> void:
	if state == "attack" or state == "drink" or state == "roll":
		return
	var arm_r: Node3D = parts["arm_r"]
	var arm_l: Node3D = parts["arm_l"]
	var leg_l: Node3D = parts["leg_l"]
	var leg_r: Node3D = parts["leg_r"]
	if moving:
		_walk_phase += delta * 11.0
		var swing := sin(_walk_phase) * 0.8
		leg_l.rotation.x = swing
		leg_r.rotation.x = -swing
		if is_blocking():
			arm_l.rotation.x = lerpf(arm_l.rotation.x, -1.15, delta * 14.0)
			arm_r.rotation.x = lerpf(arm_r.rotation.x, swing * 0.4, delta * 10.0)
		else:
			arm_l.rotation.x = lerpf(arm_l.rotation.x, -swing * 0.7, delta * 12.0)
			arm_r.rotation.x = lerpf(arm_r.rotation.x, swing * 0.7, delta * 12.0)
	else:
		leg_l.rotation.x = lerpf(leg_l.rotation.x, 0.0, delta * 10.0)
		leg_r.rotation.x = lerpf(leg_r.rotation.x, 0.0, delta * 10.0)
		var breathe := sin(_time * 1.8) * 0.05
		if is_blocking():
			arm_l.rotation.x = lerpf(arm_l.rotation.x, -1.15, delta * 14.0)
		else:
			arm_l.rotation.x = lerpf(arm_l.rotation.x, breathe, delta * 8.0)
		arm_r.rotation.x = lerpf(arm_r.rotation.x, -breathe, delta * 8.0)
		arm_r.rotation.z = lerpf(arm_r.rotation.z, 0.0, delta * 8.0)
