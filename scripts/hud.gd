extends CanvasLayer
## All 2D UI, built in code, Souls-style: title screen, HP/stamina/Estus,
## boss bar, banners (YOU DIED / GREAT ENEMY FELLED), dialogue box with
## choices, bonfire menu, pause and help overlays.

signal new_game_pressed
signal continue_pressed
signal bonfire_rest
signal bonfire_level_up(stat: String)
signal bonfire_leave
signal dialogue_choice(idx: int)
signal pause_resume
signal pause_quit_title

const GOLD := Color(0.85, 0.68, 0.30)
const GOLD_LIGHT := Color(0.99, 0.86, 0.52)
const PALE := Color(0.88, 0.86, 0.80)
const DIM := Color(0.62, 0.60, 0.55)
const HP_RED := Color(0.72, 0.10, 0.10)
const HP_GHOST := Color(0.48, 0.17, 0.14)
const ST_GREEN := Color(0.28, 0.64, 0.26)
const BOSS_RED := Color(0.78, 0.13, 0.22)
const PANEL_BG := Color(0.03, 0.03, 0.06, 0.90)

var _gameplay: Control
var _hp_bar: Dictionary
var _st_bar: Dictionary
var _boss_bar: Dictionary
var _boss_wrap: Control
var _boss_name: Label
var _estus_label: Label
var _souls_label: Label
var _prompt_label: Label
var _objective_label: Label
var _toast_label: Label
var _banner: Label
var _banner_sub: Label
var _death_label: Label
var _vignette: ColorRect
var _center_dot: ColorRect

var _title_root: Control
var _continue_btn: Button
var _dialogue_root: PanelContainer
var _dialogue_name: Label
var _dialogue_text: Label
var _dialogue_hint: Label
var _choice_row: HBoxContainer
var _choice_btns: Array = []
var _bonfire_root: Control
var _bonfire_title: Label
var _bonfire_note: Label
var _bonfire_stats: Label
var _btn_vit: Button
var _btn_str: Button
var _btn_end: Button
var _pause_root: Control
var _help_root: Control

var _hp_frac := 1.0
var _ghost_frac := 1.0
var _ghost_delay := 0.0
var _st_frac := 1.0
var _vignette_alpha := 0.0
var _toast_t := 0.0
var _banner_tween: Tween = null
var _time := 0.0

func _ready() -> void:
	layer = 10
	_gameplay = Control.new()
	_gameplay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_gameplay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_gameplay)
	_build_vignette()
	_build_bars()
	_build_boss_bar()
	_build_labels()
	_build_banner()
	_build_dialogue()
	_build_bonfire()
	_build_pause()
	_build_help()
	_build_title()

# ------------------------------------------------------------------ helpers
func _anchor(c: Control, l: float, t: float, r: float, b: float, ol: float, ot: float, orr: float, ob: float) -> void:
	c.anchor_left = l
	c.anchor_top = t
	c.anchor_right = r
	c.anchor_bottom = b
	c.offset_left = ol
	c.offset_top = ot
	c.offset_right = orr
	c.offset_bottom = ob

func _label(text: String, size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT, outline := 0) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = align
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if outline > 0:
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
		l.add_theme_constant_override("outline_size", outline)
	return l

func _style(bg: Color, border: Color, border_w := 1, radius := 4) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	return sb

func _button(text: String, font_size := 20) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(320, 44)
	b.add_theme_font_size_override("font_size", font_size)
	b.add_theme_color_override("font_color", PALE)
	b.add_theme_color_override("font_hover_color", GOLD_LIGHT)
	b.add_theme_color_override("font_pressed_color", GOLD_LIGHT)
	b.add_theme_color_override("font_disabled_color", Color(0.4, 0.4, 0.38))
	b.add_theme_stylebox_override("normal", _style(Color(0.05, 0.05, 0.09, 0.92), Color(0.5, 0.4, 0.2, 0.9)))
	b.add_theme_stylebox_override("hover", _style(Color(0.14, 0.11, 0.06, 0.95), GOLD))
	b.add_theme_stylebox_override("pressed", _style(Color(0.2, 0.15, 0.07, 0.95), GOLD_LIGHT))
	b.add_theme_stylebox_override("disabled", _style(Color(0.04, 0.04, 0.05, 0.85), Color(0.3, 0.28, 0.22, 0.8)))
	return b

func _panel(min_size: Vector2) -> PanelContainer:
	var p := PanelContainer.new()
	p.custom_minimum_size = min_size
	var sb := _style(PANEL_BG, Color(GOLD, 0.75), 1, 6)
	sb.border_width_top = 3
	p.add_theme_stylebox_override("panel", sb)
	return p

