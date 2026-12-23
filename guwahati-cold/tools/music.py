"""Original 34 s quirky beat + SFX for 'Landed in Guwahati. December.' (120 BPM, cuts every 3 s).
Usage: python3 tools/music.py  -> audio.wav
"""
import wave, pathlib
import numpy as np

SR, DUR = 44100, 34.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
mix = np.zeros(N)
music = np.zeros(N)  # separate bus so the joke "drop-out" at the door can mute it


def add(buf, t, sig, gain=1.0):
    i = int(t * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    buf[i:i + len(sig)] += sig * gain


def env(n, a=0.004, d=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / d)
    return e


def tone(f, dur, d=0.2, kind="sin"):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * f * t
    s = np.sin(ph) if kind == "sin" else (2 * np.abs(2 * (f * t % 1) - 1) - 1)
    return s * env(n, d=d)


def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


def layer(*sigs):
    out = np.zeros(max(len(x) for x in sigs))
    for x in sigs:
        out[:len(x)] += x
    return out


def noise(dur):
    return rng.uniform(-1, 1, int(dur * SR))


def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, d=0.12)


def clap():
    x = noise(0.2); x = x - lowpass(x, 0.15)
    return x * env(len(x), d=0.05)


def hat():
    x = noise(0.05); x = x - lowpass(x, 0.6)
    return x * env(len(x), d=0.012)


def pluck(f):
    return 0.6 * tone(f, 0.3, d=0.09) + 0.4 * tone(2 * f, 0.3, d=0.05, kind="tri")


def whoosh(dur=0.45):
    x = noise(dur); n = len(x); t = np.arange(n) / SR
    out = np.zeros(n); acc = 0.0
    for i in range(n):  # sweeping one-pole low-pass
        a = 0.02 + 0.5 * (t[i] / dur) ** 2
        acc += a * (x[i] - acc); out[i] = acc
    return out * np.sin(np.pi * t / dur) ** 2 * 2.2


def chime(t0):  # airport "ding-dong"
    for dt, f in ((0.0, 659.25), (0.55, 523.25)):
        s = tone(f, 1.6, d=0.6) + 0.35 * tone(2 * f, 1.6, d=0.3) + 0.15 * tone(3 * f, 1.6, d=0.2)
        add(mix, t0 + dt, s, 0.32)


# --- music: C major, quirky pizzicato over a simple groove ---
roots = [65.41, 87.31, 98.0, 65.41]            # C F G C (one per 2 s bar)
mel = [523.25, 0, 659.25, 783.99, 0, 659.25, 587.33, 0,
       523.25, 587.33, 0, 440.0, 392.0, 0, 440.0, 0]  # 16 eighths = 2 bars
start = 1.0
for k in range(int((DUR - start) / 0.25)):
    t = start + k * 0.25
    beat = k // 2
    if k % 2 == 0:
        if beat % 4 in (0, 2):
            add(music, t, kick(), 0.9)
        if beat % 4 in (1, 3):
            add(music, t, clap(), 0.35)
        bar = int((t - start) // 2) % 4
        f = roots[bar] * (2 if beat % 2 else 1)
        add(music, t, lowpass(tone(f, 0.22, d=0.12, kind="tri"), 0.2), 0.9)
    add(music, t, hat(), 0.12 if k % 2 else 0.07)
    m = mel[k % 16]
    if m and t >= 3.0:
        add(music, t, pluck(m), 0.22)

# joke drop-out: everything cuts when the plane door opens (6.4–7.0 s), then comes back
cut = np.ones(N); a, b = int(6.4 * SR), int(7.0 * SR)
cut[a:b] = 0.0
cut[b:b + int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR))
music *= cut
mix += music

# --- SFX ---
chime(0.05)
jet = lowpass(noise(3.0), 0.03); jt = np.arange(len(jet)) / SR
add(mix, 0.0, jet * np.sin(np.pi * jt / 3.0) * 2.5, 0.9)          # landing rumble
for i in range(1, 11):
    add(mix, i * 3 - 0.2, whoosh(), 0.55)                           # plane fly-through on every cut
wind = lowpass(noise(5.0), 0.05); wt = np.arange(len(wind)) / SR
wind *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * wt)) * np.minimum(1, wt / 0.3) * np.minimum(1, (5.0 - wt) / 1.0)
add(mix, 6.4, wind * 3.0, 0.8)                                       # icy gust when the door opens
brr = tone(110, 1.0, d=0.6, kind="tri") * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * np.arange(int(SR)) / SR)))
add(mix, 7.35, brr, 0.25)                                            # teeth-chatter "brrr"
for t in (12.55, 13.15, 13.75, 21.55, 22.15, 22.75):
    add(mix, t, tone(880, 0.12, d=0.04) * np.exp(-np.arange(int(0.12 * SR)) / SR / 0.03), 0.3)   # card pops
for t in (12.88, 13.48, 14.08):
    add(mix, t, layer(kick(), 0.5 * clap()), 0.7)                          # X slams
add(mix, 24.5, layer(kick(), clap()), 0.8)                                 # ₹200 stamp
add(mix, 28.05, layer(pluck(1046.5), pluck(1318.5)), 0.35)                 # chat bubble blip
chime(30.05)                                                          # closing chime

# master
fade = np.ones(N); f0 = int((DUR - 1.5) * SR); fade[f0:] = np.linspace(1, 0, N - f0)
out = np.tanh(mix * 0.9) * fade
out /= np.max(np.abs(out)) / 0.89
pcm = (out * 32767).astype(np.int16)
stereo = np.column_stack([pcm, pcm]).ravel()
path = pathlib.Path(__file__).resolve().parent.parent / "audio.wav"
with wave.open(str(path), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(stereo.tobytes())
print("wrote", path)
