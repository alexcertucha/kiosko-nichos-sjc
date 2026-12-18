"""Pista original para el reel de Allegro (libre de derechos, generada desde cero).
120 BPM -> 1 tiempo = 0.5 s = 15 fotogramas a 30 fps. Compás = 2 s.
music3: igual que music2, pero REEL_STRETCH estira todo (posiciones y duración de las notas) para un reel
más lento. Ej.: REEL_DUR=26 REEL_STRETCH=1.153846 da 30 s a 104 BPM. Los golpes y efectos no se estiran.
Genera: music.wav (solo música), sfx.wav (solo efectos), ambos estéreo 48 kHz.
"""
import numpy as np
from scipy.signal import butter, sosfilt
import json, sys, wave

SR = 48000
DUR = float(__import__('os').environ.get('REEL_DUR', '24'))
STRETCH = float(__import__('os').environ.get('REEL_STRETCH', '1.0'))
N = int(SR * DUR * STRETCH)
BPM = 120
BEAT = 60 / BPM
rng = np.random.default_rng(7)


def t_arr(d):
    return np.arange(int(SR * d)) / SR


def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


class Bus:
    def __init__(self):
        self.L = np.zeros(N + SR * 3)
        self.R = np.zeros(N + SR * 3)

    def add(self, sig, at, gain=1.0, pan=0.0):
        i = int(at * STRETCH * SR)
        if i < 0:
            sig = sig[-i:]
            i = 0
        n = len(sig)
        gl = gain * np.cos((pan + 1) * np.pi / 4)
        gr = gain * np.sin((pan + 1) * np.pi / 4)
        self.L[i:i + n] += sig * gl
        self.R[i:i + n] += sig * gr

    def arr(self):
        return np.stack([self.L[:N], self.R[:N]], 1)


# ---------------- instrumentos ----------------
def kick():
    t = t_arr(0.45)
    f = 48 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 7.5)
    click = hp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 300) * 0.35
    return np.tanh((s + click) * 1.6) * 0.9


def clap():
    t = t_arr(0.35)
    n = rng.standard_normal(len(t))
    env = np.zeros_like(t)
    for d in (0.0, 0.011, 0.022):
        m = t >= d
        env[m] += np.exp(-(t[m] - d) * (90 if d < 0.02 else 18))
    s = bp(n, 900, 3200) * env
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40) * 0.3
    return (s * 0.8 + body) * 0.8


def hat(open_=False):
    d = 0.22 if open_ else 0.06
    t = t_arr(d)
    s = hp(rng.standard_normal(len(t)), 7500) * np.exp(-t * (14 if open_ else 70))
    return s * (0.35 if open_ else 0.28)


def shaker():
    t = t_arr(0.09)
    env = np.minimum(t / 0.02, 1) * np.exp(-t * 40)
    return bp(rng.standard_normal(len(t)), 5000, 11000) * env * 0.18


def bass_note(n, d):
    t = t_arr(d)
    f = midi(n)
    ph = 2 * np.pi * f * t
    sq = np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.6
    sub = np.sin(ph) * 0.8
    env = np.minimum(t / 0.004, 1) * np.exp(-t * 5.5)
    rel = np.minimum((d - t) / 0.01, 1)
    return (lp(sq, 900) * 0.55 + sub * 0.6) * env * rel


def bell(n, d=0.9, bright=1.0):
    t = t_arr(d)
    f = midi(n)
    idx = 2.2 * bright * np.exp(-t * 9)
    mod = np.sin(2 * np.pi * f * 3.5 * t) * idx
    car = np.sin(2 * np.pi * f * t + mod)
    oct_ = np.sin(2 * np.pi * f * 2 * t) * 0.18 * np.exp(-t * 10)
    env = np.minimum(t / 0.002, 1) * np.exp(-t * 4.2)
    return (car + oct_) * env * 0.5


def saw(f, t, detune=(0.0,)):
    out = np.zeros_like(t)
    for dt in detune:
        ff = f * (1 + dt)
        out += 2 * ((t * ff + rng.random()) % 1) - 1
    return out / len(detune)


def pluck_chord(notes, d=0.32):
    t = t_arr(d)
    s = sum(saw(midi(n), t, (-0.006, 0.0, 0.007)) for n in notes) / len(notes)
    env = np.minimum(t / 0.003, 1) * np.exp(-t * 11)
    return lp(s, 2600) * env * 0.55


def pad_chord(notes, d):
    t = t_arr(d)
    s = sum(saw(midi(n), t, (-0.01, -0.003, 0.004, 0.011)) for n in notes) / len(notes)
    env = np.minimum(t / 0.25, 1) * np.minimum((d - t) / 0.2, 1)
    return lp(s, 1500) * env * 0.22


