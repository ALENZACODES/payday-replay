"""Original chiptune score for the Payday Replay demo video. 96 BPM, 165 seconds, synthesized from scratch with numpy. Writes music.wav."""
import numpy as np, wave
SR = 44100; BPM = 96; BEAT = 60 / BPM; TOTAL = 165.0
N = int(SR * TOTAL); mix = np.zeros(N)
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def env(n, a=0.005, r=0.08):
    e = np.ones(n); ai = max(1, int(a * SR)); ri = max(1, min(n, int(r * SR)))
    e[:ai] = np.linspace(0, 1, ai); e[-ri:] *= np.linspace(1, 0, ri); return e
def osc(kind, f, dur, duty=0.25):
    n = int(dur * SR); t = np.arange(n) / SR; ph = (t * f) % 1
    if kind == "sq": w = np.where(ph < duty, 1.0, -1.0)
    elif kind == "tri": w = 4 * np.abs(ph - 0.5) - 1
    else: w = np.random.default_rng(int(f)).uniform(-1, 1, n)
    return w
def add(t0, sig, vol):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if i < N: mix[i:j] += sig[: j - i] * vol
def note(t0, n, dur, kind="sq", vol=0.1, duty=0.25, r=0.06):
    s = osc(kind, midi(n), dur, duty); add(t0, s * env(len(s), r=min(r, dur * 0.8)), vol)
def hat(t0, vol=0.03, dur=0.04):
    s = osc("noise", 7, dur) * np.exp(-np.linspace(0, 8, int(dur * SR))); add(t0, s, vol)
def kick(t0, vol=0.25):
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 120 * np.exp(-t * 30) + 45
    add(t0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 25), vol)

MAJOR = [[48, 52, 55], [45, 48, 52], [41, 45, 48], [43, 47, 50]]      # C Am F G
MINOR = [[45, 48, 52], [41, 45, 48], [40, 43, 47], [44, 47, 52]]      # Am F Em E
LIFT = [[41, 45, 48], [43, 47, 50], [45, 48, 52], [43, 47, 50, 53]]
MOTIF = [(0, 2), (2, 1), (4, 1), (7, 2), (4, 2), (5, 1), (4, 1), (2, 2), (0, 4)]  # degrees in 8ths
SCALE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16]

def section(t0, t1, chords, lead=True, lead_kind="sq", vol=1.0, drums=True, arp_oct=24, soft=False):
    bar = 4 * BEAT; b = 0; t = t0
    while t < t1 - 0.01:
        ch = chords[b % len(chords)]
        for i in range(8):                                  # bass 8ths
            tt = t + i * BEAT / 2
            if tt < t1: note(tt, ch[0] - 12 + (12 if i % 2 else 0), BEAT / 2 * 0.9, "tri", 0.16 * vol)
        for i in range(16):                                 # arpeggio 16ths
            tt = t + i * BEAT / 4
            if tt < t1: note(tt, ch[i % len(ch)] + arp_oct, BEAT / 4 * 0.8, "sq", (0.025 if soft else 0.035) * vol, 0.125)
        if drums:
            for i in range(4):
                if t + i * BEAT < t1:
                    if i % 2 == 0: kick(t + i * BEAT, 0.22 * vol)
                    hat(t + i * BEAT + BEAT / 2, 0.035 * vol)
        if lead and b % 2 == 0:
            root = ch[0] + 24; tt = t
            for deg, l in MOTIF:
                d = l * BEAT / 2
                if tt + d <= t1: note(tt, root + SCALE[deg] - (0 if b % 4 == 0 else 0), d * 0.92, lead_kind, 0.07 * vol, 0.5 if lead_kind == "sq" else 0.25, r=0.1)
                tt += d
        t += bar; b += 1

section(0, 8, MAJOR, lead=False, drums=False, vol=0.8)
section(8, 54, MAJOR)
section(54, 72, MINOR, lead_kind="tri", vol=0.6, drums=False, soft=True)
# rising cue into the reveal
for i in range(32):
    note(72 + i * BEAT / 4, 57 + i, BEAT / 4 * 0.9, "sq", 0.05, 0.25)
section(72 + 8 * BEAT, 98, LIFT, vol=1.0)
section(98, 131, MAJOR, vol=0.9)
section(131, 153, MAJOR, lead=False, vol=0.65)
section(153, 160, MAJOR, vol=0.9)
for i, n in enumerate([72, 76, 79, 84]):                    # closing fanfare
    note(160 + i * 0.18, n, 1.6 - i * 0.18, "sq", 0.08, 0.5, r=1.0)
fade = np.ones(N); fs = int(161.5 * SR); fade[fs:] = np.linspace(1, 0, N - fs); mix *= fade
fi = int(1.0 * SR); mix[:fi] *= np.linspace(0, 1, fi)
mix = np.tanh(mix * 1.4) * 0.8
pcm = (mix * 32767).astype(np.int16)
with wave.open("music.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("music.wav", len(pcm) / SR, "s, peak", np.abs(mix).max())
