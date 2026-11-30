import json, wave
import numpy as np

SR = 48000
t_data = json.load(open("audio/timings_velora.json"))
tim = t_data["timings"]
names = ["v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9"]

LEAD = 0.50
GAP = 0.45
HOLD = 1.80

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

voice = np.zeros(N)
for n, st in zip(names, starts):
    with wave.open(f"audio/{n}.wav") as w:
        v = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    place(voice, v * 1.0, st)

BPM = 118.0
beat = 60.0 / BPM

def env_exp(n, k):
    return np.exp(-np.arange(n) / SR * k)

def kick(vol=1.0):
    n = int(0.4 * SR)
    tt = np.arange(n) / SR
    f = 40 + 110 * np.exp(-tt * 24)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return vol * np.sin(ph) * env_exp(n, 12)

def hat(vol=1.0):
    n = int(0.06 * SR)
    x = np.random.default_rng(7).standard_normal(n)
    x = np.diff(x, prepend=0)
    return vol * x * env_exp(n, 80) * 0.5

def bass(freq, dur, vol=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = np.zeros(n)
    for h in range(1, 6):
        x += np.sin(2 * np.pi * freq * h * tt) / h
    env = np.minimum(tt / 0.006, 1.0) * np.exp(-tt * 2.4)
    return vol * x * env * 0.25

music = np.zeros(N)
roots = [55.0, 55.0, 43.65, 49.0]
nbeats = int(TOTAL / beat) + 2
for b in range(nbeats):
    at = b * beat + 0.02
    if b % 2 == 0:
        place(music, kick(0.8), at)
    place(music, hat(0.55), at + beat / 2)
    root = roots[(b // 4) % 4]
    place(music, bass(root * 2, beat * 0.9, 0.9), at)

def whoosh(dur=0.6, vol=1.0):
    n = int(dur * SR)
    x = np.random.default_rng(11).standard_normal(n)
    out = np.zeros(n); acc = 0.0
    for i in range(n):
        frac = i / n
        a = 1.0 - np.exp(-2 * np.pi * (0.02 + 0.26 * frac))
        acc = a * x[i] + (1 - a) * acc
        out[i] = acc
    tt = np.arange(n) / SR
    env = np.sin(np.pi * np.minimum(tt / dur, 1.0)) ** 2.4
    return vol * out * env * 2.6

def impact(vol=1.0):
    n = int(0.5 * SR)
    tt = np.arange(n) / SR
    f = 36 + 130 * np.exp(-tt * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * env_exp(n, 8)
    click = np.diff(np.random.default_rng(5).standard_normal(n), prepend=0) * env_exp(n, 70) * 0.25
    return vol * (boom + click) * 0.8

def riser(dur=0.8, vol=1.0):
    n = int(dur * SR)
    x = np.random.default_rng(21).standard_normal(n)
    out = np.zeros(n); acc = 0.0
    for i in range(n):
        frac = i / n
        a = 1.0 - np.exp(-2 * np.pi * (0.32 - 0.30 * frac))
        acc = a * x[i] + (1 - a) * acc
        out[i] = acc
    env = np.linspace(0.03, 1.0, n) ** 2.0
    tt = np.arange(n) / SR
    tone = np.sin(2 * np.pi * (260 + 700 * (tt / dur) ** 2) * tt) * env * 0.22
    return vol * (out * env * 1.8 + tone)

sfx = np.zeros(N)
for st in [b[0] for b in scene_bounds]:
    place(sfx, riser(0.8, 0.4), max(0, st - 0.85))
    place(sfx, whoosh(0.6, 0.55), max(0, st - 0.38))
    place(sfx, impact(0.75), st)
place(sfx, impact(0.9), TOTAL - 1.0)

voice *= 1.12
mix = voice + music * 0.40 + sfx * 0.55
mix = np.tanh(mix * 1.5) * 0.80
mix += voice * 0.10
peak = np.max(np.abs(mix))
mix = mix / peak * 0.94
pcm = (np.clip(np.stack([mix, mix], 1), -1, 1) * 32767).astype(np.int16)

with wave.open("audio/mix_velora.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())

json.dump({"total": TOTAL, "starts": starts, "ends": [b[1] for b in scene_bounds]},
          open("audio/scene_timeline_velora.json", "w"))
print("mix_velora.wav written, peak", peak)