func _make_bar(w: float, h: float, color: Color, ghost_color: Color) -> Dictionary:
	var root := Control.new()
	root.custom_minimum_size = Vector2(w, h)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame := ColorRect.new()
	frame.color = Color(GOLD, 0.55)
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(frame)
	var bg := ColorRect.new()
	bg.color = Color(0.05, 0.05, 0.07, 0.9)
	_anchor(bg, 0, 0, 1, 1, 2, 2, -2, -2)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bg)
	var ghost := ColorRect.new()
	ghost.color = ghost_color
	_anchor(ghost, 0, 0, 1, 1, 2, 2, -2, -2)
	ghost.pivot_offset = Vector2(2, 0)
	ghost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(ghost)
	var fg := ColorRect.new()
	fg.color = color
	_anchor(fg, 0, 0, 1, 1, 2, 2, -2, -2)
	fg.pivot_offset = Vector2(2, 0)
	fg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(fg)
	return {"root": root, "fg": fg, "ghost": ghost, "bg": bg}

# ------------------------------------------------------------------ builders
func _build_vignette() -> void:
	_vignette = ColorRect.new()
	_vignette.color = Color(0.55, 0.03, 0.01, 0.0)
	_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_gameplay.add_child(_vignette)
	_center_dot = ColorRect.new()
	_center_dot.color = Color(1, 1, 1, 0.5)
	_anchor(_center_dot, 0.5, 0.5, 0.5, 0.5, -2, -2, 3, 3)
	_center_dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_gameplay.add_child(_center_dot)

func _build_bars() -> void:
	var holder := VBoxContainer.new()
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_anchor(holder, 0, 0, 0, 0, 26, 22, 396, 120)
	holder.add_theme_constant_override("separation", 5)
	_gameplay.add_child(holder)
	_hp_bar = _make_bar(370, 18, HP_RED, HP_GHOST)
	holder.add_child(_hp_bar["root"])
	_st_bar = _make_bar(370, 11, ST_GREEN, ST_GREEN)
	(_st_bar["ghost"] as ColorRect).visible = false
	holder.add_child(_st_bar["root"])
	_estus_label = _label("ESTUS  ×3", 18, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_LEFT, 6)
	holder.add_child(_estus_label)

func _build_boss_bar() -> void:
	_boss_wrap = Control.new()
	_boss_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_anchor(_boss_wrap, 0.5, 1, 0.5, 1, -340, -104, 340, -30)
	_gameplay.add_child(_boss_wrap)
	_boss_name = _label("BOSS", 20, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 6)
	_anchor(_boss_name, 0, 0, 1, 0, 0, -30, 0, 0)
	_boss_wrap.add_child(_boss_name)
	_boss_bar = _make_bar(680, 16, BOSS_RED, BOSS_RED)
	(_boss_bar["ghost"] as ColorRect).visible = false
	var bb: Control = _boss_bar["root"]
	_anchor(bb, 0.5, 1, 0.5, 1, -340, -18, 340, -2)
	_boss_wrap.add_child(bb)
	_boss_wrap.visible = false

func _build_labels() -> void:
	_objective_label = _label("", 17, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 6)
	_anchor(_objective_label, 0.5, 0, 0.5, 0, -460, 12, 460, 40)
	_gameplay.add_child(_objective_label)
	_souls_label = _label("SOULS 0", 24, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_RIGHT, 6)
	_anchor(_souls_label, 1, 1, 1, 1, -290, -58, -26, -22)
	_gameplay.add_child(_souls_label)
	_toast_label = _label("", 18, PALE, HORIZONTAL_ALIGNMENT_RIGHT, 6)
	_toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_anchor(_toast_label, 1, 1, 1, 1, -480, -120, -26, -66)
	_gameplay.add_child(_toast_label)
	_prompt_label = _label("", 20, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 8)
	_anchor(_prompt_label, 0.5, 1, 0.5, 1, -320, -160, 320, -126)
	_gameplay.add_child(_prompt_label)

func _build_banner() -> void:
	_banner = _label("", 58, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 10)
	_anchor(_banner, 0.5, 0.5, 0.5, 0.5, -640, -96, 640, -16)
	_banner.modulate.a = 0.0
	_gameplay.add_child(_banner)
	_banner_sub = _label("", 21, PALE, HORIZONTAL_ALIGNMENT_CENTER, 6)
	_anchor(_banner_sub, 0.5, 0.5, 0.5, 0.5, -640, -14, 640, 22)
	_banner_sub.modulate.a = 0.0
	_gameplay.add_child(_banner_sub)
	_death_label = _label("Y O U   D I E D", 104, Color(0.75, 0.06, 0.04), HORIZONTAL_ALIGNMENT_CENTER, 12)
	_anchor(_death_label, 0.5, 0.5, 0.5, 0.5, -640, -70, 640, 70)
	_death_label.modulate.a = 0.0
	_gameplay.add_child(_death_label)

