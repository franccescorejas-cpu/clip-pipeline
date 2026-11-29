# EP007 score with recorded orchestra (VSCO-2 CE): warm strings -> vanish hit -> tremolo countdown + piano pulse + ticks
# -> blackout bass drum + cello drone -> glock/harp ice -> warm major strings + harp at the vent -> ticks return.
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from studio_config import ep, use_orchestra
use_orchestra(); import orchestra as O
D = ep("ep007"); SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]
CV = .9; CE = st(4) + (st(5) - st(4)) * .22
S = O.Score(T); rng = np.random.default_rng(7)
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def tick(f, g): t = np.arange(int(.05 * SR)) / SR; return (np.sin(2 * np.pi * f * t) + .5 * rng.standard_normal(len(t))) * np.exp(-t / .006) * g
D3, Fs3, A3, D4, Fs4, A4 = 50, 54, 57, 62, 66, 69
# 1. warm sun: strings D major swell + low horn
S.play("vc", [D3 - 12, A3 - 12], 0, CV + .3, .8, att=.4, rel=.8); S.play("vla", [Fs3, A3], 0, CV + .3, .6, att=.4, rel=.8); S.play("vln", [D4, Fs4], 0, CV + .3, .5, att=.5, rel=.8)
S.play("horn", [38], 0, CV + .3, .7, att=.5, rel=.8)
# 2. vanish: bass drum hit + string swell cut + reverse air
S.play("bd", 36, CV, 3.5, 1.6, rel=2.5, verb=.6)
r = lp(rng.standard_normal(int(.9 * SR)), .8) * np.linspace(0, 1, int(.9 * SR)) ** 3; S.put(r, CV - .9, .35, .5)
# 3. countdown in A minor: tremolo strings building, piano pulse, ticks
A2, C3, E3, A3_, C4, E4 = 45, 48, 52, 57, 60, 64
seg = CE - (CV + .4)
for k, (a, b) in enumerate([(CV + .4, CV + .4 + seg / 2), (CV + .4 + seg / 2, CE)]):
    S.play("trem", [A3_, C4, E4] if k == 0 else [A3_ + 2, C4 + 2, E4 + 3], a, b - a + .1, .35 + .35 * k, att=.8, rel=.2)
    S.play("vc", [A2 if k == 0 else A2 + 2], a, b - a + .1, .7 + .3 * k, att=.6, rel=.2)
t0 = CV + .5; i = 0
while t0 < CE - .05:
    u = (t0 - CV) / (CE - CV); S.put(tick(2400 if i % 2 else 1800, .35 + .35 * u), t0, 1, .1)
    if i % 2 == 0: S.play("pno", [A2 + 12 if (i // 2) % 2 == 0 else E3], t0, .4, .45 + .4 * u, rel=.3, verb=.3)
    i += 1; t0 += .5 - .22 * u
cr = lp(rng.standard_normal(int(2.4 * SR)), .6); cr = (cr - lp(cr, .97)) * np.linspace(0, 1, len(cr)) ** 3; S.put(cr, CE - 2.4, .6, .4)
# 4. blackout: huge bass drum, silence, then a cold low cello/horn drone
S.dry[int((CE - .06) * SR):int(CE * SR)] *= .1
S.play("bd", 36, CE, 4.5, 2.0, rel=3, verb=.7); S.play("bd", 36, CE + .05, 4.5, 1.2, rel=3, verb=.7)
S.play("vc", [38, 45], CE + .6, st(8) - CE - .6, .55, att=2.5, rel=1.5); S.play("horn", [26], CE + 1.5, st(8) - CE - 1.5, .5, att=2.5, rel=1.5)
wh = lp(rng.standard_normal(int(1.8 * SR)), .9) * np.sin(np.linspace(0, np.pi, int(1.8 * SR))) ** 2; S.put(wh, st(6) - .4, 1.0, .3)
# 5. ice: glock + harp, high and sparse, over thin violins
S.play("vln", [76 - 12, 81 - 12], st(8), st(10) - st(8), .7, att=1.5, rel=1.2)
for k, at in enumerate(np.arange(st(8), st(10), .62)):
    S.play("glock", [[81, 84, 88, 86, 83][k % 5]], at, .8, .8, rel=1.2, verb=.6)
    if k % 2 == 0: S.play("harp", [[69, 72, 76][k % 3]], at + .31, .8, .8, rel=1, verb=.6)
# 6. life at the vent: warm C major strings + harp arpeggio + horn
C2, G2, C3_, E3_, G3, C4_, E4_ = 36, 43, 48, 52, 55, 60, 64
S.play("vc", [C2 + 12, G2 + 12], st(10), st(13) - st(10) + .4, .8, att=2.0, rel=1.2); S.play("vla", [E3_, G3], st(10) + .5, st(13) - st(10), .6, att=2.0, rel=1.2)
S.play("vln", [C4_, E4_, G3 + 12], st(11), st(13) - st(11) + .4, .55, att=1.8, rel=1.2); S.play("horn", [C2 + 12], st(11), st(13) - st(11), .6, att=1.5, rel=1.2)
for k, at in enumerate(np.arange(st(11), st(13), .19)):
    S.play("harp", [[60, 64, 67, 72, 76, 79, 76, 72][k % 8]], at, .6, .4, rel=.8, verb=.5)
# 7. ticks return (loop to the hook) over low tremolo
S.play("trem", [A3_, C4], st(13), T - st(13), .3, att=.4, rel=.3)
for k, at in enumerate(np.arange(st(13) + .2, T - .2, .5)): S.put(tick(2400 if k % 2 else 1800, .6), at, 1, .1)
out = S.render(2.8); out = np.tanh(out * 1.4); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("orch score", round(T, 2))