def noise_riser(d):
    t = t_arr(d)
    n = rng.standard_normal(len(t))
    out = np.zeros_like(t)
    seg = 12
    L = len(t) // seg
    for i in range(seg):
        lo = 300 + 6000 * (i / seg) ** 2
        chunk = bp(n, lo, min(lo * 2.5, 20000), 2)[i * L:(i + 1) * L]
        out[i * L:(i + 1) * L] = chunk
    env = (t / d) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(200 + 900 * (t / d) ** 2) / SR) * 0.15 * (t / d) ** 2
    return (out * 0.6 + tone) * env


def impact():
    t = t_arr(1.6)
    f = 30 + 90 * np.exp(-t * 9)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6)
    crash = hp(rng.standard_normal(len(t)), 4000) * np.exp(-t * 2.2) * 0.35
    return np.tanh((boom * 1.1 + crash) * 1.3) * 0.9


def snare_hit():
    t = t_arr(0.18)
    n = bp(rng.standard_normal(len(t)), 1500, 9000) * np.exp(-t * 28)
    tone = np.sin(2 * np.pi * 210 * t) * np.exp(-t * 35)
    return (n * 0.7 + tone * 0.5) * 0.6


# ---------------- SFX ----------------
def whoosh(d=0.4, up=True):
    t = t_arr(d)
    n = rng.standard_normal(len(t))
    out = np.zeros_like(t)
    seg = 10
    L = len(t) // seg
    for i in range(seg):
        k = i / seg if up else 1 - i / seg
        lo = 400 + 3500 * k
        out[i * L:(i + 1) * L] = bp(n, lo, lo * 2.2)[i * L:(i + 1) * L]
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return out * env * 0.9


def pop():
    t = t_arr(0.09)
    f = 300 + 900 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * 0.55


def stamp():
    t = t_arr(0.5)
    f = 45 + 120 * np.exp(-t * 30)
    thud = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    smack = bp(rng.standard_normal(len(t)), 600, 4000) * np.exp(-t * 60) * 0.8
    return np.tanh((thud + smack) * 1.8) * 0.8


def slide_down(d=0.55):
    t = t_arr(d)
    f = 1100 * (0.38 ** (t / d)) * (1 + 0.03 * np.sin(2 * np.pi * 9 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = np.minimum(t / 0.02, 1) * np.minimum((d - t) / 0.08, 1)
    return s * env * 0.32


def ding():
    a = bell(84, 1.2, 0.6)
    b = bell(91, 1.2, 0.6)
    out = np.zeros(len(a) + int(0.09 * SR))
    out[:len(a)] += a
    out[int(0.09 * SR):int(0.09 * SR) + len(b)] += b
    return out * 0.8


def tick():
    t = t_arr(0.05)
    return bp(rng.standard_normal(len(t)), 2000, 6000) * np.exp(-t * 120) * 0.5 + \
        np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 90) * 0.25


def sparkle():
    out = np.zeros(int(0.9 * SR))
    for i, n in enumerate([96, 100, 103, 108, 103, 108]):
        b = bell(n, 0.6, 0.4) * (0.5 - i * 0.05)
        s = int(i * 0.06 * SR)
        out[s:s + len(b)] += b[:len(out) - s]
    return out * 0.5


def msg_pop():
    t = t_arr(0.12)
    f = 600 + 700 * (t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30) * 0.45


# notas y subidas duran proporcionalmente más cuando se estira el tempo
_bass_note, _bell, _pad_chord, _pluck_chord, _noise_riser = bass_note, bell, pad_chord, pluck_chord, noise_riser
bass_note = lambda n, d: _bass_note(n, d * STRETCH)
bell = lambda n, d=0.9, bright=1.0: _bell(n, d * STRETCH, bright)
pad_chord = lambda notes, d: _pad_chord(notes, d * STRETCH)
pluck_chord = lambda notes, d=0.32: _pluck_chord(notes, d * STRETCH)
noise_riser = lambda d: _noise_riser(d * STRETCH)

# ---------------- arreglo ----------------
music = Bus()
sfx = Bus()

# progresión I-V-vi-IV en Do: un acorde por compás (2 s)
prog = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]
mel = [
    [(0, 76), (1, 79), (2, 81), (2.5, 79), (3, 76)],
    [(0, 74), (1, 79), (2, 83), (2.5, 81), (3, 79)],
    [(0, 81), (1, 84), (2, 88), (2.5, 84), (3, 81)],
    [(0, 77), (1, 81), (2, 84), (2.5, 81), (3, 79)],
]

