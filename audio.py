"""Synthesized WAV sound effects (no audio assets)."""
import io
import math
import random
import struct
import wave

import pygame

RATE = 22050


def _wav(samples):
    buf = io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
    w.writeframes(frames)
    w.close()
    return buf.getvalue()


def _noise(dur, seed):
    rng = random.Random(seed)
    return [rng.uniform(-1, 1) for _ in range(int(RATE * dur))]


def _sweep(f0, f1, dur, wave="sine", amp=0.5):
    n = int(RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / RATE
        frac = i / max(1, n - 1)
        f = f0 + (f1 - f0) * frac
        phase += 2 * math.pi * f / RATE
        if wave == "sine":
            s = math.sin(phase)
        elif wave == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        else:  # saw
            s = (phase % (2 * math.pi)) / math.pi - 1.0
        env = math.sin(math.pi * min(1.0, frac * 1.15))
        out.append(s * env * amp)
        _ = t
    return out


def _chime(freqs, dur=1.0, step=0.09, amp=0.35):
    n = int(RATE * dur)
    out = [0.0] * n
    for idx, f in enumerate(freqs):
        start = int(idx * step * RATE)
        ln = int(RATE * 0.6)
        for i in range(ln):
            pos = start + i
            if pos >= n:
                break
            t = i / RATE
            env = math.exp(-t * 4.5)
            out[pos] += (math.sin(2 * math.pi * f * t) * 0.4 + math.sin(2 * math.pi * f * 2 * t) * 0.12) * env * amp / 0.35
    return [max(-1.0, min(1.0, s)) for s in out]


def _swing():
    src = _noise(0.22, 12345)
    out = []
    prev = 0.0
    for i, x in enumerate(src):
        prev = prev * 0.65 + x * 0.35
        t = i / len(src)
        env = math.exp(-t * 12) * math.sin(math.pi * t)
        out.append(prev * env * 0.8)
    return out


def _hit():
    n = int(RATE * 0.18)
    out = []
    noise = _noise(0.18, 777)
    for i in range(n):
        t = i / RATE
        frac = i / n
        f = 130 - 75 * frac
        thump = math.sin(2 * math.pi * f * t) * 0.85
        out.append((thump + noise[i] * 0.5) * math.exp(-t * 16))
    return out


def _roar():
    n = int(RATE * 0.9)
    out = []
    phase = 0.0
    prev = 0.0
    rng = random.Random(4242)
    for i in range(n):
        frac = i / n
        f = 58 + 34 * math.sin(math.pi * frac)
        phase += 2 * math.pi * f / RATE
        saw = (phase % (2 * math.pi)) / math.pi - 1.0
        prev = prev * 0.92 + rng.uniform(-1, 1) * 0.08
        env = math.sin(math.pi * frac) ** 0.7
        growl = 0.75 + 0.25 * math.sin(2 * math.pi * 13 * (i / RATE))
        out.append((saw * 0.5 + prev * 0.8) * env * growl)
    return out


def _smite():
    noise = _noise(0.3, 99)
    zap = _sweep(2400, 300, 0.28, "saw", 0.4)
    return [(noise[i] * 0.5 * math.exp(-i / RATE * 18) + zap[i]) for i in range(len(zap))]


def build_sounds():
    sounds = {}
    sounds["swing"] = pygame.mixer.Sound(buffer=_wav(_swing()))
    sounds["hit"] = pygame.mixer.Sound(buffer=_wav(_hit()))
    sounds["hurt"] = pygame.mixer.Sound(buffer=_wav(_sweep(180, 55, 0.28, "saw", 0.45)))
    sounds["roll"] = pygame.mixer.Sound(buffer=_wav(_swing()))
    sounds["bonfire"] = pygame.mixer.Sound(buffer=_wav(_chime([523.25, 659.25, 783.99, 1046.5], 1.0)))
    sounds["victory"] = pygame.mixer.Sound(buffer=_wav(_chime([392.0, 523.25, 659.25, 783.99, 1046.5], 1.5, 0.11)))
    sounds["death"] = pygame.mixer.Sound(buffer=_wav(_sweep(196, 38, 1.4, "sine", 0.5)))
    sounds["roar"] = pygame.mixer.Sound(buffer=_wav(_roar()))
    sounds["heal"] = pygame.mixer.Sound(buffer=_wav(_chime([659.25, 987.77], 0.6, 0.12)))
    sounds["lockon"] = pygame.mixer.Sound(buffer=_wav(_sweep(880, 660, 0.09, "square", 0.3)))
    sounds["smite"] = pygame.mixer.Sound(buffer=_wav(_smite()))
    sounds["projectile"] = pygame.mixer.Sound(buffer=_wav(_sweep(300, 900, 0.35, "sine", 0.35)))
    sounds["jump"] = pygame.mixer.Sound(buffer=_wav(_sweep(240, 420, 0.12, "sine", 0.18)))
    return sounds


class Sfx:
    def __init__(self):
        try:
            pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
        except Exception:
            pass
        pygame.mixer.set_num_channels(16)
        self.sounds = build_sounds()
        self.muted = False

    def play(self, name, vol=0.7):
        if self.muted or name not in self.sounds:
            return
        s = self.sounds[name]
        s.set_volume(max(0.0, min(1.0, vol)))
        s.play()

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted
