import json, wave
import numpy as np
import imageio_ffmpeg

SR = 48000
t_data = json.load(open("audio/timings.json"))
tim = t_data["timings"]

LEAD = 0.25
GAP = 0.15
HOLD = 1.10
names = ["s1", "s2", "s3", "s4", "s5", "s6"]

starts = []
scene_bounds = []
t = LEAD
for n in names:
    starts.append(t)
    scene_bounds.append((t, t + tim[n]))
    t += tim[n] + GAP
TOTAL = t - GAP + HOLD
N = int(TOTAL * SR)
print("TOTAL", TOTAL)

def place(buf, sig, at):
    i = int(at * SR)
    j = min(N, i + len(sig))
    if i < N:
        buf[i:j] += sig[: j - i]

# ---------- voice ----------
voice = np.zeros(N)
for n, st in zip(names, starts):
    with wave.open(f"audio/{n}.wav") as w:
        v = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    place(voice, v * 1.0, st)

# ---------- music ----------
BPM = 124.0
beat = 60.0 / BPM

def env_exp(n, k):
    t = np.arange(n) / SR
    return np.exp(-t * k)

def kick(vol=1.0):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 130 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return vol * np.sin(ph) * env_exp(n, 16)

def hat(vol=1.0):
    n = int(0.07 * SR)
    x = np.random.default_rng(7).standard_normal(n)
    x = np.diff(x, prepend=0)
    return vol * x * env_exp(n, 70) * 0.5

def clap(vol=1.0):
    n = int(0.16 * SR)
    rng = np.random.default_rng(3)
    x = rng.standard_normal(n)
    x = np.diff(np.diff(x, prepend=0), prepend=0)
    out = np.zeros(n)
    for k, off in enumerate([0, 0.012, 0.025]):
        i = int(off * SR)
        seg = x[: n - i] * env_exp(n - i, 30) * (0.8 - 0.15 * k)
        out[i:] += seg
    return vol * out * 0.6

def bass(freq, dur, vol=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for h in range(1, 7):
        x += np.sin(2 * np.pi * freq * h * t) / h
    env = np.minimum(t / 0.004, 1.0) * np.exp(-t * 3.2)
    return vol * x * env * 0.25

def riser(dur=0.9, vol=1.0):
    n = int(dur * SR)
    rng = np.random.default_rng(21)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    acc = 0.0
    for i in range(n):
        frac = i / n
        cut = 0.35 - 0.33 * frac
        a = 1.0 - np.exp(-2 * np.pi * cut)
        acc = a * x[i] + (1 - a) * acc
        out[i] = acc
    env = np.linspace(0.05, 1.0, n) ** 2.0
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * (300 + 900 * (t / dur) ** 2) * t) * env * 0.25
    return vol * (out * env * 2.0 + tone)

def crash(dur=1.1, vol=1.0):
    n = int(dur * SR)
    rng = np.random.default_rng(13)
    x = np.diff(rng.standard_normal(n), prepend=0)
    return vol * x * env_exp(n, 5.5) * 1.4

music = np.zeros(N)
roots = [55.0, 55.0, 43.65, 49.0]  # A1 A1 F1 G1
nbeats = int(TOTAL / beat) + 2
for b in range(nbeats):
    at = b * beat + 0.02
    place(music, kick(0.95), at)
    if b % 2 == 1:
        place(music, clap(0.85), at)
    place(music, hat(1.0), at + beat / 2)
    place(music, hat(0.5), at + beat / 4)
    place(music, hat(0.5), at + 3 * beat / 4)
    root = roots[(b // 4) % 4]
    for e in range(2):
        oct_up = 2.0 if (b % 8) >= 4 and e == 1 else 1.0
        place(music, bass(root * 2 * oct_up, beat / 2 * 0.95, 1.0), at + e * beat / 2)

# ---------- sfx ----------
def whoosh(dur=0.55, vol=1.0):
    n = int(dur * SR)
    rng = np.random.default_rng(11)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    acc = 0.0
    for i in range(n):
        frac = i / n
        cut = 0.02 + 0.30 * frac
        a = 1.0 - np.exp(-2 * np.pi * cut)
        acc = a * x[i] + (1 - a) * acc
        out[i] = acc
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.minimum(t / dur, 1.0)) ** 2.2
    return vol * out * env * 3.0

def impact(vol=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 40 + 160 * np.exp(-t * 22)
    ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * env_exp(n, 10)
    rng = np.random.default_rng(5)
    click = np.diff(rng.standard_normal(n), prepend=0) * env_exp(n, 60) * 0.4
    return vol * (boom + click) * 0.9

sfx = np.zeros(N)
for st in [b[0] for b in scene_bounds]:
    place(sfx, riser(0.9, 0.55), max(0, st - 0.95))
    place(sfx, whoosh(0.45, 0.9), max(0, st - 0.32))
    place(sfx, impact(1.1), st)
    place(sfx, crash(1.1, 0.5), st)
place(sfx, impact(1.2), TOTAL - 0.9)

# ---------- mix ----------
voice *= 1.12
mix = voice + music * 0.55 + sfx * 0.65
mix = np.tanh(mix * 1.6) * 0.82
mix += voice * 0.10
peak = np.max(np.abs(mix))
mix = mix / peak * 0.94
stereo = np.stack([mix, mix], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)

with wave.open("audio/mix.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())

json.dump({"total": TOTAL, "starts": starts, "ends": [b[1] for b in scene_bounds]},
          open("audio/scene_timeline.json", "w"))
print("mix.wav written, peak", peak)
