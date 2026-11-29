# EP010 score: recorded orchestra (VSCO-2 CE). Curious A minor for the heart's own rhythm, low tension while the signal fails,
# warm C major once the pacemaker steps in, a soft heartbeat pulse on the visible beats. No whooshes: hits only at story beats.
# Writes music.wav into the episode work dir (needs plan.json + words.json from `build.py plan`).
import sys, os, json, re, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, use_orchestra
use_orchestra(); import orchestra as O
D = ep("ep010"); SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; W = json.load(open(f"{D}/words.json"))
st = lambda i: 0 if i == 0 else L[i][0]
def word(w, after=0, default=None):
    for x in W:
        if x["s"] >= after and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w): return x["s"]
    return default if default is not None else after + .5
S = O.Score(T)
Am, F, C, G, Dm, E = [45, 57, 60, 64], [41, 53, 57, 60], [36, 52, 55, 60], [43, 55, 59, 62], [38, 50, 53, 57], [40, 52, 56, 59]
def bed(prog, t0, t1, bar=2.4, vel=1.0, up=0):
    for k, at in enumerate(np.arange(t0, t1, bar)):
        ch = prog[k % len(prog)]; d = min(bar + .3, t1 - at + .3)
        S.play("vc", [ch[0] + 12 + up], at, d, .5 * vel, att=.6, rel=.5); S.play("vla", [n + up for n in ch[1:3]], at, d, .3 * vel, att=.8, rel=.5)
        for b in range(4): S.play("pno", [(ch[0] + 24 if b % 2 == 0 else ch[2] + 12) + up], at + b * bar / 4, .3, (.22 + .1 * (k % 4) / 3) * vel, rel=.3, verb=.3)
def heartbeat(t, vel=.38):   # lub-dub
    S.play("bd", 36, t, .5, vel, rel=.3, verb=.3); S.play("bd", 38, t + .2, .4, vel * .7, rel=.3, verb=.3)
# ---- hook + conduction: curious A minor
sp = word("spark", 0); S.play("bd", 36, .02, 2.2, .8, rel=1.6, verb=.5)
bed([Am, F, C, G], 0, st(5))
t = .45
while t < st(2) - .3: heartbeat(t, .3 if t > sp + 1 else .38); t += .85          # hook beats (visual beat + ~.45 s)
S.play("glock", [88, 93, 96], sp + .02, .8, .45, rel=1.5, verb=.6)
for k, n in enumerate([69, 72, 76, 81]): S.play("harp", [n], sp + .1 + k * .09, .7, .33, rel=1.2, verb=.6)
fire = word("fires", st(2)); S.play("glock", [84, 91], fire + .02, .7, .4, rel=1.4, verb=.6)
# conduction: arpeggio follows the wave, held note at the AV pause, soft low hit when the ventricles squeeze
c0 = st(3) + .3
for k, n in enumerate([57, 60, 64, 69, 72]): S.play("harp", [n], c0 + .2 + k * .25, .8, .3, rel=1.2, verb=.6)
S.play("vln", [76], c0 + 1.35, 1.1, .22, att=.2, rel=.6, verb=.5); S.play("bd", 36, c0 + 3.4, 1.2, .7, rel=.8, verb=.5)
beat1 = word("heartbeat", st(3)); S.play("harp", [64, 72, 76], beat1 + .02, .8, .38, rel=1.2, verb=.6)
# ---- failing signal: low tension, dropped beats
fb, fs = word("blocked", st(5)), word("slows", st(5))
S.play("trem", [45, 48, 52], st(5), st(7) - st(5), .38, att=.5, rel=.4); S.play("vc", [33], st(5), st(7) - st(5), .5, att=.8, rel=.8)
S.play("horn", [33, 40], fb, 1.6, .6, att=.05, rel=.9); S.play("bd", 34, fb, 1.6, .9, rel=1.2, verb=.6)
for k in range(3): S.play("bd", 36, fs + .2 + k * 1.1, .8, .45 - k * .1, rel=.6, verb=.5)       # slowing, fading thumps
# ---- pacemaker steps in: warm C major
bed([C, G, Am, F], st(7), T, vel=1.0)
S.play("harp", [60, 67, 72, 79], st(7) + .1, .8, .38, rel=1.2, verb=.6); S.play("vln", [72, 76, 79], st(7) + .2, T - st(7) - .2, .24, att=1.6, rel=1.5)
S.play("glock", [84, 91], word("battery", st(8)), .8, .38, rel=1.4, verb=.6); S.play("harp", [67, 72, 76], word("computer", st(8)), .8, .34, rel=1.2, verb=.6)
S.play("vln", [79, 76, 72, 76], st(9) + .3, 4.5, .26, att=.8, rel=1.0, verb=.5)
an = word("anchored", st(10)); S.play("bd", 36, an, 1.4, .8, rel=1.0, verb=.5); S.play("harp", [55, 62, 67, 74], an + .03, .8, .4, rel=1.2, verb=.6)
# listen + pace: heartbeat pulse follows the beats on screen (~.47 s after beat start)
t = st(11) + .3
while t < st(13) - .2: heartbeat(t + .47, .32); t += .85
miss, pulse, tm = word("missing", st(13)), word("pulse", st(13)), word("time", st(13))
t = st(13) + .1
while t < miss - .3: heartbeat(t + .47, .32); t += .85
S.play("trem", [57, 60, 63], miss, pulse - miss + .3, .3, att=.3, rel=.3)                      # a beat is missing: tension
S.play("glock", [91, 96], pulse + .02, .8, .45, rel=1.5, verb=.6); S.play("harp", [60, 67, 72, 79, 84], pulse + .03, .7, .4, rel=1.2, verb=.6)
for k in range(4): heartbeat(pulse + .35 + .47 + k * .85, .42)
S.play("vln", [76, 79, 84], tm, 3, .3, att=.4, rel=1.5, verb=.5)
# ---- end: strings settle, final spark rings out
es = word("spark", st(15), st(15) + 3.2); S.play("glock", [88, 93, 96], es + .02, 1.2, .45, rel=2.0, verb=.7); S.play("pno", [57, 64, 69], es + .1, 2.0, .4, rel=2.0, verb=.6)
out = S.render(2.4); out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2))
