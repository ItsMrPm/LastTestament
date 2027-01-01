extends Node
## Tiny synthesized-WAV sound bank (no external audio assets).

var streams: Dictionary = {}
var players: Array[AudioStreamPlayer] = []
const MIX_RATE := 22050

func _ready() -> void:
	for i in range(8):
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	streams["swing"] = _make_swing()
	streams["hit"] = _make_hit()
	streams["hurt"] = _make_hurt()
	streams["bonfire"] = _make_chime([523.25, 659.25, 783.99, 1046.5], 0.9)
	streams["victory"] = _make_chime([392.0, 523.25, 659.25, 783.99, 1046.5], 1.4)
	streams["death"] = _make_sweep(196.0, 38.0, 1.3, "sine")
	streams["roar"] = _make_roar()
	streams["roll"] = _make_swing()
	streams["heal"] = _make_chime([659.25, 987.77], 0.5)
	streams["lockon"] = _make_sweep(880.0, 660.0, 0.09, "square")

func play(sound_name: String, volume_db: float = -6.0) -> void:
	if not streams.has(sound_name):
		return
	for p in players:
		if not p.playing:
			p.stream = streams[sound_name]
			p.volume_db = volume_db
			p.pitch_scale = randf_range(0.94, 1.07)
			p.play()
			return

func _to_wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in range(samples.size()):
		var v := int(clamp(samples[i], -1.0, 1.0) * 32767.0)
		data[i * 2] = v & 0xFF
		data[i * 2 + 1] = (v >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = MIX_RATE
	wav.stereo = false
	wav.data = data
	return wav

func _make_swing() -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 12345
	var n := int(MIX_RATE * 0.22)
	var samples := PackedFloat32Array()
	var prev := 0.0
	for i in range(n):
		var t := float(i) / float(MIX_RATE)
		var env := exp(-t * 14.0) * sin(PI * clamp(t / 0.22, 0.0, 1.0))
		var noise := rng.randf_range(-1.0, 1.0)
		prev = lerpf(prev, noise, 0.35)
		samples.append(prev * env * 0.7)
	return _to_wav(samples)

func _make_hit() -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 777
	var n := int(MIX_RATE * 0.2)
	var samples := PackedFloat32Array()
	for i in range(n):
		var t := float(i) / float(MIX_RATE)
		var env := exp(-t * 22.0)
		var thump := sin(TAU * lerpf(120.0, 55.0, t / 0.2) * t) * 0.8
		var noise := rng.randf_range(-1.0, 1.0) * 0.55
		samples.append((thump + noise) * env)
	return _to_wav(samples)

func _make_hurt() -> AudioStreamWAV:
	return _make_sweep(170.0, 55.0, 0.28, "saw")

func _make_sweep(f0: float, f1: float, dur: float, wave: String) -> AudioStreamWAV:
	var n := int(MIX_RATE * dur)
	var samples := PackedFloat32Array()
	var phase := 0.0
	for i in range(n):
		var t := float(i) / float(MIX_RATE)
		var frac := t / dur
		var freq := lerpf(f0, f1, frac)
		phase += TAU * freq / float(MIX_RATE)
		var s := 0.0
		match wave:
			"sine":
				s = sin(phase)
			"square":
				s = 1.0 if sin(phase) >= 0.0 else -1.0
			"saw":
				s = fmod(phase, TAU) / TAU * 2.0 - 1.0
		var env := sin(PI * clamp(frac, 0.0, 1.0))
		samples.append(s * env * 0.5)
	return _to_wav(samples)

func _make_chime(freqs: Array, dur: float) -> AudioStreamWAV:
	var n := int(MIX_RATE * dur)
	var samples := PackedFloat32Array()
	samples.resize(n)
	for idx in range(freqs.size()):
		var f := float(freqs[idx])
		var start := int(idx * 0.09 * MIX_RATE)
		var length := int(MIX_RATE * 0.55)
		for i in range(length):
			var pos := start + i
			if pos >= n:
				break
			var t := float(i) / float(MIX_RATE)
			var env := exp(-t * 4.5)
			samples[pos] += sin(TAU * f * t) * env * 0.4 + sin(TAU * f * 2.0 * t) * env * 0.12
	return _to_wav(samples)

func _make_roar() -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	var n := int(MIX_RATE * 0.85)
	var samples := PackedFloat32Array()
	var phase := 0.0
	var prev := 0.0
	for i in range(n):
		var t := float(i) / float(MIX_RATE)
		var frac := t / 0.85
		var env := sin(PI * clamp(frac, 0.0, 1.0))
		var g := lerpf(55.0, 90.0, frac) * (1.0 - absf(frac - 0.5))
		phase += TAU * g / float(MIX_RATE)
		var saw := fmod(phase, TAU) / TAU * 2.0 - 1.0
		prev = lerpf(prev, rng.randf_range(-1.0, 1.0), 0.08)
		samples.append((saw * 0.55 + prev * 0.7) * env)
	return _to_wav(samples)
