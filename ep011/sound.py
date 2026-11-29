# EP011 Night Shift Rules 2: synthesized sound design (same palette as EP006). usage: python sound.py <work dir>  -> music.wav
import sys, json, numpy as np, soundfile as sf
D = sys.argv[1]; SR = 48000; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]
st = lambda i: 0 if i == 0 else L[i][0]; nd = lambda i: T if i >= 13 else L[i + 1][0]; at = lambda i, u: st(i) + (nd(i) - st(i)) * u
N = int(T * SR); tt = np.arange(N) / SR; rng = np.random.default_rng(11); m = np.zeros(N)
def put(sig, t0, g=1.):
    s = int(t0 * SR); e = min(N, s + len(sig))
    if 0 <= s < N: m[s:e] += sig[:e - s] * g
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def boom(f0=45, d=1.5, g=1.):
    t = np.arange(int(d * SR)) / SR; f = f0 + 70 * np.exp(-t / .05); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .4) * g
def ping(f=1150, d=2.5):
    t = np.arange(int(d * SR)) / SR; s = np.sin(2 * np.pi * f * t) * np.exp(-t / .5); return s + .35 * np.pad(s, (int(.45 * SR), 0))[:len(s)]
def knock():
    t = np.arange(int(.6 * SR)) / SR; return boom(70, .6, 1.) + lp(rng.standard_normal(len(t)), .5) * np.exp(-t / .03) * .6 + np.sin(2 * np.pi * 180 * t) * np.exp(-t / .12) * .5
def groan(d=3.5, f0=70):   # distant animal call: slow pitch bend, filtered
    t = np.arange(int(d * SR)) / SR; f = f0 + 25 * np.sin(t * 1.3) - 15 * t / d; s = np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return lp(s, .6) * np.sin(np.pi * t / d) ** 2
def click():
    t = np.arange(int(.08 * SR)) / SR; return lp(rng.standard_normal(len(t)), .3) * np.exp(-t / .006) * 2
def alarm(d=1.6):
    t = np.arange(int(d * SR)) / SR; return np.sign(np.sin(2 * np.pi * 880 * t)) * .2 * (np.sin(2 * np.pi * 2.5 * t) > 0) * np.exp(-t / 3)
drone = np.sin(2 * np.pi * 41 * tt) * .5 + np.sin(2 * np.pi * 61.7 * tt) * .25 * (1 + np.sin(tt * .3)) / 2 + lp(rng.standard_normal(N), .985) * 3
m += drone * np.interp(tt, [0, 1, st(6), st(6) + .6, T - 3, T - 2.6, T], [0, .6, .6, 1, 1, .2, .2])
for x in np.arange(1.5, st(3), 3.3): put(ping(), x, .25)                                # sonar pings while settling in
for k in (.15, .27, .39): put(knock(), at(1, k), .7)                                    # last night's knocks
put(ping(900, 2), at(3, .55), .5); put(alarm(), at(3, .6), .6)                          # rule 4: contact alarm
put(boom(40, 2, .7), at(4, .55))                                                         # rule 5: lights
put(boom(35, 2, .6), at(5, .55))                                                         # rule 6
put(boom(30, 2.5, 1.1), st(6) + .2)                                                      # 2:14 AM hit
put(groan(4, 66), at(7, .1), .5); put(groan(4, 52), at(8, .4), .4)                       # something out there
b = st(9); g0 = .3
while b < st(12):                                                                        # heartbeat + sonar pings speed up as it rises
    k = (b - st(9)) / (st(12) - st(9)); put(boom(55, .35, .5) * (g0 + .5 * k), b); put(boom(60, .3, .35) * (g0 + .5 * k), b + .24); put(ping(1150 + 200 * k, 1.2), b + .45, .15 + .15 * k); b += .95 - .4 * k
put(boom(32, 3, 1.3), at(11, .5)); put(alarm(2.2), at(11, .5), .8)                      # bigger than the station
put(click(), st(12) + .1, .9)                                                            # flashlight
b = st(12)
while b < st(13): put(boom(55, .3, .7), b); put(boom(60, .28, .5), b + .2); b += .5
put(boom(28, 3.5, 1.4), st(13) + 1.2); put(lp(rng.standard_normal(int(1.2 * SR)), .6) * np.linspace(1, 0, int(1.2 * SR)) * .5, st(13) + 1.2)
m = m / np.abs(m).max(); sf.write(f"{D}/music.wav", m * .9, SR); print("sound", round(T, 2))