func _build_dialogue() -> void:
	_dialogue_root = _panel(Vector2(900, 170))
	_anchor(_dialogue_root, 0, 1, 1, 1, 80, -204, -80, -26)
	add_child(_dialogue_root)
	var vb := VBoxContainer.new()
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_theme_constant_override("separation", 6)
	_dialogue_root.add_child(vb)
	_dialogue_name = _label("???", 21, GOLD_LIGHT)
	vb.add_child(_dialogue_name)
	_dialogue_text = _label("", 20, PALE)
	_dialogue_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dialogue_text.custom_minimum_size = Vector2(860, 78)
	vb.add_child(_dialogue_text)
	_choice_row = HBoxContainer.new()
	_choice_row.add_theme_constant_override("separation", 12)
	vb.add_child(_choice_row)
	for i in range(2):
		var b := _button("", 18)
		b.custom_minimum_size = Vector2(380, 40)
		b.visible = false
		var idx := i
		b.pressed.connect(func() -> void: emit_signal("dialogue_choice", idx))
		_choice_row.add_child(b)
		_choice_btns.append(b)
	_dialogue_hint = _label("[E]  Continue", 15, DIM, HORIZONTAL_ALIGNMENT_RIGHT)
	vb.add_child(_dialogue_hint)
	_dialogue_root.visible = false

func _build_bonfire() -> void:
	_bonfire_root = Control.new()
	_bonfire_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bonfire_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_bonfire_root)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bonfire_root.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bonfire_root.add_child(center)
	var panel := _panel(Vector2(560, 470))
	center.add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	panel.add_child(vb)
	_bonfire_title = _label("BONFIRE", 30, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 4)
	vb.add_child(_bonfire_title)
	_bonfire_note = _label("Rest, and be restored. The dead shall stir anew...", 16, DIM, HORIZONTAL_ALIGNMENT_CENTER)
	vb.add_child(_bonfire_note)
	_bonfire_stats = _label("", 19, PALE, HORIZONTAL_ALIGNMENT_CENTER)
	vb.add_child(_bonfire_stats)
	var rest_btn := _button("REST AT BONFIRE", 22)
	rest_btn.pressed.connect(func() -> void: emit_signal("bonfire_rest"))
	vb.add_child(rest_btn)
	_btn_vit = _button("Vitality", 20)
	_btn_vit.pressed.connect(func() -> void: emit_signal("bonfire_level_up", "vit"))
	vb.add_child(_btn_vit)
	_btn_str = _button("Strength", 20)
	_btn_str.pressed.connect(func() -> void: emit_signal("bonfire_level_up", "str"))
	vb.add_child(_btn_str)
	_btn_end = _button("Endurance", 20)
	_btn_end.pressed.connect(func() -> void: emit_signal("bonfire_level_up", "end"))
	vb.add_child(_btn_end)
	var leave_btn := _button("LEAVE  [Esc]", 20)
	leave_btn.pressed.connect(func() -> void: emit_signal("bonfire_leave"))
	vb.add_child(leave_btn)
	_bonfire_root.visible = false

func _build_pause() -> void:
	_pause_root = Control.new()
	_pause_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_pause_root)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pause_root.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pause_root.add_child(center)
	var panel := _panel(Vector2(420, 330))
	center.add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	panel.add_child(vb)
	vb.add_child(_label("PAUSED", 32, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 4))
	var resume_btn := _button("RESUME", 22)
	resume_btn.pressed.connect(func() -> void: emit_signal("pause_resume"))
	vb.add_child(resume_btn)
	var help_btn := _button("HOW TO PLAY", 22)
	help_btn.pressed.connect(func() -> void: show_help(true))
	vb.add_child(help_btn)
	var quit_btn := _button("SAVE & QUIT TO TITLE", 20)
	quit_btn.pressed.connect(func() -> void: emit_signal("pause_quit_title"))
	vb.add_child(quit_btn)
	_pause_root.visible = false

