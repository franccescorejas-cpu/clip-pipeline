# EP007 score: warm sun drone -> vanish hit -> ticking countdown with rising tension -> blackout boom -> cold ice textures -> warm "life" swell at the vent -> ticks return.
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from studio_config import ep
D = ep("ep007"); SR = 48000; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]
CV = .9; CE = st(4) + (st(5) - st(4)) * .22
N = int(T * SR); tt = np.arange(N) / SR; out = np.zeros(N); rng = np.random.default_rng(7)
def put(sig, at, g=1.):
    s = int(at * SR); e = min(N, s + len(sig))
    if 0 <= s < N and e > s: out[s:e] += sig[:e - s] * g
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def boom(f0=40, d=3., g=1.):
    t = np.arange(int(d * SR)) / SR; f = f0 + 70 * np.exp(-t / .06); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .9) * g
def tick(f=2400, g=1.):
    t = np.arange(int(.05 * SR)) / SR; return (np.sin(2 * np.pi * f * t) + .5 * rng.standard_normal(len(t))) * np.exp(-t / .006) * g
def pad(freqs, a, b, g, bright=.92, att=1.5, rel=1.5):
    n = int((b - a) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs: s += (2 * ((f * t) % 1) - 1) * .5 + (2 * ((f * 1.005 * t) % 1) - 1) * .5
    s = lp(s, bright) * np.minimum(1, t / att) * np.minimum(1, (b - a - t) / rel); put(s / len(freqs), a, g)
def noise(d, a=.95): return lp(rng.standard_normal(int(d * SR)), a)
# 1. warm sun drone until the vanish
pad([110, 164.8, 220, 277.2], 0, CV + .6, .5, .9, .3, .5)
# 2. vanish hit
rev = noise(.9, .8) * np.linspace(0, 1, int(.9 * SR)) ** 3; put(rev, CV - .9, .6); put(boom(34, 4, 1.2), CV); put(noise(1.5, .3) * np.exp(-np.arange(int(1.5 * SR)) / SR / .4), CV, .25)
# 3. countdown: cold minor pad + ticks accelerating + heartbeat + riser
pad([110, 130.8, 164.8], CV + .3, CE, .38, .9, 1.5, .2)
t0 = CV + .5; k = 0
while t0 < CE - .05:
    u = (t0 - CV) / (CE - CV); put(tick(2400 if k % 2 else 1800, .5 + .4 * u), t0); k += 1; t0 += .5 - .22 * u
hb = CV + 1.0
while hb < CE - .2: u = (hb - CV) / (CE - CV); put(boom(55, .35, .45 + .4 * u), hb); put(boom(60, .3, .3 + .3 * u), hb + .22); hb += .95 - .3 * u
r = noise(2.5, .7); r = (r - lp(r, .95)) * np.linspace(0, 1, len(r)) ** 3; put(r, CE - 2.5, .9)
tt2 = np.arange(int(2.5 * SR)) / SR; put(np.sin(2 * np.pi * np.cumsum(120 + 900 * (tt2 / 2.5) ** 2) / SR) * (tt2 / 2.5) ** 2 * .25, CE - 2.5)
# 4. blackout
put(boom(28, 5, 1.6), CE); out[int((CE - .05) * SR):int(CE * SR)] *= .1
pad([55, 82.4], CE + .2, st(10), .35, .97, 2, 1.5)                                       # deep cold drone
wind = noise(T, .985) * 4; out += wind * np.interp(tt, [0, CE, CE + 1, st(10), st(10) + 1, T], [0, 0, .25, .25, .1, .1])
put(noise(1.8, .9) * np.sin(np.linspace(0, np.pi, int(1.8 * SR))) ** 2, st(6) - .4, .7)       # whoosh as Earth breaks free
# 5. ice: glassy plucks
for i, at in enumerate(np.arange(st(8), st(10), .62)):
    f = [880, 1046.5, 1318.5, 1174.7, 987.8][i % 5]; n = int(1.6 * SR); s = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, .002, .5); put(s, at, .12)
# 6. life at the vent: warm swell, major
pad([130.8, 196, 261.6, 329.6], st(10), st(13) + .4, .5, .93, 2.5, 1.)
for i, at in enumerate(np.arange(st(11), st(13), .38)):
    f = [523.3, 659.3, 784, 987.8, 784, 659.3][i % 6]; n = int(.9 * SR); s = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, .003, .3); put(s, at, .08)
# 7. ticks return at the end (loop back to the hook)
pad([110, 130.8, 164.8], st(13), T, .3, .9, .5, .4)
for i, at in enumerate(np.arange(st(13) + .2, T - .2, .5)): put(tick(2400 if i % 2 else 1800, .7), at)
out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2), "CE", round(CE, 2))