K, C, H, HO, SH = kick(), clap(), hat(), hat(True), shaker()

# ---- Compás 0 (0-2 s): HOOK ----
music.add(impact(), 0.0, 0.9)
music.add(bass_note(36, 0.45), 0.0, 0.9)
music.add(K, 0.0, 0.9)
music.add(K, 0.5, 0.85)
music.add(bass_note(36, 0.4), 0.5, 0.7)
music.add(pad_chord([60, 63, 67], 1.0), 0.5, 0.5)   # acorde menor: "problema"
music.add(K, 1.0, 0.8)
for i in range(8):                                     # redoble de tarola 1.5-2.0
    music.add(snare_hit(), 1.5 + i * 0.0625, 0.25 + i * 0.07)
music.add(noise_riser(1.0), 1.0, 0.55)

# ---- Compases 1..11 (2-24 s): groove ----
NB = int(DUR // 2)
for bar in range(1, NB):
    t0 = bar * 2.0
    root, ch = prog[(bar - 1) % 4]
    last = bar == NB - 1
    for b in range(4):
        tb = t0 + b * BEAT
        if last and b >= 2:
            continue
        music.add(K, tb, 0.8)
        if b in (1, 3):
            music.add(C, tb, 0.55, 0.05)
        music.add(H, tb + BEAT / 2, 0.8, 0.3)
        music.add(HO, tb + BEAT / 2, 0.35, -0.2)
        for s in range(4):
            music.add(SH, tb + s * BEAT / 4, 0.55 if s % 2 else 0.3, -0.35)
        # bajo en corcheas con octava
        for e in range(2):
            n = root if e == 0 else root + 12
            music.add(bass_note(n, BEAT / 2 * 0.92), tb + e * BEAT / 2, 0.42)
        # acordes "pluck" a contratiempo
        music.add(pluck_chord(ch), tb + BEAT / 2, 0.5, 0.25 * (1 if b % 2 else -1))
    if not last:
        music.add(pad_chord(ch, 2.0), t0, 0.55)
    # melodía de campanitas (se omite en el compás 6-7, la sección de urgencia lleva variación)
    phrase = mel[(bar - 1) % 4]
    VAR = 6 if NB == 12 else 7
    if bar != VAR and not last:
        for pos, n in phrase:
            music.add(bell(n, 0.8), t0 + pos * BEAT, 0.46, 0.15)
            music.add(bell(n + 12, 0.5, 0.5), t0 + pos * BEAT + 0.003, 0.07, -0.3)
    if bar == VAR:   # variación: notas repetidas que suben (tensión)
        for i, n in enumerate([72, 74, 76, 79, 81, 83, 84, 86]):
            music.add(bell(n, 0.45), t0 + i * BEAT / 2, 0.3, 0.1)

# final: acorde largo en 22.0 + golpe
TE = DUR - 2.0                            # golpe final
music.add(impact(), TE, 0.6)
music.add(pad_chord([60, 64, 67, 72], 2.0), TE, 0.8)
music.add(bass_note(36, 1.6), TE, 0.7)
for i, n in enumerate([72, 76, 79, 84]):
    music.add(bell(n, 1.6), TE + i * 0.06, 0.28)
music.add(K, TE + 1.0, 0.7)
music.add(K, TE + 1.5, 0.8)
music.add(noise_riser(0.5), TE + 1.5, 0.35)   # empuja al loop (vuelve al gancho)
RISER = 14.6 if NB == 12 else 19.1
music.add(noise_riser(0.9), RISER, 0.35)       # subida antes del CTA

# ---------------- efectos según el guion ----------------
cues = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
SFX = {"whoosh": lambda: whoosh(0.4), "whoosh_s": lambda: whoosh(0.28), "pop": pop, "stamp": stamp,
       "slide": slide_down, "ding": ding, "tick": tick, "sparkle": sparkle, "msg": msg_pop,
       "impact": impact}
for c in cues:
    sfx.add(SFX[c["s"]](), c["t"], c.get("g", 0.6), c.get("p", 0.0))


def write(x, path):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


m = music.arr()
m = hp(m.T, 32).T
m = np.tanh(m * 0.9) / np.tanh(0.9)          # saturación suave para "pegar"
m = m / (np.max(np.abs(m)) + 1e-9) * 0.9
s = sfx.arr()
s = s / (np.max(np.abs(s)) + 1e-9) * 0.9 if np.max(np.abs(s)) > 0 else s
fade = np.ones(N)
fade[-int(0.08 * SR):] = np.linspace(1, 0, int(0.08 * SR))
write(m * fade[:, None], "music.wav")
write(s * fade[:, None], "sfx.wav")
print("ok", m.shape, s.shape)