func _build_help() -> void:
	_help_root = Control.new()
	_help_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_help_root)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_help_root.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_help_root.add_child(center)
	var panel := _panel(Vector2(680, 520))
	center.add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	panel.add_child(vb)
	vb.add_child(_label("HOW TO PLAY", 28, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 4))
	var body := _label("Move — WASD\nCamera — Mouse (click the game to capture)\nLight attack — Left Mouse / J\nHeavy attack — Right Mouse / K\nBlock — Hold Middle Mouse / L  (costs stamina!)\nDodge roll — Space  (invincible mid-roll)\nSprint — Hold Shift\nDrink Estus — R\nLock-on — Tab\nInteract / Rest / Talk — E\nHelp — H      Pause — Esc\n\nDeath drops your souls where you fell.\nRest at bonfires to level up and to save.\nBreak the two Seals to open Omid's castle.", 19, PALE)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vb.add_child(body)
	var close_btn := _button("CLOSE  [H / Esc]", 20)
	close_btn.pressed.connect(func() -> void: show_help(false))
	vb.add_child(close_btn)
	_help_root.visible = false

func _build_title() -> void:
	_title_root = Control.new()
	_title_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_title_root)
	var dim := ColorRect.new()
	dim.color = Color(0.015, 0.01, 0.04, 0.62)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title_root.add_child(dim)
	var vb := VBoxContainer.new()
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_theme_constant_override("separation", 14)
	_anchor(vb, 0.5, 0.5, 0.5, 0.5, -420, -300, 420, 300)
	_title_root.add_child(vb)
	var title := _label("THE LAST TESTAMENT", 76, GOLD_LIGHT, HORIZONTAL_ALIGNMENT_CENTER, 12)
	vb.add_child(title)
	vb.add_child(_label("Thou art Ashen. The Testament is broken.\nGo — and mend it by sword.", 20, PALE, HORIZONTAL_ALIGNMENT_CENTER, 6))
	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(1, 26)
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(spacer)
	var new_btn := _button("NEW GAME", 26)
	new_btn.custom_minimum_size = Vector2(380, 54)
	new_btn.pressed.connect(func() -> void: emit_signal("new_game_pressed"))
	vb.add_child(new_btn)
	_continue_btn = _button("CONTINUE", 26)
	_continue_btn.custom_minimum_size = Vector2(380, 54)
	_continue_btn.pressed.connect(func() -> void: emit_signal("continue_pressed"))
	vb.add_child(_continue_btn)
	var help_btn := _button("HOW TO PLAY", 22)
	help_btn.custom_minimum_size = Vector2(380, 48)
	help_btn.pressed.connect(func() -> void: show_help(true))
	vb.add_child(help_btn)
	var foot := _label("WASD move · Mouse camera · LMB/RMB attacks · Space roll · R Estus · Tab lock-on", 15, DIM, HORIZONTAL_ALIGNMENT_CENTER, 4)
	_anchor(foot, 0.5, 1, 0.5, 1, -500, -40, 500, -12)
	_title_root.add_child(foot)
	_title_root.visible = false

# ------------------------------------------------------------------ public API
func show_title(has_save: bool) -> void:
	_title_root.visible = true
	_gameplay.visible = false
	_continue_btn.disabled = not has_save

func hide_title() -> void:
	_title_root.visible = false
	_gameplay.visible = true

func set_hud_visible(v: bool) -> void:
	_gameplay.visible = v

func set_player_bars(hp_frac: float, st_frac: float, estus: int, estus_max: int) -> void:
	var old := _hp_frac
	_hp_frac = clampf(hp_frac, 0.0, 1.0)
	if _hp_frac < old - 0.001:
		_ghost_delay = 0.55
	_st_frac = clampf(st_frac, 0.0, 1.0)
	_estus_label.text = "ESTUS  ×%d/%d  [R]" % [estus, estus_max]

func set_souls(n: int) -> void:
	_souls_label.text = "SOULS  %d" % n

func show_boss(boss_name: String, frac: float) -> void:
	_boss_wrap.visible = true
	_boss_name.text = boss_name.to_upper()
	var fg: ColorRect = _boss_bar["fg"]
	fg.scale.x = clampf(frac, 0.0, 1.0)

func hide_boss() -> void:
	_boss_wrap.visible = false

func set_prompt(text: String) -> void:
	_prompt_label.text = text

func set_objective(text: String) -> void:
	_objective_label.text = text

func show_toast(text: String, dur := 4.0) -> void:
	_toast_label.text = text
	_toast_label.modulate.a = 1.0
	_toast_t = dur

func flash_damage() -> void:
	_vignette_alpha = 0.38

func show_banner(text: String, color: Color, subtitle := "", dur := 2.8) -> void:
	if _banner_tween != null and _banner_tween.is_valid():
		_banner_tween.kill()
	_banner.text = text
	_banner.add_theme_color_override("font_color", color)
	_banner_sub.text = subtitle
	_banner.modulate.a = 0.0
	_banner_sub.modulate.a = 0.0
	_banner_tween = create_tween()
	_banner_tween.tween_property(_banner, "modulate:a", 1.0, 0.3)
	_banner_tween.parallel().tween_property(_banner_sub, "modulate:a", 1.0, 0.4)
	_banner_tween.tween_interval(dur)
	_banner_tween.tween_property(_banner, "modulate:a", 0.0, 0.9)
	_banner_tween.parallel().tween_property(_banner_sub, "modulate:a", 0.0, 0.9)

func show_you_died() -> void:
	var tw := create_tween()
	_death_label.modulate.a = 0.0
	tw.tween_property(_death_label, "modulate:a", 1.0, 1.6).set_trans(Tween.TRANS_SINE)

func hide_you_died() -> void:
	var tw := create_tween()
	tw.tween_property(_death_label, "modulate:a", 0.0, 0.4)

func show_dialogue(speaker: String, text: String, choices: Array = []) -> void:
	_dialogue_root.visible = true
	_dialogue_name.text = speaker
	_dialogue_text.text = text
	var has_choices := choices.size() >= 2
	_dialogue_hint.visible = not has_choices
	for i in range(_choice_btns.size()):
		var b: Button = _choice_btns[i]
		if has_choices and i < choices.size():
			b.text = str(choices[i])
			b.visible = true
		else:
			b.visible = false

func hide_dialogue() -> void:
	_dialogue_root.visible = false

func show_bonfire(info: Dictionary) -> void:
	_bonfire_root.visible = true
	refresh_bonfire(info)

func refresh_bonfire(info: Dictionary) -> void:
	_bonfire_title.text = str(info.get("title", "BONFIRE")).to_upper()
	_bonfire_note.text = str(info.get("note", ""))
	var souls := int(info.get("souls", 0))
	_bonfire_stats.text = "Level %d    ·    Souls %d\nVIT %d   STR %d   END %d   ·   Estus ×%d/%d" % [
		int(info.get("level", 1)), souls,
		int(info.get("vit", 10)), int(info.get("str", 10)), int(info.get("end", 10)),
		int(info.get("estus", 3)), int(info.get("estus_max", 3))]
	_set_level_btn(_btn_vit, "Vitality", int(info.get("vit", 10)), int(info.get("cost_vit", 0)), souls)
	_set_level_btn(_btn_str, "Strength", int(info.get("str", 10)), int(info.get("cost_str", 0)), souls)
	_set_level_btn(_btn_end, "Endurance", int(info.get("end", 10)), int(info.get("cost_end", 0)), souls)

func _set_level_btn(b: Button, label_text: String, value: int, cost: int, souls: int) -> void:
	b.text = "%s  %d   →   %d        (%d souls)" % [label_text, value, value + 1, cost]
	b.disabled = souls < cost

func hide_bonfire() -> void:
	_bonfire_root.visible = false

func show_pause(v: bool) -> void:
	_pause_root.visible = v

func is_pause_visible() -> bool:
	return _pause_root.visible

func show_help(v: bool) -> void:
	_help_root.visible = v

func is_help_visible() -> bool:
	return _help_root.visible

func set_center_dot_visible(v: bool) -> void:
	_center_dot.visible = v

func _process(delta: float) -> void:
	_time += delta
	if not _gameplay.visible:
		return
	# stamina + hp
	(_st_bar["fg"] as ColorRect).scale.x = _st_frac
	(_hp_bar["fg"] as ColorRect).scale.x = _hp_frac
	if _ghost_delay > 0.0:
		_ghost_delay -= delta
	elif _ghost_frac > _hp_frac:
		_ghost_frac = maxf(_hp_frac, _ghost_frac - delta * 0.22)
	elif _ghost_frac < _hp_frac:
		_ghost_frac = _hp_frac
	(_hp_bar["ghost"] as ColorRect).scale.x = _ghost_frac
	# damage vignette + low-hp pulse
	if _vignette_alpha > 0.0:
		_vignette_alpha = maxf(0.0, _vignette_alpha - delta * 0.55)
	var low := 0.0
	if _hp_frac > 0.0 and _hp_frac < 0.25:
		low = 0.10 + 0.07 * sin(_time * 4.0)
	_vignette.color.a = maxf(_vignette_alpha, low)
	# toast fade
	if _toast_t > 0.0:
		_toast_t -= delta
		if _toast_t < 0.6:
			_toast_label.modulate.a = clampf(_toast_t / 0.6, 0.0, 1.0)
